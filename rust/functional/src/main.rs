//! Calls echo-alpha and echo-beta through the i6 proxy with the clients that
//! progenitor generated from their `OpenAPI` documents, and checks the answers
//! against a reference model. Functional core, imperative shell: `main` and
//! `run` only do I/O; parsing, request building, verification, error
//! descriptions, rendering and the exit code are pure functions below them.
//!
//! Usage: `functional [--proxy URL]` (default: `$I6_PROXY_URL`, then
//! `http://127.0.0.1:8080`). Exit status: 0 when everything matched, 1 on any
//! failure (including an unreachable proxy), 2 for bad arguments.

use std::fmt::{self, Debug};
use std::num::NonZeroU32;
use std::process::ExitCode;
use std::time::Duration;

use echo_alpha::types::{ApiError, EchoRequest, EchoResponse};
use echo_alpha::{Error, ResponseValue};
use echo_beta::types::{ReverseRequest, ReverseResponse};
use reqwest::StatusCode;

// ---- imperative shell -------------------------------------------------------

#[tokio::main(flavor = "current_thread")]
async fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let env_proxy = std::env::var("I6_PROXY_URL").ok();
    match parse_args(&args, env_proxy.as_deref()) {
        Ok(Command::Help) => {
            println!("{USAGE}");
            ExitCode::SUCCESS
        }
        Ok(Command::Run(proxy)) => {
            let outcome = run(&proxy)
                .await
                .map_or_else(Outcome::Failed, |()| Outcome::Passed);
            match outcome {
                Outcome::Passed => println!("{}", render(&outcome, &proxy)),
                Outcome::Failed(_) => eprintln!("{}", render(&outcome, &proxy)),
            }
            exit_code(&outcome)
        }
        Err(message) => {
            eprintln!("{USAGE}\nerror: {message}");
            ExitCode::from(2)
        }
    }
}

/// Call each operation once, print the answer, verify it.
async fn run(proxy: &ProxyUrl) -> Result<(), Failure> {
    println!("i6 proxy: {}", proxy.0);
    let http = h2c_client().map_err(|error| Failure::Call(chain(&error)))?;
    // Always set the base URL: the documents' `servers` entry names the proxy
    // they were fetched from, not this one.
    let alpha = echo_alpha::Client::new_with_client(&proxy.api("echo-alpha"), http.clone());
    let beta = echo_beta::Client::new_with_client(&proxy.api("echo-beta"), http);

    let info = answer("echo-alpha info", alpha.info().await)?;
    println!("{}", section("echo-alpha info", &info));
    check("echo-alpha info: name", info.name.as_str(), "echo-alpha")?;

    let request = echo_request("hello i6 ", 3)?;
    let echoed = answer("echo-alpha echo", alpha.echo(&request).await)?;
    println!("{}", section("echo-alpha echo", &echoed));
    verify_echo(&request, &echoed)?;

    let info = answer("echo-beta info", beta.info().await)?;
    println!("{}", section("echo-beta info", &info));
    check("echo-beta info: name", info.name.as_str(), "echo-beta")?;

    let request = reverse_request("hello from i6", &["example", "http2"], true)?;
    let reversed = answer("echo-beta reverse", beta.reverse(&request).await)?;
    println!("{}", section("echo-beta reverse", &reversed));
    verify_reverse(&request, &reversed)?;

    // Typed error demo. `repeat` is a `NonZeroU32`, so `repeat: 0` is
    // rejected by the type system before anything is sent ...
    let reason = rejected_client_side(echo_request("hello i6 ", 0))?;
    println!("\n== error demo: repeat: 0\nrejected client-side: {reason}");

    // ... but `maximum: 100` is not checked client-side, so `repeat: 101`
    // reaches the server, which answers 400 with the generated `ApiError`.
    let answer = alpha.echo(&echo_request("hello i6 ", 101)?).await;
    let (status, error) = bad_request(answer)?;
    println!("\n== error demo: repeat: 101\nHTTP {status}\n{error:#?}");
    Ok(())
}

/// The proxy speaks HTTP/2 over cleartext only (HTTP/1.1 gets 505), so the
/// reqwest client must use HTTP/2 prior knowledge (reqwest `http2` feature).
fn h2c_client() -> reqwest::Result<reqwest::Client> {
    let builder = reqwest::Client::builder().http2_prior_knowledge();
    builder.timeout(Duration::from_secs(10)).build()
}

