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
use echo_alpha::types::{EchoError, EchoRequest, EchoResponse, EchoStyle, InfoError};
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
    let outcome = match parse_args(&args, env_base.as_deref()) {
        Ok(None) => Ok(USAGE.to_owned()),
        Ok(Some(base)) => run(&base).await.map_err(|m| (1, format!("error: {m}"))),
        Err(message) => Err((2, format!("{USAGE}\nerror: {message}"))),
    };
    match &outcome {
        Ok(text) => println!("{text}"),
        Err((_, text)) => eprintln!("{text}"),
    }
    ExitCode::from(outcome.err().map_or(0, |(code, _)| code))
}

/// Run the scenarios in order: call, print the answer, check the expected lines.
async fn run(base: &str) -> Result<String, String> {
    // Always set the base URL: the documents' `servers` entry names the host
    // they were fetched from, not this one. The trailing `/` of `odd` makes
    // the path `/echo-alpha//info`, which the proxy refuses with a 400.
    let client = |api: &str| echo_alpha::Client::new(&format!("{base}/{api}"));
    let (alpha, odd) = (client("echo-alpha"), client("echo-alpha/"));
    let (alpha, odd) = (alpha.map_err(|e| chain(&e))?, odd.map_err(|e| chain(&e))?);
    let beta = echo_beta::Client::new(&format!("{base}/echo-beta")).map_err(|e| chain(&e))?;
    for (index, (title, call, expected)) in scenarios()?.into_iter().enumerate() {
        println!("{}== {title}", if index == 0 { "" } else { "\n" });
        let lines = match call {
            Call::Echo(body) => observe(alpha.echo(&body).await, echoed, echo_error),
            Call::Transform(body) => observe(beta.transform(&body).await, transformed, step_error),
            Call::Info => observe(odd.info().await, |_| Vec::new(), info_error),
            Call::Refused(reason) => Ok(vec![line("refused", reason)]),
        };
        let lines = lines.map_err(|detail| format!("{title}: {detail}"))?;
        println!("{}", lines.join("\n"));
        check(title, &lines, expected)?;
    }
    Ok(format!("\nall checks passed against {base}"))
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
        [] => env_base.filter(|v| !v.is_empty()).unwrap_or(DEFAULT),
        _ => return Err("expected at most one argument".to_owned()),
    };
    Ok(Some(base.trim_end_matches('/').to_owned()))
}

// ---- the scenario table (pure) ----------------------------------------------

enum Call {
    Echo(EchoRequest),
    Transform(TransformRequest),
    /// echo-alpha `info` through the client with the trailing `/`.
    Info,
    /// A request the generated types refuse to build; nothing is sent.
    Refused(String),
}

