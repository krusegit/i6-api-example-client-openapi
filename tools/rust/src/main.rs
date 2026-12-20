//! Repository tooling for the Rust examples, run from the repository root with
//! `cargo run --manifest-path tools/rust/Cargo.toml -- <task>`.
//!
//! - `fetch-spec [--proxy URL]`: snapshot `<proxy>/<api>/openapi.json` for
//!   every API into `openapi/<api>.openapi.json`.
//! - `generate`: run the pinned progenitor on every snapshot and write one
//!   client crate per API to `rust/<api>-client/`.
//!
//! Both are plain Rust, so they behave the same on Windows, macOS and Linux.

#![forbid(unsafe_code)]

mod fetch_spec;
mod generate;
mod merge_errors;

use std::path::{Path, PathBuf};
use std::process::ExitCode;

/// The APIs behind the proxy; each serves its own OpenAPI document.
const APIS: [&str; 2] = ["echo-alpha", "echo-beta"];
/// Environment variable that overrides the default proxy URL.
const PROXY_ENV_VAR: &str = "I6_BASE_URL";
/// Proxy URL used when neither `--proxy` nor `I6_BASE_URL` is set.
const DEFAULT_PROXY_URL: &str = "https://localhost:8443";

const USAGE: &str = "\
usage: cargo run --manifest-path tools/rust/Cargo.toml -- <task> [options]

tasks:
  fetch-spec [--proxy URL]
      Download <proxy>/<api>/openapi.json for echo-alpha and echo-beta and
      write the pretty-printed snapshots openapi/<api>.openapi.json.
      The proxy defaults to $I6_BASE_URL, then https://localhost:8443; a
      private CA is trusted through SSL_CERT_FILE.
  generate
      Regenerate rust/echo-alpha-client/ and rust/echo-beta-client/ from the
      snapshots with the pinned progenitor.";

/// The repository root (two levels above `tools/rust/`).
fn repo_dir() -> PathBuf {
    let manifest_dir = Path::new(env!("CARGO_MANIFEST_DIR"));
    manifest_dir
        .ancestors()
        .nth(2)
        .unwrap_or(manifest_dir)
        .to_path_buf()
}

fn parse_fetch_spec(args: &[String]) -> Result<String, String> {
    let mut proxy = std::env::var(PROXY_ENV_VAR)
        .ok()
        .filter(|value| !value.is_empty())
        .unwrap_or_else(|| DEFAULT_PROXY_URL.to_owned());
    let mut rest = args.iter();
    while let Some(flag) = rest.next() {
        match flag.as_str() {
            "--proxy" => {
                proxy = rest
                    .next()
                    .cloned()
                    .ok_or_else(|| format!("{flag} needs a value"))?;
            }
            other => return Err(format!("unknown option {other:?}")),
        }
    }
    Ok(proxy)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let result = match args.split_first() {
        Some((task, rest)) if task == "fetch-spec" => parse_fetch_spec(rest)
            .map(|proxy| fetch_spec::run(&proxy, &repo_dir().join("openapi"), &APIS)),
        Some((task, [])) if task == "generate" => Ok(generate::run(&repo_dir(), &APIS)),
        Some((task, _)) if task == "-h" || task == "--help" || task == "help" => {
            println!("{USAGE}");
            return ExitCode::SUCCESS;
        }
        Some((task, _)) => Err(format!("unknown task or arguments: {task:?}")),
        None => Err("expected a task".to_owned()),
    };
    match result {
        Ok(Ok(())) => ExitCode::SUCCESS,
        Ok(Err(message)) => {
            eprintln!("i6-rust-codegen: {message}");
            ExitCode::FAILURE
        }
        Err(message) => {
            eprintln!("i6-rust-codegen: {message}\n\n{USAGE}");
            ExitCode::from(2)
        }
    }
}
