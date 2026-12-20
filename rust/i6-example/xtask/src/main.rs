//! Developer tasks for the Rust example, run with `cargo xtask <task>`.
//!
//! - `fetch-spec [--proxy URL] [--output PATH]`: snapshot `<proxy>/openapi.json`.
//! - `generate`: run the pinned openapi-generator on the snapshot.
//!
//! Both are plain Rust, so they behave the same on Windows, macOS and Linux.

#![forbid(unsafe_code)]

mod fetch_spec;
mod generate;

use std::path::{Path, PathBuf};
use std::process::ExitCode;

/// Environment variable that overrides the default proxy URL.
const PROXY_ENV_VAR: &str = "I6_PROXY_URL";
/// Proxy URL used when neither `--proxy` nor `I6_PROXY_URL` is set.
const DEFAULT_PROXY_URL: &str = "http://127.0.0.1:8080";

const USAGE: &str = "\
usage: cargo xtask <task> [options]

tasks:
  fetch-spec [--proxy URL] [--output PATH]
      Download <proxy>/openapi.json over h2c and write the pretty-printed
      snapshot (default output: ../openapi/i6-api.openapi.json).
      The proxy defaults to $I6_PROXY_URL, then http://127.0.0.1:8080.
  generate
      Regenerate generated/i6-api-client/ from the snapshot with the pinned
      openapi-generator (needs Java 11+ on PATH; the jar is downloaded once).";

/// The `rust/` directory of the repository (parent of this workspace).
fn rust_dir() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .nth(2)
        .expect("xtask lives two levels below rust/")
        .to_path_buf()
}

/// The committed OpenAPI snapshot, shared by every language in the repository.
fn spec_path() -> PathBuf {
    rust_dir()
        .parent()
        .expect("rust/ lives in the repository root")
        .join("openapi")
        .join("i6-api.openapi.json")
}

fn default_proxy_url() -> String {
    std::env::var(PROXY_ENV_VAR)
        .ok()
        .filter(|value| !value.is_empty())
        .unwrap_or_else(|| DEFAULT_PROXY_URL.to_owned())
}

fn parse_fetch_spec(args: &[String]) -> Result<fetch_spec::Options, String> {
    let mut options = fetch_spec::Options {
        proxy: default_proxy_url(),
        output: spec_path(),
    };
    let mut rest = args.iter();
    while let Some(flag) = rest.next() {
        let mut value = || {
            rest.next()
                .cloned()
                .ok_or_else(|| format!("{flag} needs a value"))
        };
        match flag.as_str() {
            "--proxy" => options.proxy = value()?,
            "--output" => options.output = PathBuf::from(value()?),
            other => return Err(format!("unknown option {other:?}")),
        }
    }
    Ok(options)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let result = match args.split_first() {
        Some((task, rest)) if task == "fetch-spec" => {
            parse_fetch_spec(rest).map(|options| fetch_spec::run(&options))
        }
        Some((task, [])) if task == "generate" => Ok(generate::run(&rust_dir(), &spec_path())),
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
            eprintln!("xtask: {message}");
            ExitCode::FAILURE
        }
        Err(message) => {
            eprintln!("xtask: {message}\n\n{USAGE}");
            ExitCode::from(2)
        }
    }
}
