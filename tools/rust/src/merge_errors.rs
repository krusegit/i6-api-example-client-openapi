//! Input workaround for progenitor 0.17.1: one error schema per operation.
//!
//! progenitor supports a single success type and a single error type per
//! operation. `Generator::build` asserts it (`progenitor-impl` 0.17.1,
//! `src/method.rs:1202`, `assert!(response_types.len() <= 1)`, still on its
//! main branch with the TODO "to deal with multiple response types, we'll need
//! to create an enum type with variants for each of the response types").
//! The i6 documents give every error status its own schema (`400`
//! `ValidationError`, `422` `ForbiddenWord`, `429` `QuotaExceeded`, ...,
//! `4XX`/`5XX` `UnknownError`), so progenitor panics on every operation.
//!
//! This step does what that TODO describes, on the document instead of in the
//! generator: for each operation with more than one error schema it adds
//! `components.schemas.<OperationId>Error` = `oneOf` of all of them and points
//! every error response at it. The schemas of single status codes come first,
//! in document order; those of `4XX`/`5XX`/`default` (the open `UnknownError`
//! fallback) come last; duplicates are dropped. typify makes the `oneOf` an
//! untagged enum, which serde decodes by trying the variants in order. Every
//! typed error has a one-value `code` enum and `deny_unknown_fields`, so only
//! its own body matches; `UnknownError` (`additionalProperties: true`) matches
//! any error body and must stay last, or it would swallow the typed ones.
//!
//! Then, where `4XX`/`5XX` now has the same schema as the single codes of its
//! class, those codes are dropped: progenitor sorts `4XX` as if it were `400`
//! and emits `400u16..=499u16` before `404u16`, `422u16`, ..., which rustc
//! reports as `unreachable pattern` warnings in the generated crate. With
//! one error type the codes add nothing (same type, same `ErrorResponse`).
//! Nothing else changes; the committed snapshots stay as served.

use serde_json::{Map, Value, json};

/// HTTP methods an OpenAPI path item can hold.
const METHODS: [&str; 8] = [
    "get", "put", "post", "delete", "options", "head", "patch", "trace",
];

/// Merge the error responses of every operation; returns the added schema names.
pub fn merge_error_responses(document: &mut Value) -> Result<Vec<String>, String> {
    let mut added = Vec::new();
    let mut merged = Vec::new();
    let paths = document.get_mut("paths").and_then(Value::as_object_mut);
    for (path, item) in paths.into_iter().flatten() {
        for method in METHODS {
            let Some(operation) = item.get_mut(method) else {
                continue;
            };
            let id = operation
                .get("operationId")
                .and_then(Value::as_str)
                .map(str::to_owned)
                .ok_or_else(|| format!("{method} {path} has no operationId"))?;
            let name = format!("{}Error", pascal_case(&id));
            let Some(responses) = operation
                .get_mut("responses")
                .and_then(Value::as_object_mut)
            else {
                return Err(format!("{method} {path} has no responses"));
            };
            // Single codes first, then the ranges: `false` sorts before `true`
            // and the sort is stable, so document order holds within each.
            let mut errors: Vec<(bool, &mut Value)> = responses
                .iter_mut()
                .filter(|(status, _)| is_error_status(status))
                .filter_map(|(status, response)| Some((!is_code(status), json_schema(response)?)))
                .collect();
            errors.sort_by_key(|(range, _)| *range);
            let variants = distinct(errors.iter().map(|(_, schema)| &**schema));
            if variants.len() > 1 {
                let reference = json!({ "$ref": format!("#/components/schemas/{name}") });
                for (_, schema) in errors {
                    *schema = reference.clone();
                }
                merged.push((name.clone(), merged_schema(&id, variants)));
                added.push(name);
            }
            drop_codes_covered_by_ranges(responses);
        }
    }
    let schemas = document
        .pointer_mut("/components/schemas")
        .and_then(Value::as_object_mut)
        .ok_or("the document has no components.schemas")?;
    for (name, schema) in merged {
        if schemas.insert(name.clone(), schema).is_some() {
            return Err(format!("components.schemas.{name} already exists"));
        }
    }
    Ok(added)
}

/// `4xx`, `5xx`, `4XX`, `5XX` and `default` are error responses.
fn is_error_status(status: &str) -> bool {
    status == "default" || status.starts_with('4') || status.starts_with('5')
}

/// A single status code (`404`), not a range (`4XX`) or `default`.
fn is_code(status: &str) -> bool {
    status.len() == 3 && status.bytes().all(|byte| byte.is_ascii_digit())
}

