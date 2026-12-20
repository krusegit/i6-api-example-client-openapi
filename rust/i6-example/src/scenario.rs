//! The calls the example makes, using only the generated `i6_api_client`.
//!
//! Every request body, response type and HTTP path below comes from code that
//! openapi-generator (`rust`, reqwest library) generated from
//! `openapi/i6-api.openapi.json`.

use i6_api_client::apis::configuration::Configuration;
use i6_api_client::apis::echo_alpha_api;
use i6_api_client::apis::{Error, echo_beta_api};
use i6_api_client::models::{EchoAlphaEchoRequest, EchoBetaReverseRequest};

use crate::api_error::describe_echo_error;
use crate::report::{Report, Unreachable, describe_error, payload, unreachable};
use crate::verify::{ECHO_ALPHA, ECHO_BETA, check_echo, check_reverse, check_served_by};

const ECHO_MESSAGE: &str = "héllo 👋";
const ECHO_REPEAT: u64 = 3;
const REVERSE_TEXT: &str = "héllo 👋";
const REVERSE_TAGS: [&str; 2] = ["demo", "ünïcode"];
/// The spec says `minimum: 1, maximum: 100`, but the generated field is a
/// plain `Option<u64>` with no validation, so 0 can be built and sent; the
/// server rejects it.
const INVALID_REPEAT: u64 = 0;

/// Record an `<api>.info` result.
///
/// `EchoAlphaInfoResponse` and `EchoBetaInfoResponse` are identical but
/// generated as two unrelated structs, so the fields are passed one by one.
fn record_info(report: &mut Report, api: &str, fields: [&str; 3], uptime_ms: u64) {
    let [name, version, instance] = fields;
    let detail = format!("name={name} version={version} instance={instance} uptime_ms={uptime_ms}");
    report.record(&format!("{api} info"), &detail, &check_served_by(api, name));
}

async fn check_alpha_info(report: &mut Report, config: &Configuration) -> Result<(), Unreachable> {
    match payload(echo_alpha_api::echo_alpha_info(config).await)? {
        Ok(info) => {
            let fields = [info.name.as_str(), &info.version, &info.instance];
            record_info(report, ECHO_ALPHA, fields, info.uptime_ms);
        }
        Err(problems) => report.record("echo-alpha info", "no payload", &problems),
    }
    Ok(())
}

async fn check_beta_info(report: &mut Report, config: &Configuration) -> Result<(), Unreachable> {
    match payload(echo_beta_api::echo_beta_info(config).await)? {
        Ok(info) => {
            let fields = [info.name.as_str(), &info.version, &info.instance];
            record_info(report, ECHO_BETA, fields, info.uptime_ms);
        }
        Err(problems) => report.record("echo-beta info", "no payload", &problems),
    }
    Ok(())
}

/// Call `echoAlphaEcho` with `repeat: 3` and verify the result.
async fn check_echo_call(report: &mut Report, config: &Configuration) -> Result<(), Unreachable> {
    let mut body = EchoAlphaEchoRequest::new(ECHO_MESSAGE.to_owned());
    body.repeat = Some(ECHO_REPEAT);
    match payload(echo_alpha_api::echo_alpha_echo(config, body).await)? {
        Ok(echoed) => {
            let detail = format!(
                "{ECHO_MESSAGE:?} x{ECHO_REPEAT} -> {:?} (repeated={}, served_by={})",
                echoed.message, echoed.repeated, echoed.served_by
            );
            let problems = check_echo(ECHO_MESSAGE, ECHO_REPEAT, &echoed);
            report.record("echo-alpha echo", &detail, &problems);
        }
        Err(problems) => report.record("echo-alpha echo", "no payload", &problems),
    }
    Ok(())
}

/// Call `echoBetaReverse` with tags and `uppercase: true`; verify it.
async fn check_reverse_call(
    report: &mut Report,
    config: &Configuration,
) -> Result<(), Unreachable> {
    let tags = REVERSE_TAGS.map(str::to_owned).to_vec();
    let mut body = EchoBetaReverseRequest::new(REVERSE_TEXT.to_owned(), tags);
    body.uppercase = Some(true);
    // The generated function takes the body by value; keep a copy to verify.
    let request = body.clone();
    match payload(echo_beta_api::echo_beta_reverse(config, body).await)? {
        Ok(result) => {
            let detail = format!(
                "{REVERSE_TEXT:?} -> {:?} (char_count={}, tags={:?}, served_by={})",
                result.reversed, result.char_count, result.tags, result.served_by
            );
            report.record(
                "echo-beta reverse",
                &detail,
                &check_reverse(&request, &result),
            );
        }
        Err(problems) => report.record("echo-beta reverse", "no payload", &problems),
    }
    Ok(())
}

/// Send `repeat: 0` and read the 400 through `Error::ResponseError`.
async fn check_error(report: &mut Report, config: &Configuration) -> Result<(), Unreachable> {
    let step = "error via Error::ResponseError";
    let mut body = EchoAlphaEchoRequest::new(ECHO_MESSAGE.to_owned());
    body.repeat = Some(INVALID_REPEAT);
    match echo_alpha_api::echo_alpha_echo(config, body).await {
        Err(Error::ResponseError(response)) => {
            let (detail, problems) = describe_echo_error(&response, 400);
            report.record(step, &format!("repeat=0 -> {detail}"), &problems);
        }
        Err(error) => {
            if let Some(fatal) = unreachable(&error) {
                return Err(fatal);
            }
            let problem = format!(
                "expected Error::ResponseError, got {}",
                describe_error(&error)
            );
            report.record(step, "repeat=0 -> other error", &[problem]);
        }
        Ok(echoed) => {
            let problem = format!("expected HTTP 400, got HTTP 200 with {echoed:?}");
            report.record(step, "repeat=0 -> accepted", &[problem]);
        }
    }
    Ok(())
}

/// Run every check in order.
///
/// # Errors
///
/// Returns [`Unreachable`] as soon as a request gets no response at all.
pub async fn run(report: &mut Report, config: &Configuration) -> Result<(), Unreachable> {
    check_alpha_info(report, config).await?;
    check_echo_call(report, config).await?;
    check_beta_info(report, config).await?;
    check_reverse_call(report, config).await?;
    check_error(report, config).await
}