/// A title, the request, and lines its answer must contain.
type Scenario = (&'static str, Call, &'static [&'static str]);

/// Building a request can fail: progenitor turned `maxLength`/`minLength`
/// into checked newtypes and `repeat` (`minimum: 1`) into a `NonZeroU32`.
#[rustfmt::skip] // a table: one scenario, then the lines its answer must contain
fn scenarios() -> Result<[Scenario; 10], String> {
    let reverse = Transform::Reverse(Reverse {});
    let title = Transform::Case(Case { style: CaseStyle::Title });
    let pipeline = vec![title, replace("World", "There")?, reverse.clone(), truncate(5)];
    let too_large = vec![reverse.clone(), replace("a", &"b".repeat(64))?];
    Ok([
        ("echo (plain)", echo("hello i6 ", 3, Plain)?,
            &["message: hello i6 hello i6 hello i6 ", "repeated: 3", "style: plain"]),
        ("echo (style: shout)", echo("hello i6", 2, Shout)?,
            &["message: HELLO I6HELLO I6", "style: shout"]),
        ("transform", transform("hello world", pipeline)?,
            &["result: erehT", "applied: 4", "step 0: case(title) -> Hello World",
              "step 1: replace(World, There) -> Hello There",
              "step 2: reverse() -> erehT olleH", "step 3: truncate(5) -> erehT",
              "steps echoed back: 4", r#"stats: {"chars_in": 11, "chars_out": 5, "steps": 4}"#]),
        ("error: ForbiddenWord", echo("top secret plan", 1, Plain)?,
            &["status: 422", "x-amzn-errortype: ForbiddenWord", "word: secret"]),
        ("error: QuotaExceeded", echo("trigger:quota", 1, Plain)?,
            &["status: 429", "retry-after: 1", "retry_after_ms: 1000"]),
        // `repeat: 0` can't be built (`NonZeroU32`): trigger the server-side
        // check instead, 1001 characters × 100.
        ("error: ValidationError (repeat)", echo(&"x".repeat(1001), 100, Plain)?,
            &["status: 400", "x-amzn-errortype: ValidationError", "field: repeat",
              "reason: the output would be 100100 characters; at most 100000 are allowed"]),
        // `maxItems: 16` is not checked client-side: `steps` is a plain `Vec`.
        ("error: ValidationError (steps)", transform("x", vec![reverse; 17])?,
            &["status: 400", "field: steps", "reason: must have at most 16 items"]),
        // `minLength: 1` is checked by the `ReplaceFrom` newtype: nothing is sent.
        ("refused locally: steps[0].replace.from", match replace("", "x") {
            Ok(step) => transform("x", vec![step])?, Err(reason) => Call::Refused(reason) },
            &[r#"refused: "": shorter than 1 characters"#]),
        ("error: ResultTooLarge", transform(&"a".repeat(200), too_large)?,
            &["status: 422", "x-amzn-errortype: ResultTooLarge", "step_index: 1",
              "max_chars: 10000"]),
        // `info` declares no 400: it decodes as the open `4XX` `UnknownError`.
        ("error: UnknownError (undeclared 400)", Call::Info,
            &["status: 400", "x-amzn-errortype: ValidationError", "code: ValidationError",
              "message: empty path segment"]),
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
    let steps = answer.applied.iter().map(|s| {
        let args = step(&s.step).1;
        format!("step {}: {}({args}) -> {}", s.step_index, s.kind, s.output)
    });
    // Each applied step carries its request step back as a `Transform`.
    let echoed = answer.applied.iter().filter(|a| step(&a.step).0 == a.kind);
    let (echoed, count) = (echoed.count(), answer.applied.len());
    let stats = format!("{:?}", answer.stats.iter().collect::<BTreeMap<_, _>>());
    let head = [line("result", &answer.result), line("applied", count)];
    let tail = [line("steps echoed back", echoed), line("stats", stats)];
    head.into_iter().chain(steps).chain(tail).collect()
}

/// The kind of a step and its arguments.
fn step(step: &Transform) -> (StepKind, String) {
    match step {
        Transform::Reverse(_) => (StepKind::Reverse, String::new()),
        Transform::Case(case) => (StepKind::Case, case.style.to_string()),
        Transform::Replace(r) => (StepKind::Replace, format!("{}, {}", *r.from, *r.to)),
        Transform::Truncate(t) => (StepKind::Truncate, t.max_chars.to_string()),
    }
}

/// `errors!(value, Enum; A(x, y), B)` is an exhaustive `match`: the lines
/// `code`, `message` and the listed fields of the variant `value` holds.
macro_rules! errors {
    ($value:expr, $enum:ident; $($variant:ident $(($($field:ident),+))?),+) => {
        match $value {
            $($enum::$variant(e) => vec![line("code", &e.code), line("message", &e.message)
                $($(, line(stringify!($field), &e.$field))+)?],)+
        }
    };
}

/// A new error type in the document is a compile error here.
fn echo_error(error: &EchoError) -> Vec<String> {
    // `x-i6-error: {retryable: true}` is not carried into the client.
    errors!(error, EchoError;
        ForbiddenWord(word), QuotaExceeded(retry_after_ms), ValidationError(field, reason),
        NotFound, PayloadTooLarge, UnsupportedMediaType, InternalError, BadGateway,
        ServiceUnavailable, GatewayTimeout, UnknownError)
}

fn step_error(error: &TransformError) -> Vec<String> {
    errors!(error, TransformError;
        ValidationError(field, reason), ResultTooLarge(step_index, max_chars),
        NotFound, PayloadTooLarge, UnsupportedMediaType, InternalError, BadGateway,
        ServiceUnavailable, GatewayTimeout, UnknownError)
}

/// `UnknownError` is open, but keeps only `code` and `message`.
fn info_error(error: &InfoError) -> Vec<String> {
    errors!(error, InfoError;
        NotFound, InternalError, BadGateway, ServiceUnavailable, GatewayTimeout, UnknownError)
}

// ---- checks and error text (pure) -------------------------------------------

/// The first expected line missing from the answer, or a `x-amzn-errortype`
/// that differs from the body's `code`, as an error.
fn check(title: &str, lines: &[String], expected: &[&str]) -> Result<(), String> {
    let value = |name: &str| lines.iter().find_map(|got| got.strip_prefix(name));
    let (header, code) = (value("x-amzn-errortype: "), value("code: "));
    let has = |want: &str| lines.iter().any(|got| got == want);
    match (expected.iter().find(|want| !has(want)), header == code) {
        (Some(want), _) => Err(format!("{title}: expected the line {want:?}")),
        (None, false) => Err(format!("{title}: x-amzn-errortype is not the code")),
        (None, true) => Ok(()),
    }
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
