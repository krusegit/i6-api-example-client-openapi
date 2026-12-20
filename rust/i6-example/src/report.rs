//! One output line per check, and how a generated call's result is classified.

use std::error::Error as StdError;
use std::fmt::Debug;

use i6_api_client::apis::Error;

/// Collects one line per check and remembers whether any check failed.
#[derive(Debug, Default)]
pub struct Report {
    passed: usize,
    failed: usize,
}

impl Report {
    /// Print the outcome of one check.
    pub fn record(&mut self, step: &str, detail: &str, problems: &[String]) {
        if problems.is_empty() {
            self.passed += 1;
            println!("[ok]   {step}: {detail}");
        } else {
            self.failed += 1;
            println!("[FAIL] {step}: {detail}");
            for problem in problems {
                println!("         - {problem}");
            }
        }
    }

    /// Number of failed checks.
    #[must_use]
    pub fn failed(&self) -> usize {
        self.failed
    }

    /// Number of checks run.
    #[must_use]
    pub fn total(&self) -> usize {
        self.passed + self.failed
    }
}

/// The proxy could not be reached (connect, timeout or protocol failure).
/// This ends the run: no later call can succeed either.
#[derive(Debug)]
pub struct Unreachable(pub String);

/// Render an error with its whole `source()` chain on one line.
#[must_use]
pub fn error_chain(error: &dyn StdError) -> String {
    let mut text = error.to_string();
    let mut source = error.source();
    while let Some(cause) = source {
        text.push_str(": ");
        text.push_str(&cause.to_string());
        source = cause.source();
    }
    text
}

/// Describe a generated `Error` that is not a transport failure.
#[must_use]
pub fn describe_error<E: Debug>(error: &Error<E>) -> String {
    match error {
        Error::ResponseError(response) => {
            format!("HTTP {}: {}", response.status.as_u16(), response.content)
        }
        Error::Reqwest(error) => error_chain(error),
        Error::Serde(error) => format!("undecodable response body: {error}"),
        Error::Io(error) => format!("I/O error: {error}"),
    }
}

/// Return the transport failure inside a generated `Error`, if it is one.
#[must_use]
pub fn unreachable<E>(error: &Error<E>) -> Option<Unreachable> {
    match error {
        Error::Reqwest(error) if error.is_connect() || error.is_timeout() || error.is_request() => {
            Some(Unreachable(error_chain(error)))
        }
        _ => None,
    }
}

/// Split a generated call's result into the decoded 200 body or the problems
/// found. A transport failure aborts the run instead.
///
/// # Errors
///
/// Returns [`Unreachable`] when the request never got a response.
pub fn payload<T, E: Debug>(
    result: Result<T, Error<E>>,
) -> Result<Result<T, Vec<String>>, Unreachable> {
    match result {
        Ok(body) => Ok(Ok(body)),
        Err(error) => match unreachable(&error) {
            Some(fatal) => Err(fatal),
            None => Ok(Err(vec![format!(
                "expected HTTP 200 with a decoded body, got {}",
                describe_error(&error)
            )])),
        },
    }
}

#[cfg(test)]
mod tests {
    use super::{Report, describe_error, payload};
    use i6_api_client::apis::{Error, ResponseContent};

    #[test]
    fn report_counts_passes_and_failures() {
        let mut report = Report::default();
        report.record("a", "fine", &[]);
        report.record("b", "broken", &["x: expected 1, got 2".to_owned()]);
        assert_eq!((report.total(), report.failed()), (2, 1));
    }

    #[test]
    fn undeclared_status_becomes_a_problem_not_an_abort() {
        let error: Error<()> = Error::ResponseError(ResponseContent {
            status: reqwest::StatusCode::HTTP_VERSION_NOT_SUPPORTED,
            content: String::new(),
            entity: None,
        });
        assert_eq!(describe_error(&error), "HTTP 505: ");
        let problems = payload::<(), ()>(Err(error))
            .expect("not fatal")
            .unwrap_err();
        assert_eq!(
            problems,
            ["expected HTTP 200 with a decoded body, got HTTP 505: "]
        );
    }
}