// ---- command line (pure) ----------------------------------------------------

const USAGE: &str = "usage: functional [-h] [--proxy URL]";

/// An `http://` proxy base URL without a trailing slash (h2c only).
struct ProxyUrl(String);

impl ProxyUrl {
    fn parse(raw: &str) -> Result<Self, String> {
        let url = raw.trim_end_matches('/');
        url.strip_prefix("http://")
            .filter(|host| !host.is_empty())
            .map(|_| Self(url.to_owned()))
            .ok_or_else(|| format!("proxy URL {raw:?} must start with http:// (h2c only)"))
    }

    /// Base URL of one API behind the proxy: `<proxy>/<api>`.
    fn api(&self, api: &str) -> String {
        format!("{}/{api}", self.0)
    }
}

enum Command {
    Run(ProxyUrl),
    Help,
}

/// The proxy is the last `--proxy`, else a non-empty `I6_PROXY_URL`, else the default.
fn parse_args<'a>(args: &'a [String], env_proxy: Option<&'a str>) -> Result<Command, String> {
    if args.iter().any(|arg| arg == "-h" || arg == "--help") {
        return Ok(Command::Help);
    }
    let raw = proxy_flag(args)?
        .or_else(|| env_proxy.filter(|value| !value.is_empty()))
        .unwrap_or("http://127.0.0.1:8080");
    ProxyUrl::parse(raw).map(Command::Run)
}

fn proxy_flag(args: &[String]) -> Result<Option<&str>, String> {
    match args {
        [] => Ok(None),
        [flag, value, rest @ ..] if flag == "--proxy" => Ok(proxy_flag(rest)?.or(Some(value))),
        [flag] if flag == "--proxy" => Err("--proxy: expected one argument".to_owned()),
        [arg, rest @ ..] => match arg.strip_prefix("--proxy=") {
            Some(value) => Ok(proxy_flag(rest)?.or(Some(value))),
            None => Err(format!("unrecognized argument: {arg}")),
        },
    }
}

// ---- requests and the reference model (pure) --------------------------------

/// progenitor turned the constraints into types: `message` is a length-checked
/// newtype and `repeat` a `NonZeroU32`, so building a request can fail.
fn echo_request(message: &str, repeat: u32) -> Result<EchoRequest, Failure> {
    Ok(EchoRequest {
        message: message.parse().map_err(invalid("message"))?,
        repeat: NonZeroU32::try_from(repeat).map_err(invalid("repeat"))?,
    })
}

fn reverse_request(text: &str, tags: &[&str], uppercase: bool) -> Result<ReverseRequest, Failure> {
    let tags = tags.iter().map(|tag| tag.parse().map_err(invalid("tags")));
    Ok(ReverseRequest {
        text: text.parse().map_err(invalid("text"))?,
        tags: tags.collect::<Result<_, _>>()?,
        uppercase,
    })
}

fn invalid<E: fmt::Display>(field: &'static str) -> impl Fn(E) -> Failure {
    move |error| Failure::Request(format!("{field}: {error}"))
}

/// Model of `echo`: `message` repeated `repeat` times, and that count.
fn expected_echo(request: &EchoRequest) -> (String, i64) {
    let times = request.repeat.get();
    let message = (0..times).map(|_| request.message.as_str()).collect();
    (message, i64::from(times))
}

/// Model of `reverse`: the text reversed by `char` (uppercased if asked), the tags unchanged.
fn expected_reverse(request: &ReverseRequest) -> (String, Vec<String>) {
    let reversed: String = request.text.chars().rev().collect();
    let tags = request.tags.iter().map(|tag| tag.as_str().to_owned());
    let text = if request.uppercase {
        reversed.to_uppercase()
    } else {
        reversed
    };
    (text, tags.collect())
}

fn verify_echo(request: &EchoRequest, answer: &EchoResponse) -> Result<(), Failure> {
    let actual = (answer.message.clone(), answer.repeated);
    check("echo-alpha echo", actual, expected_echo(request))
}

