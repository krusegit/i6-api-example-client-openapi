//! Calls echo-alpha and echo-beta through the i6 proxy with the clients that
//! progenitor generated from their OpenAPI documents, and checks the answers.
//!
//! Usage: idiomatic [--proxy URL]  (default: $I6_PROXY_URL, then http://127.0.0.1:8080)
//! Exit status: 0 when everything matched; 1 when a call fails (including an
//! unreachable proxy); 2 for bad arguments; a failed check panics (101).

use std::error::Error;
use std::num::NonZeroU32;
use std::time::Duration;

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), Box<dyn Error>> {
    let proxy = proxy_url();
    println!("i6 proxy: {proxy}");

    // The proxy speaks HTTP/2 over cleartext only (HTTP/1.1 gets 505), so the
    // reqwest client must use HTTP/2 prior knowledge (reqwest `http2` feature).
    let http = reqwest::Client::builder()
        .http2_prior_knowledge()
        .timeout(Duration::from_secs(10))
        .build()?;
    // Always set the base URL: the documents' `servers` entry names the proxy
    // they were fetched from, not this one.
    let alpha = echo_alpha::Client::new_with_client(&format!("{proxy}/echo-alpha"), http.clone());
    let beta = echo_beta::Client::new_with_client(&format!("{proxy}/echo-beta"), http);

    let info = alpha.info().await?.into_inner();
    println!("\n== echo-alpha info\n{info:#?}");
    assert_eq!(info.name, "echo-alpha");

    let request = echo_alpha::types::EchoRequest {
        message: "hello i6 ".parse()?,
        repeat: NonZeroU32::new(3).unwrap(),
    };
    let echoed = alpha.echo(&request).await?.into_inner();
    println!("\n== echo-alpha echo\n{echoed:#?}");
    assert_eq!(echoed.message, "hello i6 hello i6 hello i6 ");
    assert_eq!(echoed.repeated, 3);

    let info = beta.info().await?.into_inner();
    println!("\n== echo-beta info\n{info:#?}");
    assert_eq!(info.name, "echo-beta");

    let request = echo_beta::types::ReverseRequest {
        text: "hello from i6".parse()?,
        tags: vec!["example".parse()?, "http2".parse()?],
        uppercase: true,
    };
    let reversed = beta.reverse(&request).await?.into_inner();
    println!("\n== echo-beta reverse\n{reversed:#?}");
    assert_eq!(reversed.reversed, "6I MORF OLLEH");
    assert_eq!(reversed.tags, ["example", "http2"]);

    // Typed error demo. `repeat` is a `NonZeroU32`, so `repeat: 0` is
    // rejected by the type system before anything is sent ...
    let zero = NonZeroU32::try_from(0).unwrap_err();
    println!("\n== error demo: repeat: 0\nrejected client-side: repeat: {zero}");

    // ... but `maximum: 100` is not checked client-side, so `repeat: 101`
    // reaches the server, which answers 400 with the generated `ApiError`.
    let request = echo_alpha::types::EchoRequest {
        message: "hello i6 ".parse()?,
        repeat: NonZeroU32::new(101).unwrap(),
    };
    match alpha.echo(&request).await {
        Err(echo_alpha::Error::ErrorResponse(response)) => {
            let status = response.status();
            let error = response.into_inner();
            println!("\n== error demo: repeat: 101\nHTTP {status}\n{error:#?}");
            assert_eq!(status, 400);
            assert_eq!(error.code, "bad_request");
        }
        other => panic!("error demo: expected HTTP 400, got {other:?}"),
    }

    println!("\nall checks passed against {proxy}");
    Ok(())
}

/// The proxy URL: `--proxy`, else `I6_PROXY_URL`, else the default.
fn proxy_url() -> String {
    let mut proxy = std::env::var("I6_PROXY_URL")
        .ok()
        .filter(|value| !value.is_empty())
        .unwrap_or_else(|| "http://127.0.0.1:8080".to_string());
    let mut args = std::env::args().skip(1);
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "-h" | "--help" => {
                println!("usage: idiomatic [-h] [--proxy URL]");
                std::process::exit(0);
            }
            "--proxy" => match args.next() {
                Some(value) => proxy = value,
                None => usage_error("--proxy: expected one argument"),
            },
            other => match other.strip_prefix("--proxy=") {
                Some(value) => proxy = value.to_string(),
                None => usage_error(&format!("unrecognized argument: {other}")),
            },
        }
    }
    proxy.trim_end_matches('/').to_string()
}

fn usage_error(message: &str) -> ! {
    eprintln!("usage: idiomatic [-h] [--proxy URL]\nerror: {message}");
    std::process::exit(2);
}
