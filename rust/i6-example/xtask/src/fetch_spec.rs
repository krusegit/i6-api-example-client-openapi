//! `fetch-spec`: download `<proxy>/openapi.json` and store a snapshot.
//!
//! The proxy serves compact JSON. The committed snapshot is the same document
//! pretty-printed in a fixed, reproducible form so that diffs stay readable:
//! keys in the order served, two-space indent, `"key": value`, non-ASCII kept
//! as UTF-8, LF line endings, one trailing newline. That is byte-for-byte what
//! Python's `json.dumps(doc, indent=2, ensure_ascii=False) + "\n"` produces, so
//! every language in this repository writes the identical file.

use std::path::PathBuf;
use std::time::Duration;

/// Route of the unified OpenAPI document on the proxy.
const SPEC_ROUTE: &str = "/openapi.json";

/// What `fetch-spec` downloads and where it writes it.
pub struct Options {
    /// Base URL of the i6 proxy.
    pub proxy: String,
    /// File to write.
    pub output: PathBuf,
}

/// Return the OpenAPI document URL for a proxy base URL.
fn spec_url(proxy: &str) -> String {
    format!("{}{SPEC_ROUTE}", proxy.trim_end_matches('/'))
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

/// GET the document over h2c and return the raw body bytes.
async fn download(url: &str) -> Result<Vec<u8>, reqwest::Error> {
    // The proxy answers HTTP/1.1 with 505; it only speaks HTTP/2 with prior
    // knowledge, so the client must skip the HTTP/1.1 upgrade dance.
    let client = reqwest::Client::builder()
        .http2_prior_knowledge()
        .timeout(Duration::from_secs(10))
        .build()?;
    let response = client.get(url).send().await?.error_for_status()?;
    Ok(response.bytes().await?.to_vec())
}

/// Run the task; the error is a one-line message for the terminal.
pub fn run(options: &Options) -> Result<(), String> {
    let url = spec_url(&options.proxy);
    let runtime = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .map_err(|error| format!("cannot start the async runtime: {error}"))?;
    let body = runtime
        .block_on(download(&url))
        .map_err(|error| format!("cannot fetch {url}: {}", error_chain(&error)))?;
    let snapshot =
        format_snapshot(&body).map_err(|error| format!("{url} did not return JSON: {error}"))?;
    if let Some(parent) = options.output.parent() {
        std::fs::create_dir_all(parent)
            .map_err(|error| format!("cannot create {}: {error}", parent.display()))?;
    }
    // Raw bytes: no newline translation on any OS.
    std::fs::write(&options.output, &snapshot)
        .map_err(|error| format!("cannot write {}: {error}", options.output.display()))?;
    println!(
        "fetch-spec: wrote {} bytes from {url} to {}",
        snapshot.len(),
        options.output.display()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{format_snapshot, spec_url};

    #[test]
    fn spec_url_ignores_trailing_slash() {
        assert_eq!(spec_url("http://h:1/"), "http://h:1/openapi.json");
        assert_eq!(spec_url("http://h:1"), "http://h:1/openapi.json");
    }

    #[test]
    fn snapshot_matches_python_json_dumps_indent_2() {
        let body = r#"{"z":1,"a":{"é":"👋","list":[1,"x"],"empty":[],"obj":{}}}"#;
        let expected = "{\n  \"z\": 1,\n  \"a\": {\n    \"é\": \"👋\",\n    \"list\": [\n      \
                        1,\n      \"x\"\n    ],\n    \"empty\": [],\n    \"obj\": {}\n  }\n}\n";
        let snapshot = format_snapshot(body.as_bytes()).expect("valid JSON");
        assert_eq!(String::from_utf8(snapshot).expect("UTF-8"), expected);
    }

    #[test]
    fn snapshot_rejects_non_json() {
        assert!(format_snapshot(b"<html>").is_err());
    }
}
