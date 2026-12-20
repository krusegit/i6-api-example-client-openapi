//! Pure verification rules: what the echo APIs are expected to return.
//!
//! Nothing here touches the network, so every rule is unit tested offline.
//! Each `check_*` function returns a list of human-readable problems; an empty
//! list means the response matched expectations. The responses are the
//! generated model types; no DTO is written by hand.

use std::fmt::Debug;

use i6_api_client::models::{
    EchoAlphaEchoResponse, EchoBetaReverseRequest, EchoBetaReverseResponse,
};

/// Name of the first echo API (also its tag and path prefix).
pub const ECHO_ALPHA: &str = "echo-alpha";
/// Name of the second echo API.
pub const ECHO_BETA: &str = "echo-beta";

/// Return `message` concatenated `repeat` times with no separator.
///
/// In the spec, `EchoResponse.message` is "the message repeated `repeated`
/// times" and `repeated` is the integer count, not the repeated text.
#[must_use]
pub fn expected_echo_message(message: &str, repeat: u64) -> String {
    message.repeat(usize::try_from(repeat).unwrap_or(usize::MAX))
}

/// Reverse `text` by Unicode scalar values, then optionally uppercase it.
///
/// `chars()` yields scalar values (not bytes, not UTF-16 units, not grapheme
/// clusters). The order matters: uppercasing can change the length
/// (`"ß"` becomes `"SS"`, `"ﬁ"` becomes `"FI"`), so reverse-then-uppercase
/// differs from uppercase-then-reverse for such input.
#[must_use]
pub fn expected_reversed(text: &str, uppercase: bool) -> String {
    let reversed: String = text.chars().rev().collect();
    if uppercase {
        reversed.to_uppercase()
    } else {
        reversed
    }
}

/// Return the number of Unicode scalar values in `text`.
#[must_use]
pub fn expected_char_count(text: &str) -> u64 {
    u64::try_from(text.chars().count()).unwrap_or(u64::MAX)
}

fn mismatch<T: PartialEq + Debug + ?Sized>(field: &str, expected: &T, actual: &T) -> Vec<String> {
    if expected == actual {
        Vec::new()
    } else {
        vec![format!("{field}: expected {expected:?}, got {actual:?}")]
    }
}

/// Check that a response says it was served by the API it was sent to.
#[must_use]
pub fn check_served_by(api: &str, served_by: &str) -> Vec<String> {
    mismatch("served_by", api, served_by)
}

/// Check an `echo-alpha` echo response against its request.
#[must_use]
pub fn check_echo(message: &str, repeat: u64, response: &EchoAlphaEchoResponse) -> Vec<String> {
    let expected = expected_echo_message(message, repeat);
    let mut problems = mismatch("message", expected.as_str(), response.message.as_str());
    problems.extend(mismatch("repeated", &repeat, &response.repeated));
    problems.extend(check_served_by(ECHO_ALPHA, &response.served_by));
    problems
}

/// Check an `echo-beta` reverse response against its request.
///
/// The generated `uppercase` is an `Option<bool>`: the spec's `default: false`
/// is not carried into the generated code, so it is applied here.
#[must_use]
pub fn check_reverse(
    request: &EchoBetaReverseRequest,
    response: &EchoBetaReverseResponse,
) -> Vec<String> {
    let expected = expected_reversed(&request.text, request.uppercase.unwrap_or(false));
    let mut problems = mismatch("reversed", expected.as_str(), response.reversed.as_str());
    problems.extend(mismatch("tags", &request.tags, &response.tags));
    problems.extend(mismatch(
        "char_count",
        &expected_char_count(&request.text),
        &response.char_count,
    ));
    problems.extend(check_served_by(ECHO_BETA, &response.served_by));
    problems
}

#[cfg(test)]
mod tests {
    use super::*;

    const HELLO: &str = "héllo 👋";
    const NO_PROBLEMS: [String; 0] = [];

