//! Calls echo-alpha and echo-beta through the i6 proxy with the clients that
//! progenitor generated from their OpenAPI documents, and checks the answers.
//!
//! Usage: idiomatic [BASE_URL]  (default: $I6_BASE_URL, then https://localhost:8443)
//! Trust a private CA with `SSL_CERT_FILE=ca.pem`. Exit status: 0 when
//! everything matched; 1 when a call fails (including an unreachable
//! platform); 2 for bad arguments; a failed check panics (101).

use std::error::Error;
use std::num::NonZeroU32;

use echo_alpha::types::{EchoError, EchoRequest, EchoStyle};
use echo_beta::types::{
    Case, CaseStyle, Replace, Reverse, StepKind, Transform, TransformError, TransformRequest,
    Truncate,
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
            "step {}: {} -> {:?}",
            applied.step_index, applied.kind, applied.output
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
    // (`EchoError`, `TransformError`); `status()` says which status it was.
    println!("\n== error: ForbiddenWord");
    let request = EchoRequest {
        message: "top secret plan".parse()?,
        repeat: NonZeroU32::new(1).unwrap(),
        style: EchoStyle::Plain,
    };
    match alpha.echo(&request).await {
        Err(echo_alpha::Error::ErrorResponse(response)) => {
            // Declared in the document (an enum per status), but progenitor
            // ignores response headers: read it off the response.
            let errortype = response.headers().get("x-amzn-errortype").cloned();
            println!(
                "status: {}\nx-amzn-errortype: {errortype:?}",
                response.status()
            );
            match response.into_inner() {
                EchoError::ForbiddenWord(error) => {
                    println!(
                        "code: {}\nmessage: {}\nword: {}",
                        error.code, error.message, error.word
                    );
                    assert_eq!(error.word, "secret");
                }
                other => panic!("expected ForbiddenWord, got {other:?}"),
            }
        }
        other => panic!("expected an error response, got {other:?}"),
    }

    println!("\n== error: QuotaExceeded");
    let request = EchoRequest {
        message: "trigger:quota".parse()?,
        repeat: NonZeroU32::new(1).unwrap(),
        style: EchoStyle::Plain,
    };
    match alpha.echo(&request).await {
        Err(echo_alpha::Error::ErrorResponse(response)) => {
            // Neither `x-i6-error: {retryable: true}` nor the declared
            // `Retry-After` header is carried into the client; it never retries.
            let retry_after = response.headers().get("retry-after").cloned();
            println!(
                "status: {}\nRetry-After: {retry_after:?}",
                response.status()
            );
            assert_eq!(retry_after.unwrap().to_str()?, "1");
            match response.into_inner() {
                EchoError::QuotaExceeded(error) => {
                    println!(
                        "code: {}\nretry_after_ms: {}",
                        error.code, error.retry_after_ms
                    );
                    assert_eq!(error.retry_after_ms, 1000);
                }
                other => panic!("expected QuotaExceeded, got {other:?}"),
            }
        }
        other => panic!("expected an error response, got {other:?}"),
    }

    println!("\n== error: ValidationError");
    // `maximum: 100` is not checked client-side, so `repeat: 101` builds.
    let request = EchoRequest {
        message: "hello i6 ".parse()?,
        repeat: NonZeroU32::new(101).unwrap(),
        style: EchoStyle::Plain,
    };
    match alpha.echo(&request).await {
        Err(echo_alpha::Error::ErrorResponse(response)) => {
            println!("status: {}", response.status());
            match response.into_inner() {
                EchoError::ValidationError(error) => {
                    println!("field: {}\nreason: {}", error.field, error.reason);
                    assert_eq!(error.field, "repeat");
                }
                other => panic!("expected ValidationError, got {other:?}"),
            }
        }
        other => panic!("expected an error response, got {other:?}"),
    }

    println!("\n== error: TooManySteps");
    let request = TransformRequest {
        text: "hello world".parse()?,
        steps: vec![Transform::Reverse(Reverse {}); 17],
    };
    match beta.transform(&request).await {
        Err(echo_beta::Error::ErrorResponse(response)) => {
            println!("status: {}", response.status());
            match response.into_inner() {
                TransformError::TooManySteps(error) => {
                    println!("code: {}\nmax: {}", error.code, error.max);
                    assert_eq!(error.max, 16);
                }
                other => panic!("expected TooManySteps, got {other:?}"),
            }
        }
        other => panic!("expected an error response, got {other:?}"),
    }

    println!("\n== error: EmptyPattern");
    let request = TransformRequest {
        text: "x".parse()?,
        steps: vec![Transform::Replace(Replace {
            from: "".parse()?,
            to: "y".parse()?,
        })],
    };
    match beta.transform(&request).await {
        Err(echo_beta::Error::ErrorResponse(response)) => {
            println!("status: {}", response.status());
            match response.into_inner() {
                TransformError::EmptyPattern(error) => {
                    println!("code: {}\nstep_index: {}", error.code, error.step_index);
                    assert_eq!(error.step_index, 0);
                }
                other => panic!("expected EmptyPattern, got {other:?}"),
            }
        }
        other => panic!("expected an error response, got {other:?}"),
    }

    println!("\nall checks passed against {base}");
    Ok(())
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
