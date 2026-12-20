//! Calls echo-alpha and echo-beta through the i6 platform with the clients
//! that progenitor generated from their `OpenAPI` documents, and checks each
//! answer against a table of expected lines. Functional core, imperative
//! shell: `main` and `run` do the I/O; everything else is a pure function.
//!
//! Usage: `functional [BASE_URL]` (default: `$I6_BASE_URL`, then
//! `https://localhost:8443`). Trust a private CA with `SSL_CERT_FILE=ca.pem`.
//! Exit status: 0 when everything matched, 1 on any failure, 2 for bad usage.

use std::collections::BTreeMap;
use std::fmt::{Debug, Display};
use std::num::NonZeroU32;
use std::process::ExitCode;
use std::str::FromStr;

use echo_alpha::types::EchoStyle::{Plain, Shout};
use echo_alpha::types::{EchoError, EchoRequest, EchoResponse, EchoStyle};
use echo_alpha::{Error, ResponseValue};
use echo_beta::types::{
    Case, CaseStyle, Replace, Reverse, StepKind, Transform, TransformError, TransformRequest,
    TransformResponse, Truncate,
};

// ---- imperative shell -------------------------------------------------------

#[tokio::main(flavor = "current_thread")]
async fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let env_base = std::env::var("I6_BASE_URL").ok();
    let (outcome, code) = match parse_args(&args, env_base.as_deref()) {
        Ok(None) => (Ok(USAGE.to_owned()), ExitCode::SUCCESS),
        Ok(Some(base)) => match run(&base).await {
            Ok(()) => (
                Ok(format!("\nall checks passed against {base}")),
                ExitCode::SUCCESS,
            ),
            Err(message) => (Err(format!("error: {message}")), ExitCode::FAILURE),
        },
        Err(message) => (Err(format!("{USAGE}\nerror: {message}")), ExitCode::from(2)),
    };
    match outcome {
        Ok(text) => println!("{text}"),
        Err(text) => eprintln!("{text}"),
    }
    code
}

/// Run the scenarios in order: call, print the answer, check the expected lines.
async fn run(base: &str) -> Result<(), String> {
    // Always set the base URL: the documents' `servers` entry names the host
    // they were fetched from, not this one.
    let alpha = echo_alpha::Client::new(&format!("{base}/echo-alpha")).map_err(|e| chain(&e))?;
    let beta = echo_beta::Client::new(&format!("{base}/echo-beta")).map_err(|e| chain(&e))?;
    for (index, (title, call, expected)) in scenarios()?.into_iter().enumerate() {
        println!("{}== {title}", if index == 0 { "" } else { "\n" });
        let lines = match call {
            Call::Echo(body) => observe(alpha.echo(&body).await, echoed, echo_error),
            Call::Transform(body) => observe(beta.transform(&body).await, transformed, step_error),
        };
        let lines = lines.map_err(|detail| format!("{title}: {detail}"))?;
        println!("{}", lines.join("\n"));
        check(title, &lines, expected)?;
    }
    Ok(())
}

// ---- command line (pure) ----------------------------------------------------

const USAGE: &str = "usage: functional [-h] [BASE_URL]";
const DEFAULT: &str = "https://localhost:8443";

/// `None` for help; else the argument, a non-empty `I6_BASE_URL` or the default.
fn parse_args(args: &[String], env_base: Option<&str>) -> Result<Option<String>, String> {
    let base = match args {
        [flag] if flag == "-h" || flag == "--help" => return Ok(None),
        [flag] if flag.starts_with('-') => return Err(format!("unrecognized option: {flag}")),
        [base] => base.as_str(),
        [] => env_base
            .filter(|value| !value.is_empty())
            .unwrap_or(DEFAULT),
        _ => return Err("expected at most one argument".to_owned()),
    };
    Ok(Some(base.trim_end_matches('/').to_owned()))
}

// ---- the scenario table (pure) ----------------------------------------------

enum Call {
    Echo(EchoRequest),
    Transform(TransformRequest),
}

