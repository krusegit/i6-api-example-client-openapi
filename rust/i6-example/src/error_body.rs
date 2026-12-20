//! Read the platform's `{"error": {"code", "message"}}` envelope.
//!
//! The OpenAPI document declares only `200` responses, so the generator has no
//! schema for error bodies. For a 400, the generated client returns
//! `Error::ResponseError(ResponseContent { status, content, entity })`, where
//! `entity` is the generated per-operation enum (for example
//! `EchoAlphaEchoError`) whose only variant is `UnknownValue(serde_json::Value)`.
//! There is no generated type to decode into, and this example deliberately
//! does not hand-write one, so the envelope is looked up in that untyped JSON
//! value field by field at runtime.

/// Return `(error.code, error.message)` from an error body, or `None` if the
/// value does not have the expected shape.
#[must_use]
pub fn read_error_fields(body: &serde_json::Value) -> Option<(&str, &str)> {
    let code = body.pointer("/error/code")?.as_str()?;
    let message = body.pointer("/error/message")?.as_str()?;
    Some((code, message))
}

#[cfg(test)]
mod tests {
    use super::read_error_fields;
    use serde_json::json;

    #[test]
    fn reads_the_platform_envelope() {
        let body = json!({"error": {"code": "bad_request", "message": "repeat must be between 1 and 100, got 0"}});
        assert_eq!(
            read_error_fields(&body),
            Some(("bad_request", "repeat must be between 1 and 100, got 0"))
        );
    }

    #[test]
    fn rejects_other_shapes() {
        assert_eq!(read_error_fields(&json!({"error": "bad_request"})), None);
        assert_eq!(
            read_error_fields(&json!({"error": {"code": 400, "message": "x"}})),
            None
        );
        assert_eq!(read_error_fields(&json!({"message": "x"})), None);
        assert_eq!(read_error_fields(&json!([1, 2])), None);
    }
}