/// Drop `4xx`/`5xx` codes whose schema equals that of their `4XX`/`5XX` range.
fn drop_codes_covered_by_ranges(responses: &mut Map<String, Value>) {
    for class in ['4', '5'] {
        let range = responses
            .get_mut(&format!("{class}XX"))
            .and_then(json_schema)
            .cloned();
        let Some(range) = range else { continue };
        responses.retain(|status, response| {
            let code = is_code(status) && status.starts_with(class);
            !(code && json_schema(response).is_some_and(|schema| *schema == range))
        });
    }
}

/// The `application/json` schema of an (inline) response, if it has one.
fn json_schema(response: &mut Value) -> Option<&mut Value> {
    response.pointer_mut("/content/application~1json/schema")
}

/// The schemas without duplicates, first occurrence kept.
fn distinct<'a>(schemas: impl Iterator<Item = &'a Value>) -> Vec<Value> {
    schemas.fold(Vec::new(), |mut distinct, schema| {
        if !distinct.contains(schema) {
            distinct.push(schema.clone());
        }
        distinct
    })
}

fn merged_schema(operation_id: &str, variants: Vec<Value>) -> Value {
    let mut schema = Map::new();
    let description = format!("Any error body of `{operation_id}`; see `ResponseValue::status`.");
    schema.insert("description".to_owned(), Value::String(description));
    schema.insert("oneOf".to_owned(), Value::Array(variants));
    Value::Object(schema)
}

/// `get_thing` / `get-thing` / `getThing` -> `GetThing`.
fn pascal_case(id: &str) -> String {
    id.split(|c: char| !c.is_ascii_alphanumeric())
        .flat_map(|word| {
            let mut chars = word.chars();
            chars
                .next()
                .map(|first| first.to_ascii_uppercase())
                .into_iter()
                .chain(chars)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::{merge_error_responses, pascal_case};
    use serde_json::json;

    fn reference(name: &str) -> serde_json::Value {
        json!({ "$ref": format!("#/components/schemas/{name}") })
    }

    fn response(schema: &serde_json::Value) -> serde_json::Value {
        json!({ "description": "x", "content": { "application/json": { "schema": schema } } })
    }

    #[test]
    fn merges_codes_first_ranges_last_without_duplicates() {
        let mut document = json!({
            "paths": { "/x": { "post": { "operationId": "do_it", "responses": {
                "200": response(&reference("Ok")),
                "4XX": response(&reference("Unknown")),
                "400": response(&reference("A")),
                "422": response(&reference("B")),
                "500": response(&reference("A")),
                "5XX": response(&reference("Unknown")),
            } } } },
            "components": { "schemas": {} }
        });
        let added = merge_error_responses(&mut document);
        assert_eq!(added, Ok(vec!["DoItError".to_owned()]));
        let merged = document.pointer("/components/schemas/DoItError/oneOf");
        let expected = json!([reference("A"), reference("B"), reference("Unknown")]);
        assert_eq!(merged, Some(&expected));
        let responses = document.pointer("/paths/~1x/post/responses");
        let schema = |status: &str| {
            responses
                .and_then(|r| r.pointer(&format!("/{status}/content/application~1json/schema")))
        };
        assert_eq!(schema("200"), Some(&reference("Ok")));
        assert_eq!(schema("4XX"), Some(&reference("DoItError")));
        assert_eq!(schema("5XX"), Some(&reference("DoItError")));
        // Covered by `4XX`/`5XX` with the same type now.
        for status in ["400", "422", "500"] {
            assert_eq!(schema(status), None);
        }
    }

    #[test]
    fn keeps_codes_without_a_matching_range() {
        let mut document = json!({
            "paths": { "/x": { "get": { "operationId": "x", "responses": {
                "404": response(&reference("E")), "5XX": response(&reference("E")),
            } } } },
            "components": { "schemas": {} }
        });
        let before = document.clone();
        assert_eq!(merge_error_responses(&mut document), Ok(Vec::new()));
        assert_eq!(document, before);
    }

    #[test]
    fn leaves_single_error_type_alone() {
        let mut document = json!({
            "paths": { "/x": { "get": { "operationId": "x", "responses": {
                "4XX": response(&reference("E")), "5XX": response(&reference("E")),
            } } } },
            "components": { "schemas": {} }
        });
        let before = document.clone();
        assert_eq!(merge_error_responses(&mut document), Ok(Vec::new()));
        assert_eq!(document, before);
    }

    #[test]
    fn pascal_case_handles_separators() {
        assert_eq!(pascal_case("echo"), "Echo");
        assert_eq!(pascal_case("get_thing-now"), "GetThingNow");
    }
}