fn verify_reverse(request: &ReverseRequest, answer: &ReverseResponse) -> Result<(), Failure> {
    let actual = (answer.reversed.clone(), answer.tags.clone());
    check("echo-beta reverse", actual, expected_reverse(request))
}

/// The request must have been refused by a generated type; return why.
fn rejected_client_side<T: Debug>(built: Result<T, Failure>) -> Result<String, Failure> {
    match built {
        Err(Failure::Request(reason)) => Ok(reason),
        Err(other) => Err(other),
        Ok(request) => Err(Failure::Check(format!("{request:?} was accepted"))),
    }
}

/// The answer must be HTTP 400 with the generated `ApiError`, code `bad_request`.
fn bad_request(answer: Answer<EchoResponse>) -> Result<(StatusCode, ApiError), Failure> {
    match answer {
        Err(Error::ErrorResponse(response)) => {
            let (status, error) = (response.status(), response.into_inner());
            let expected = (StatusCode::BAD_REQUEST, "bad_request");
            check("error demo", (status, error.code.as_str()), expected)?;
            Ok((status, error))
        }
        Err(other) => Err(Failure::Call(describe("echo-alpha echo", &other))),
        Ok(reply) => Err(Failure::Check(format!("error demo: accepted {:?}", *reply))),
    }
}

// ---- outcomes, error descriptions and rendering (pure) ----------------------

/// Why the scenario stopped: a generated type refused a request value, a
/// call failed, or an answer differs from the model.
enum Failure {
    Request(String),
    Call(String),
    Check(String),
}

/// Result of the whole scenario.
enum Outcome {
    Passed,
    Failed(Failure),
}

fn check<T: PartialEq + Debug>(label: &str, actual: T, expected: T) -> Result<(), Failure> {
    (actual == expected).then_some(()).ok_or_else(move || {
        Failure::Check(format!("{label}: got {actual:?}, expected {expected:?}"))
    })
}

/// What a generated client method returns.
type Answer<T, E = ApiError> = Result<ResponseValue<T>, Error<E>>;

/// The success value of a call, or a [`Failure::Call`] describing the error.
fn answer<T, E: Debug>(operation: &str, result: Answer<T, E>) -> Result<T, Failure> {
    let describe = |error| Failure::Call(describe(operation, &error));
    result.map(ResponseValue::into_inner).map_err(describe)
}

/// One line for every kind of error the generated clients return.
fn describe<E: Debug>(operation: &str, error: &Error<E>) -> String {
    let detail = match error {
        Error::ErrorResponse(response) => format!("HTTP {}: {:?}", response.status(), **response),
        Error::UnexpectedResponse(response) => format!("undocumented HTTP {}", response.status()),
        Error::CommunicationError(cause) => format!("cannot reach the proxy: {}", chain(cause)),
        Error::InvalidUpgrade(cause) | Error::ResponseBodyError(cause) => chain(cause),
        Error::InvalidResponsePayload(_, cause) => format!("undecodable body: {cause}"),
        Error::InvalidRequest(message) | Error::Custom(message) => message.clone(),
    };
    format!("{operation}: {detail}")
}

/// An error and its sources on one line, skipping repeated messages.
fn chain(error: &(dyn std::error::Error + 'static)) -> String {
    let causes = std::iter::successors(error.source(), |cause| cause.source());
    causes
        .map(ToString::to_string)
        .fold(error.to_string(), |text, cause| {
            if text.contains(&cause) {
                text
            } else {
                format!("{text}: {cause}")
            }
        })
}

fn section(label: &str, value: &impl Debug) -> String {
    format!("\n== {label}\n{value:#?}")
}

fn render(outcome: &Outcome, proxy: &ProxyUrl) -> String {
    match outcome {
        Outcome::Passed => format!("\nall checks passed against {}", proxy.0),
        Outcome::Failed(Failure::Request(message)) => format!("error: invalid request: {message}"),
        Outcome::Failed(Failure::Call(message) | Failure::Check(message)) => {
            format!("error: {message}")
        }
    }
}

fn exit_code(outcome: &Outcome) -> ExitCode {
    match outcome {
        Outcome::Passed => ExitCode::SUCCESS,
        Outcome::Failed(_) => ExitCode::FAILURE,
    }
}
