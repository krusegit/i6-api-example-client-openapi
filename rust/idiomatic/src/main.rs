//! Calls echo-alpha and echo-beta through the i6 proxy with the clients that
//! progenitor generated from their OpenAPI documents, and checks the answers.
//!
//! Usage: idiomatic [BASE_URL]  (default: $I6_BASE_URL, then https://localhost:8443)
//! Trust a private CA with `SSL_CERT_FILE=ca.pem`. Exit status: 0 when
//! everything matched; 1 when a call fails (including an unreachable
//! platform); 2 for bad arguments; a failed check panics (101).

use std::error::Error;
use std::fmt::Debug;
use std::num::NonZeroU32;

use echo_alpha::ResponseValue;
use echo_alpha::types::{EchoError, EchoRequest, EchoStyle, InfoError};
use echo_beta::types::{
    Case, CaseStyle, Replace, ReplaceFrom, Reverse, StepKind, Transform, TransformError,
    TransformRequest, Truncate,
};

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), Box<dyn Error>> {
    let base = base_url();
    // Always set the base URL: the documents' `servers` entry names the host
    // they were fetched from, not this one.
    let alpha = echo_alpha::Client::new(&format!("{base}/echo-alpha"))?;
    let beta = echo_beta::Client::new(&format!("{base}/echo-beta"))?;

    println!("== echo (plain)");
    // No builder and no `Option`: `repeat` and `style` must be written out,
    // even though the document gives them defaults (1 and "plain").
    let request = EchoRequest {
        message: "hello i6 ".parse()?,
        repeat: NonZeroU32::new(3).unwrap(),
        style: EchoStyle::Plain,
    };
    let echoed = alpha.echo(&request).await?.into_inner();
    println!(
        "message: {:?}\nrepeated: {}\nstyle: {}",
        echoed.message, echoed.repeated, echoed.style
    );
    assert_eq!(echoed.message, "hello i6 hello i6 hello i6 ");
    assert_eq!(echoed.repeated, 3);
    assert_eq!(echoed.style, EchoStyle::Plain);

    println!("\n== echo (style: shout)");
    let request = EchoRequest {
        message: "hello i6".parse()?,
        repeat: NonZeroU32::new(2).unwrap(),
        style: EchoStyle::Shout,
    };
    let echoed = alpha.echo(&request).await?.into_inner();
    println!("message: {:?}\nstyle: {}", echoed.message, echoed.style);
    assert_eq!(echoed.message, "HELLO I6HELLO I6");
    assert_eq!(echoed.style, EchoStyle::Shout);

    println!("\n== transform");
    // `Transform` is an externally tagged enum: `{"case":{"style":"title"}}`.
    let request = TransformRequest {
        text: "hello world".parse()?,
        steps: vec![
            Transform::Case(Case {
                style: CaseStyle::Title,
            }),
            Transform::Replace(Replace {
                from: "World".parse()?,
                to: "There".parse()?,
            }),
            Transform::Reverse(Reverse {}),
            Transform::Truncate(Truncate { max_chars: 5 }),
        ],
    };
    let transformed = beta.transform(&request).await?.into_inner();
    println!("result: {:?}", transformed.result);
    for applied in &transformed.applied {
        println!(
            "step {}: {} {:?} -> {:?}",
            applied.step_index, applied.kind, applied.step, applied.output
        );
        // Each applied step echoes its request step back as a `Transform`.
        assert!(matches!(
            (&applied.step, applied.kind),
            (Transform::Reverse(_), StepKind::Reverse)
                | (Transform::Case(_), StepKind::Case)
                | (Transform::Replace(_), StepKind::Replace)
                | (Transform::Truncate(_), StepKind::Truncate)
        ));
    }
    let mut stats: Vec<_> = transformed.stats.iter().collect();
    stats.sort();
    println!("stats: {stats:?}");
    assert_eq!(transformed.result, "erehT");
    assert_eq!(transformed.applied.len(), 4);
    assert_eq!(transformed.stats["chars_in"], 11);
    assert_eq!(transformed.stats["chars_out"], 5);
    assert_eq!(transformed.stats["steps"], 4);

    // Every error status of an operation decodes into one generated enum
    // (`EchoError`, `TransformError`, `InfoError`); `status()` says which
    // status it was.
    println!("\n== error: ForbiddenWord");
    let request = EchoRequest {
        message: "top secret plan".parse()?,
        repeat: NonZeroU32::new(1).unwrap(),
        style: EchoStyle::Plain,
    };
    let response = error_response(alpha.echo(&request).await, 422);
    let errortype = errortype_header(&response);
    match response.into_inner() {
        EchoError::ForbiddenWord(error) => {
            println!("code: {}\nword: {}", error.code, error.word);
            assert_eq!(errortype, error.code.to_string());
            assert_eq!(error.word, "secret");
        }
        other => panic!("expected ForbiddenWord, got {other:?}"),
    }

    println!("\n== error: QuotaExceeded");
    let request = EchoRequest {
        message: "trigger:quota".parse()?,
        repeat: NonZeroU32::new(1).unwrap(),
        style: EchoStyle::Plain,
    };
    let response = error_response(alpha.echo(&request).await, 429);
    let errortype = errortype_header(&response);
    // `Retry-After` is declared on the 429, but progenitor ignores response
    // headers (and never retries): read it off the response.
    let retry_after = response.headers()["retry-after"].to_str()?.to_owned();
    println!("retry-after: {retry_after}");
    assert_eq!(retry_after, "1");
    match response.into_inner() {
        EchoError::QuotaExceeded(error) => {
            println!(
                "code: {}\nretry_after_ms: {}",
                error.code, error.retry_after_ms
            );
            assert_eq!(errortype, error.code.to_string());
            assert_eq!(error.retry_after_ms, 1000);
        }
        other => panic!("expected QuotaExceeded, got {other:?}"),
    }

    println!("\n== error: ValidationError (repeat)");
    // `repeat` (`minimum: 1`) is a `NonZeroU32`, so `repeat: 0` can't be
    // built. Trigger the server-side check instead: 1001 × 100 characters.
    assert!(NonZeroU32::new(0).is_none());
    let request = EchoRequest {
        message: "x".repeat(1001).parse()?,
        repeat: NonZeroU32::new(100).unwrap(),
        style: EchoStyle::Plain,
    };
    let response = error_response(alpha.echo(&request).await, 400);
    let errortype = errortype_header(&response);
    match response.into_inner() {
        EchoError::ValidationError(error) => {
            println!("field: {}\nreason: {}", error.field, error.reason);
            assert_eq!(errortype, error.code.to_string());
            assert_eq!(error.field, "repeat");
            assert_eq!(
                error.reason,
                "the output would be 100100 characters; at most 100000 are allowed"
            );
        }
        other => panic!("expected ValidationError, got {other:?}"),
    }

    println!("\n== error: ValidationError (steps)");
    // `maxItems: 16` is not checked client-side: `steps` is a plain `Vec`.
    let request = TransformRequest {
        text: "x".parse()?,
        steps: vec![Transform::Reverse(Reverse {}); 17],
    };
    let response = error_response(beta.transform(&request).await, 400);
    let errortype = errortype_header(&response);
    match response.into_inner() {
        TransformError::ValidationError(error) => {
            println!("field: {}\nreason: {}", error.field, error.reason);
            assert_eq!(errortype, error.code.to_string());
            assert_eq!(error.field, "steps");
            assert_eq!(error.reason, "must have at most 16 items");
        }
        other => panic!("expected ValidationError, got {other:?}"),
    }

    println!("\n== refused locally: steps[0].replace.from");
    // `minLength: 1` is checked by the generated `ReplaceFrom` newtype, so a
    // request with an empty pattern can't be built and is never sent.
    let refused = "".parse::<ReplaceFrom>().unwrap_err();
    println!("refused: {refused}");
    assert_eq!(refused.to_string(), "shorter than 1 characters");

    println!("\n== error: ResultTooLarge");
    let request = TransformRequest {
        text: "a".repeat(200).parse()?,
        steps: vec![
            Transform::Reverse(Reverse {}),
            Transform::Replace(Replace {
                from: "a".parse()?,
                to: "b".repeat(64).parse()?,
            }),
        ],
    };
    let response = error_response(beta.transform(&request).await, 422);
    let errortype = errortype_header(&response);
    match response.into_inner() {
        TransformError::ResultTooLarge(error) => {
            println!(
                "step_index: {}\nmax_chars: {}",
                error.step_index, error.max_chars
            );
            assert_eq!(errortype, error.code.to_string());
            assert_eq!(error.step_index, 1);
            assert_eq!(error.max_chars, 10000);
        }
        other => panic!("expected ResultTooLarge, got {other:?}"),
    }

    println!("\n== error: UnknownError (undeclared 400)");
    // `info` declares no 400. A trailing slash makes the path
    // `/echo-alpha//info`, which the proxy refuses with a `ValidationError`;
    // it decodes as the open `4XX` fallback `UnknownError`.
    let odd = echo_alpha::Client::new(&format!("{base}/echo-alpha/"))?;
    let response = error_response(odd.info().await, 400);
    let errortype = errortype_header(&response);
    match response.into_inner() {
        // Only `code` and `message`: the extra members (`field`, `reason`)
        // are accepted but not kept.
        InfoError::UnknownError(error) => {
            println!("code: {}\nmessage: {}", error.code, error.message);
            assert_eq!(errortype, error.code);
            assert_eq!(error.code, "ValidationError");
        }
        other => panic!("expected UnknownError, got {other:?}"),
    }

    println!("\nall checks passed against {base}");
    Ok(())
}

