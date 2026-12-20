//! `i6-example`: call both echo APIs through the generated client and verify.
//!
//! Exit status: 0 when every check passed, 1 when any check failed or the proxy
//! could not be reached, 2 for command-line usage errors.

#![forbid(unsafe_code)]

mod error_body;
mod proxy;
mod report;
mod scenario;
mod verify;

use std::process::ExitCode;

use report::{Report, Unreachable, error_chain};

const USAGE: &str = "\
usage: i6-example [-h] [--proxy URL]

Call echo-alpha and echo-beta through the i6 proxy and verify the results.

options:
  -h, --help   show this help message and exit
  --proxy URL  i6 proxy base URL (default: $I6_PROXY_URL or http://127.0.0.1:8080)";

/// What the command line asks for.
#[derive(Debug, PartialEq)]
enum Command {
    /// Run the checks, with the `--proxy` value if one was given.
    Run(Option<String>),
    /// Print the usage text.
    Help,
}

/// Parse the command line (without the program name).
fn parse_args(args: &[String]) -> Result<Command, String> {
    let mut proxy = None;
    let mut rest = args.iter();
    while let Some(arg) = rest.next() {
        match arg.as_str() {
            "-h" | "--help" => return Ok(Command::Help),
            "--proxy" => {
                let value = rest
                    .next()
                    .ok_or("argument --proxy: expected one argument")?;
                proxy = Some(value.clone());
            }
            other => match other.strip_prefix("--proxy=") {
                Some(value) => proxy = Some(value.to_owned()),
                None => return Err(format!("unrecognized arguments: {other}")),
            },
        }
    }
    Ok(Command::Run(proxy))
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let cli_proxy = match parse_args(&args) {
        Ok(Command::Run(proxy)) => proxy,
        Ok(Command::Help) => {
            println!("{USAGE}");
            return ExitCode::SUCCESS;
        }
        Err(message) => {
            eprintln!("{USAGE}\ni6-example: error: {message}");
            return ExitCode::from(2);
        }
    };
    let proxy = proxy::resolve_proxy_url(cli_proxy, std::env::var(proxy::PROXY_ENV_VAR).ok());
    println!("i6-example: proxy {proxy} (HTTP/2 cleartext, prior knowledge)");
    let client = match proxy::h2c_client() {
        Ok(client) => client,
        Err(error) => {
            eprintln!(
                "i6-example: cannot build the HTTP client: {}",
                error_chain(&error)
            );
            return ExitCode::FAILURE;
        }
    };
    let config = proxy::configuration(&proxy, client);
    let mut report = Report::default();
    if let Err(Unreachable(reason)) = scenario::run(&mut report, &config).await {
        eprintln!(
            "i6-example: cannot reach the i6 proxy at {proxy}: {reason}\n\
             Is the platform running? Set --proxy or {} to its address.",
            proxy::PROXY_ENV_VAR
        );
        return ExitCode::FAILURE;
    }
    let (failed, total) = (report.failed(), report.total());
    if failed > 0 {
        println!("{failed} of {total} checks FAILED");
        return ExitCode::FAILURE;
    }
    println!("All {total} checks passed.");
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::{Command, parse_args};

    fn args(list: &[&str]) -> Vec<String> {
        list.iter().map(|&arg| arg.to_owned()).collect()
    }

    #[test]
    fn parses_proxy_forms() {
        assert_eq!(parse_args(&args(&[])), Ok(Command::Run(None)));
        let expected = Ok(Command::Run(Some("http://h:1".to_owned())));
        assert_eq!(parse_args(&args(&["--proxy", "http://h:1"])), expected);
        assert_eq!(parse_args(&args(&["--proxy=http://h:1"])), expected);
        assert_eq!(parse_args(&args(&["-h"])), Ok(Command::Help));
    }

    #[test]
    fn rejects_bad_arguments() {
        assert!(parse_args(&args(&["--proxy"])).is_err());
        assert!(parse_args(&args(&["--bogus"])).is_err());
    }
}