    fn echo_response(message: &str, repeated: u64, served_by: &str) -> EchoAlphaEchoResponse {
        EchoAlphaEchoResponse::new(message.into(), repeated, served_by.into(), "i1".into())
    }

    fn reverse_request(text: &str, uppercase: Option<bool>) -> EchoBetaReverseRequest {
        let mut request = EchoBetaReverseRequest::new(text.into(), vec!["demo".into()]);
        request.uppercase = uppercase;
        request
    }

    fn reverse_response(reversed: &str, char_count: u64) -> EchoBetaReverseResponse {
        EchoBetaReverseResponse::new(
            reversed.into(),
            vec!["demo".into()],
            char_count,
            ECHO_BETA.into(),
            "i2".into(),
        )
    }

    #[test]
    fn echo_message_is_concatenated_without_separator() {
        assert_eq!(expected_echo_message(HELLO, 3), "héllo 👋héllo 👋héllo 👋");
        assert_eq!(expected_echo_message(HELLO, 0), "");
    }

    #[test]
    fn reverse_is_by_scalar_value_then_uppercase() {
        assert_eq!(expected_reversed(HELLO, false), "👋 olléh");
        assert_eq!(expected_reversed(HELLO, true), "👋 OLLÉH");
        // "ﬁ" uppercases to two letters, so the order of the steps is visible.
        assert_eq!(expected_reversed("ﬁx", true), "XFI");
        // A combining accent is its own scalar value and moves in front.
        assert_eq!(expected_reversed("e\u{301}a", false), "a\u{301}e");
    }

    #[test]
    fn char_count_counts_scalar_values_not_bytes() {
        assert_eq!(expected_char_count(HELLO), 7);
        assert_eq!(HELLO.len(), 11);
        assert_eq!(expected_char_count(""), 0);
    }

    #[test]
    fn check_echo_accepts_a_correct_response() {
        let response = echo_response("héllo 👋héllo 👋héllo 👋", 3, ECHO_ALPHA);
        assert_eq!(check_echo(HELLO, 3, &response), NO_PROBLEMS);
    }

    #[test]
    fn check_echo_reports_every_mismatch() {
        let response = echo_response(HELLO, 1, ECHO_BETA);
        let problems = check_echo(HELLO, 3, &response);
        assert_eq!(problems.len(), 3, "{problems:?}");
        assert!(problems[0].starts_with("message: expected"));
        assert_eq!(problems[1], "repeated: expected 3, got 1");
        assert_eq!(
            problems[2],
            r#"served_by: expected "echo-alpha", got "echo-beta""#
        );
    }

    #[test]
    fn check_reverse_accepts_a_correct_response() {
        let request = reverse_request(HELLO, Some(true));
        assert_eq!(
            check_reverse(&request, &reverse_response("👋 OLLÉH", 7)),
            NO_PROBLEMS
        );
        let request = reverse_request(HELLO, None);
        assert_eq!(
            check_reverse(&request, &reverse_response("👋 olléh", 7)),
            NO_PROBLEMS
        );
    }

    #[test]
    fn check_reverse_reports_byte_count_and_wrong_order() {
        let request = reverse_request(HELLO, Some(true));
        // Uppercased before reversing gives the same text here, but a byte
        // count (11) instead of a scalar-value count (7) must be caught.
        let problems = check_reverse(&request, &reverse_response("👋 OLLÉH", 11));
        assert_eq!(problems, ["char_count: expected 7, got 11"]);
        let problems = check_reverse(&request, &reverse_response("HÉLLO 👋", 7));
        assert_eq!(problems.len(), 1, "{problems:?}");
        assert!(problems[0].starts_with("reversed: expected"));
    }

    #[test]
    fn check_reverse_reports_changed_tags() {
        let request = reverse_request("ab", None);
        let mut response = reverse_response("ba", 2);
        response.tags = vec!["other".into()];
        assert_eq!(
            check_reverse(&request, &response),
            [r#"tags: expected ["demo"], got ["other"]"#]
        );
    }
}