/// The documented error response of a call, after checking its status.
fn error_response<T: Debug, E: Debug>(
    result: Result<ResponseValue<T>, echo_alpha::Error<E>>,
    status: u16,
) -> ResponseValue<E> {
    match result {
        Err(echo_alpha::Error::ErrorResponse(response)) => {
            println!("status: {}", response.status());
            assert_eq!(response.status().as_u16(), status);
            response
        }
        other => panic!("expected HTTP {status}, got {other:?}"),
    }
}

/// The `x-amzn-errortype` header. It is declared in the documents (an enum
/// per status), but progenitor ignores response headers.
fn errortype_header<E>(response: &ResponseValue<E>) -> String {
    let value = response.headers()["x-amzn-errortype"].to_str().unwrap();
    println!("x-amzn-errortype: {value}");
    value.to_owned()
}

/// The base URL: the one argument, else `I6_BASE_URL`, else the default.
fn base_url() -> String {
    let usage = "usage: idiomatic [-h] [BASE_URL]";
    let args: Vec<String> = std::env::args().skip(1).collect();
    let base = match args.as_slice() {
        [flag] if flag == "-h" || flag == "--help" => {
            println!("{usage}");
            std::process::exit(0);
        }
        [base] => base.clone(),
        [] => std::env::var("I6_BASE_URL")
            .ok()
            .filter(|value| !value.is_empty())
            .unwrap_or_else(|| "https://localhost:8443".to_string()),
        _ => {
            eprintln!("{usage}\nerror: expected at most one argument");
            std::process::exit(2);
        }
    };
    base.trim_end_matches('/').to_string()
}
