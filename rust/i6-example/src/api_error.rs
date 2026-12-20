//! Read the platform's error envelope through the generated `ApiError` type.
//!
//! Every operation in the OpenAPI document declares a `default` response with
//! the shared `ApiError` schema (`{"error": {"code", "message"}}`). For a
//! non-2xx status the generated client returns
//! `Error::ResponseError(ResponseContent { status, content, entity })`, where
//! `entity` is the generated per-operation enum (for example
//! `EchoAlphaEchoError`) with a typed `DefaultResponse(models::ApiError)`
//! variant and an `UnknownValue(serde_json::Value)` fallback for bodies that do
//! not match the schema.

use i6_api_client::apis::ResponseContent;
use i6_api_client::apis::echo_alpha_api::EchoAlphaEchoError;

/// Describe an `echoAlphaEcho` error response and list what is unexpected
/// about it, given the HTTP status the caller expects.
#[must_use]
pub fn describe_echo_error(
    response: &ResponseContent<EchoAlphaEchoError>,
    expected_status: u16,
) -> (String, Vec<String>) {
    let status = response.status.as_u16();
    let mut problems = Vec::new();
    if status != expected_status {
        problems.push(format!("expected HTTP {expected_status}, got {status}"));
    }
    match &response.entity {
        Some(EchoAlphaEchoError::DefaultResponse(api_error)) => {
            let body = &api_error.error;
            let detail = format!(
                "HTTP {status}, error.code={:?}, error.message={:?}, entity=DefaultResponse(ApiError)",
                body.code, body.message
            );
            (detail, problems)
        }
        Some(EchoAlphaEchoError::UnknownValue(value)) => {
            problems.push(format!("body does not match the ApiError schema: {value}"));
            (format!("HTTP {status}, entity=UnknownValue"), problems)
        }
        None => {
            problems.push(format!("body is not JSON: {:?}", response.content));
            (format!("HTTP {status}, entity=None"), problems)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::describe_echo_error;
    use i6_api_client::apis::ResponseContent;
    use i6_api_client::apis::echo_alpha_api::EchoAlphaEchoError;
    use i6_api_client::models::{ApiError, ApiErrorBody};
    use reqwest::StatusCode;

    const BODY: &str = r#"{"error":{"code":"bad_request","message":"invalid request body at `repeat`: must be at least 1, got 0"}}"#;

    fn response(
        status: StatusCode,
        entity: Option<EchoAlphaEchoError>,
    ) -> ResponseContent<EchoAlphaEchoError> {
        ResponseContent {
            status,
            content: BODY.to_owned(),
            entity,
        }
    }

    fn typed() -> EchoAlphaEchoError {
        let body = ApiErrorBody::new(
            "bad_request".to_owned(),
            "invalid request body at `repeat`: must be at least 1, got 0".to_owned(),
        );
        EchoAlphaEchoError::DefaultResponse(ApiError::new(body))
    }

    #[test]
    fn the_wire_body_decodes_into_the_typed_variant() {
        // The generated client decodes `entity` with serde_json into the
        // untagged enum; the platform's body must land in `DefaultResponse`.
        let entity: EchoAlphaEchoError = serde_json::from_str(BODY).expect("JSON");
        assert!(
            matches!(entity, EchoAlphaEchoError::DefaultResponse(_)),
            "{entity:?}"
        );
    }

    #[test]
    fn typed_400_is_described_without_problems() {
        let (detail, problems) =
            describe_echo_error(&response(StatusCode::BAD_REQUEST, Some(typed())), 400);
        assert_eq!(
            detail,
            "HTTP 400, error.code=\"bad_request\", error.message=\"invalid request body at \
             `repeat`: must be at least 1, got 0\", entity=DefaultResponse(ApiError)"
        );
        assert!(problems.is_empty(), "{problems:?}");
    }

    #[test]
    fn wrong_status_and_untyped_bodies_are_problems() {
        let (_, problems) =
            describe_echo_error(&response(StatusCode::NOT_FOUND, Some(typed())), 400);
        assert_eq!(problems, ["expected HTTP 400, got 404"]);
        let untyped = Some(EchoAlphaEchoError::UnknownValue(
            serde_json::json!({"oops": 1}),
        ));
        let (detail, problems) =
            describe_echo_error(&response(StatusCode::BAD_REQUEST, untyped), 400);
        assert_eq!(detail, "HTTP 400, entity=UnknownValue");
        assert_eq!(problems.len(), 1, "{problems:?}");
        let (detail, _) = describe_echo_error(&response(StatusCode::BAD_REQUEST, None), 400);
        assert_eq!(detail, "HTTP 400, entity=None");
    }
}