/// A title, the request, and lines its answer must contain.
type Scenario = (&'static str, Call, &'static [&'static str]);

/// Building a request can fail: progenitor turned `maxLength` into checked
/// newtypes and `repeat` (`minimum: 1`) into a `NonZeroU32`.
#[rustfmt::skip] // a table: one scenario, then the lines its answer must contain
fn scenarios() -> Result<[Scenario; 8], String> {
    let reverse = Transform::Reverse(Reverse {});
    let title = Transform::Case(Case { style: CaseStyle::Title });
    let pipeline = vec![title, replace("World", "There")?, reverse.clone(), truncate(5)];
    Ok([
        ("echo (plain)", echo("hello i6 ", 3, Plain)?,
            &["message: hello i6 hello i6 hello i6 ", "repeated: 3", "style: plain"]),
        ("echo (style: shout)", echo("hello i6", 2, Shout)?,
            &["message: HELLO I6HELLO I6", "style: shout"]),
        ("transform", transform("hello world", pipeline)?,
            &["result: erehT", "applied: 4",
              "step 0: case -> Hello World", "step 1: replace -> Hello There",
              "step 2: reverse -> erehT olleH", "step 3: truncate -> erehT",
              "steps echoed back: 4", r#"stats: {"chars_in": 11, "chars_out": 5, "steps": 4}"#]),
        ("error: ForbiddenWord", echo("top secret plan", 1, Plain)?,
            &["status: 422", "x-amzn-errortype: ForbiddenWord", "word: secret"]),
        ("error: QuotaExceeded", echo("trigger:quota", 1, Plain)?,
            &["status: 429", "retry-after: 1", "retry_after_ms: 1000"]),
        ("error: ValidationError", echo("hello i6 ", 101, Plain)?,
            &["status: 400", "field: repeat"]),
        ("error: TooManySteps", transform("hello world", vec![reverse; 17])?,
            &["status: 400", "max: 16"]),
        ("error: EmptyPattern", transform("x", vec![replace("", "y")?])?,
            &["status: 422", "step_index: 0"]),
    ])
}

/// No builder and no `Option`: `repeat` and `style` are always set (and sent).
fn echo(message: &str, repeat: u32, style: EchoStyle) -> Result<Call, String> {
    let repeat = NonZeroU32::try_from(repeat).map_err(|error| format!("repeat: {error}"))?;
    let message = parse(message)?;
    Ok(Call::Echo(EchoRequest {
        message,
        repeat,
        style,
    }))
}

fn transform(text: &str, steps: Vec<Transform>) -> Result<Call, String> {
    let text = parse(text)?;
    Ok(Call::Transform(TransformRequest { text, steps }))
}

/// `Transform` is an externally tagged enum: `{"replace":{"from":..,"to":..}}`.
fn replace(from: &str, to: &str) -> Result<Transform, String> {
    let (from, to) = (parse(from)?, parse(to)?);
    Ok(Transform::Replace(Replace { from, to }))
}

fn truncate(max_chars: i64) -> Transform {
    Transform::Truncate(Truncate { max_chars })
}

fn parse<T: FromStr<Err: Display>>(value: &str) -> Result<T, String> {
    value.parse().map_err(|error| format!("{value:?}: {error}"))
}

// ---- observing the generated types (pure) -----------------------------------

fn line(name: &str, value: impl Display) -> String {
    format!("{name}: {value}")
}

/// The lines of the answer, or of the documented error response.
fn observe<T, E: Debug>(
    result: Result<ResponseValue<T>, Error<E>>,
    answer: fn(&T) -> Vec<String>,
    error: fn(&E) -> Vec<String>,
) -> Result<Vec<String>, String> {
    match result {
        Ok(response) => Ok(answer(&response)),
        // Every error status of an operation decodes into one generated enum.
        Err(Error::ErrorResponse(response)) => {
            // Declared in the documents, but progenitor ignores response headers
            // (and never retries): read untyped, each line only when sent.
            let headers = ["x-amzn-errortype", "retry-after"].map(|name| {
                let value = response.headers().get(name).and_then(|v| v.to_str().ok());
                value.map(|value| line(name, value))
            });
            let status = line("status", response.status().as_u16());
            let head = std::iter::once(status).chain(headers.into_iter().flatten());
            Ok(head.chain(error(&response)).collect())
        }
        Err(other) => Err(describe(&other)),
    }
}

fn echoed(echo: &EchoResponse) -> Vec<String> {
    let (message, style) = (line("message", &echo.message), line("style", echo.style));
    vec![message, line("repeated", echo.repeated), style]
}

fn transformed(answer: &TransformResponse) -> Vec<String> {
    let applied = answer.applied.iter();
    let steps = applied
        .clone()
        .map(|s| format!("step {}: {} -> {}", s.step_index, s.kind, s.output));
    // Each applied step carries its request step back as a `Transform`.
    let echoed = applied.filter(|step| kind(&step.step) == step.kind).count();
    let stats: BTreeMap<_, _> = answer.stats.iter().collect();
    let (count, stats) = (
        line("applied", answer.applied.len()),
        line("stats", format!("{stats:?}")),
    );
    let head = [line("result", &answer.result), count];
    let tail = [line("steps echoed back", echoed), stats];
    head.into_iter().chain(steps).chain(tail).collect()
}

fn kind(step: &Transform) -> StepKind {
    match step {
        Transform::Reverse(_) => StepKind::Reverse,
        Transform::Case(_) => StepKind::Case,
        Transform::Replace(_) => StepKind::Replace,
        Transform::Truncate(_) => StepKind::Truncate,
    }
}

/// Exhaustive: a new error type in the document is a compile error here.
fn echo_error(error: &EchoError) -> Vec<String> {
    match error {
        EchoError::ForbiddenWord(e) => typed(e.code, &e.message, &[line("word", &e.word)]),
        // `x-i6-error: {retryable: true}` is not carried into the client.
        EchoError::QuotaExceeded(e) => typed(
            e.code,
            &e.message,
            &[line("retry_after_ms", e.retry_after_ms)],
        ),
        EchoError::ValidationError(e) => typed(
            e.code,
            &e.message,
            &[line("field", &e.field), line("reason", &e.reason)],
        ),
        EchoError::BadRequest(_)
        | EchoError::NotFound(_)
        | EchoError::PayloadTooLarge(_)
        | EchoError::UnsupportedMediaType(_)
        | EchoError::OutputTooLarge(_)
        | EchoError::InternalError(_)
        | EchoError::BadGateway(_)
        | EchoError::ServiceUnavailable(_)
        | EchoError::GatewayTimeout(_)
        | EchoError::ApiError(_) => vec![format!("unexpected: {error:?}")],
    }
}

fn step_error(error: &TransformError) -> Vec<String> {
    match error {
        TransformError::TooManySteps(e) => typed(e.code, &e.message, &[line("max", e.max)]),
        TransformError::EmptyPattern(e) => {
            typed(e.code, &e.message, &[line("step_index", e.step_index)])
        }
        TransformError::BadRequest(_)
        | TransformError::ValidationError(_)
        | TransformError::NotFound(_)
        | TransformError::PayloadTooLarge(_)
        | TransformError::UnsupportedMediaType(_)
        | TransformError::ResultTooLarge(_)
        | TransformError::InternalError(_)
        | TransformError::BadGateway(_)
        | TransformError::ServiceUnavailable(_)
        | TransformError::GatewayTimeout(_)
        | TransformError::ApiError(_) => vec![format!("unexpected: {error:?}")],
    }
}

fn typed(code: impl Display, message: &str, fields: &[String]) -> Vec<String> {
    let head = [line("code", code), line("message", message)];
    head.into_iter().chain(fields.iter().cloned()).collect()
}

// ---- checks and error text (pure) -------------------------------------------

/// The first expected line that is missing from the answer, as an error.
fn check(title: &str, lines: &[String], expected: &[&str]) -> Result<(), String> {
    let missing = expected
        .iter()
        .find(|&&want| !lines.iter().any(|got| got == want));
    missing.map_or(Ok(()), |want| {
        Err(format!("{title}: expected the line {want:?}"))
    })
}

/// One line for every kind of error the generated clients return.
fn describe<E: Debug>(error: &Error<E>) -> String {
    match error {
        Error::ErrorResponse(response) => format!("HTTP {}: {:?}", response.status(), **response),
        Error::UnexpectedResponse(response) => format!("undocumented HTTP {}", response.status()),
        Error::CommunicationError(cause) => format!("cannot reach the platform: {}", chain(cause)),
        Error::InvalidUpgrade(cause) | Error::ResponseBodyError(cause) => chain(cause),
        Error::InvalidResponsePayload(_, cause) => format!("undecodable body: {cause}"),
        Error::InvalidRequest(message) | Error::Custom(message) => message.clone(),
    }
}

/// An error and its sources on one line.
fn chain(error: &(dyn std::error::Error + 'static)) -> String {
    let causes = std::iter::successors(error.source(), |cause| cause.source());
    causes.fold(error.to_string(), |text, cause| format!("{text}: {cause}"))
}
