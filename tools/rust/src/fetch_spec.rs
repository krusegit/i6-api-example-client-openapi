//! `fetch-spec`: download `<proxy>/<api>/openapi.json` for every API and store
//! each as `openapi/<api>.openapi.json`.
//!
//! The proxy serves compact JSON. The committed snapshot is the same document
//! pretty-printed in a fixed, reproducible form so that diffs stay readable:
//! keys in the order served, two-space indent, `"key": value`, non-ASCII kept
//! as UTF-8, LF line endings, one trailing newline. That is byte-for-byte what
//! Python's `json.dumps(doc, indent=2, ensure_ascii=False) + "\n"` produces, so
//! every language in this repository writes the identical file.
//!
//! The request carries `Host: <authority>` (default `localhost:8443`, the
//! documented proxy address). The proxy builds each document's `servers` URL
//! from the request's authority, so the snapshots do not depend on the port
//! the proxy was actually reached at.

use std::path::Path;
use std::time::Duration;

/// Return the URL of one API's OpenAPI document behind the proxy.
fn spec_url(proxy: &str, api: &str) -> String {
    format!("{}/{api}/openapi.json", proxy.trim_end_matches('/'))
}

/// Return the canonical snapshot bytes for a served OpenAPI JSON body.
fn format_snapshot(body: &[u8]) -> Result<Vec<u8>, serde_json::Error> {
    // `preserve_order` (see Cargo.toml) keeps the served key order.
    let document: serde_json::Value = serde_json::from_slice(body)?;
    // The pretty formatter's default indent is two spaces.
    let mut snapshot = serde_json::to_vec_pretty(&document)?;
    snapshot.push(b'\n');
    Ok(snapshot)
}

/// Render an error with its whole `source()` chain on one line.
fn error_chain(error: &dyn std::error::Error) -> String {
    let mut text = error.to_string();
    let mut source = error.source();
    while let Some(cause) = source {
        text.push_str(": ");
        text.push_str(&cause.to_string());
        source = cause.source();
    }
    text
}

/// GET the document and return the raw body bytes.
async fn download(
    client: &reqwest::Client,
    url: &str,
    authority: &str,
) -> Result<Vec<u8>, reqwest::Error> {
    let response = client
        .get(url)
        .header(reqwest::header::HOST, authority)
        .send()
        .await?
        .error_for_status()?;
    Ok(response.bytes().await?.to_vec())
}

/// Run the task; the error is a one-line message for the terminal.
pub fn run(proxy: &str, authority: &str, openapi_dir: &Path, apis: &[&str]) -> Result<(), String> {
    let runtime = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|error| format!("cannot start the async runtime: {error}"))?;
    // reqwest's defaults (a private CA is trusted through `SSL_CERT_FILE`),
    // except HTTP/1.1 only: over HTTP/2 reqwest takes `:authority` from the
    // URL and sends `host` only as a secondary header, which the proxy ignores.
    let client = reqwest::Client::builder()
        .http1_only()
        .timeout(Duration::from_secs(10))
        .build()
        .map_err(|error| format!("cannot build the HTTP client: {}", error_chain(&error)))?;
    std::fs::create_dir_all(openapi_dir)
        .map_err(|error| format!("cannot create {}: {error}", openapi_dir.display()))?;
    for api in apis {
        let url = spec_url(proxy, api);
        let body = runtime
            .block_on(download(&client, &url, authority))
            .map_err(|error| format!("cannot fetch {url}: {}", error_chain(&error)))?;
        let snapshot = format_snapshot(&body)
            .map_err(|error| format!("{url} did not return JSON: {error}"))?;
        let output = openapi_dir.join(format!("{api}.openapi.json"));
        // Raw bytes: no newline translation on any OS.
        std::fs::write(&output, &snapshot)
            .map_err(|error| format!("cannot write {}: {error}", output.display()))?;
        println!(
            "fetch-spec: wrote {} bytes from {url} (Host: {authority}) to {}",
            snapshot.len(),
            output.display()
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{format_snapshot, spec_url};

    #[test]
    fn spec_url_ignores_trailing_slash() {
        let expected = "http://h:1/echo-alpha/openapi.json";
        assert_eq!(spec_url("http://h:1/", "echo-alpha"), expected);
        assert_eq!(spec_url("http://h:1", "echo-alpha"), expected);
    }

    #[test]
    fn snapshot_matches_python_json_dumps_indent_2() {
        let body = r#"{"z":1,"a":{"é":"👋","list":[1,"x"],"empty":[],"obj":{}}}"#;
        let expected = "{\n  \"z\": 1,\n  \"a\": {\n    \"é\": \"👋\",\n    \"list\": [\n      \
                        1,\n      \"x\"\n    ],\n    \"empty\": [],\n    \"obj\": {}\n  }\n}\n";
        let snapshot = format_snapshot(body.as_bytes()).map(String::from_utf8);
        assert_eq!(
            snapshot.ok().and_then(Result::ok).as_deref(),
            Some(expected)
        );
    }

    #[test]
    fn snapshot_rejects_non_json() {
        assert!(format_snapshot(b"<html>").is_err());
    }
}
