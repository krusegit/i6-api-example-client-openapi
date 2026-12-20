//! `generate`: run the pinned openapi-generator on the OpenAPI snapshot.
//!
//! The generator is the official `openapi-generator-cli` jar from Maven
//! Central, pinned by version and SHA-256. It is downloaded once into
//! `rust/.tools/` (git-ignored) and run with `java -jar`. The output directory
//! is deleted first, so stale files never survive, and line endings are
//! normalised to LF afterwards, so the result is byte-identical on every OS.

use std::fmt::Write as _;
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::Command;

use sha2::{Digest, Sha256};

/// Pinned openapi-generator release.
const GENERATOR_VERSION: &str = "7.28.0";
/// SHA-256 of `openapi-generator-cli-7.28.0.jar` (Maven Central publishes only
/// SHA-1 for it, `a10cb96f3df8ce586151cb1dc8d6b00d566a0a8a`; both were checked).
const GENERATOR_JAR_SHA256: &str =
    "5790e99b92fb0d3c423aebe524222fbb7b835e7088bafcc4f241f93f73845b00";
/// Upper bound for the jar download (the 7.28.0 jar is about 32 MB).
const MAX_JAR_BYTES: u64 = 128 * 1024 * 1024;

fn jar_name() -> String {
    format!("openapi-generator-cli-{GENERATOR_VERSION}.jar")
}

fn jar_url() -> String {
    format!(
        "https://repo1.maven.org/maven2/org/openapitools/openapi-generator-cli/\
         {GENERATOR_VERSION}/{}",
        jar_name()
    )
}

fn sha256_hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .fold(String::with_capacity(64), |mut hex, byte| {
            let _ = write!(hex, "{byte:02x}");
            hex
        })
}

/// Return the path of the verified jar, downloading it if needed.
fn ensure_jar(tools_dir: &Path) -> Result<PathBuf, String> {
    let jar = tools_dir.join(jar_name());
    if let Ok(bytes) = fs::read(&jar)
        && sha256_hex(&bytes) == GENERATOR_JAR_SHA256
    {
        return Ok(jar);
    }
    let url = jar_url();
    println!("generate: downloading {url}");
    let mut bytes = Vec::new();
    ureq::get(&url)
        .call()
        .map_err(|error| format!("cannot download {url}: {error}"))?
        .body_mut()
        .with_config()
        .limit(MAX_JAR_BYTES)
        .reader()
        .read_to_end(&mut bytes)
        .map_err(|error| format!("cannot download {url}: {error}"))?;
    let actual = sha256_hex(&bytes);
    if actual != GENERATOR_JAR_SHA256 {
        return Err(format!(
            "checksum mismatch for {url}: expected SHA-256 {GENERATOR_JAR_SHA256}, got {actual}"
        ));
    }
    fs::create_dir_all(tools_dir)
        .map_err(|error| format!("cannot create {}: {error}", tools_dir.display()))?;
    fs::write(&jar, &bytes).map_err(|error| format!("cannot write {}: {error}", jar.display()))?;
    Ok(jar)
}

/// Rewrite every CRLF in the files below `dir` as LF.
fn normalise_line_endings(dir: &Path) -> Result<(), String> {
    let entries =
        fs::read_dir(dir).map_err(|error| format!("cannot read {}: {error}", dir.display()))?;
    for entry in entries {
        let path = entry
            .map_err(|error| format!("cannot read {}: {error}", dir.display()))?
            .path();
        if path.is_dir() {
            normalise_line_endings(&path)?;
            continue;
        }
        let bytes =
            fs::read(&path).map_err(|error| format!("cannot read {}: {error}", path.display()))?;
        if bytes.windows(2).any(|pair| pair == b"\r\n") {
            let text = String::from_utf8_lossy(&bytes).replace("\r\n", "\n");
            fs::write(&path, text)
                .map_err(|error| format!("cannot write {}: {error}", path.display()))?;
        }
    }
    Ok(())
}

/// Run the task; the error is a one-line message for the terminal.
pub fn run(rust_dir: &Path, spec: &Path) -> Result<(), String> {
    let jar = ensure_jar(&rust_dir.join(".tools"))?;
    let config = rust_dir.join("openapi-generator.yaml");
    let output = rust_dir.join("generated").join("i6-api-client");
    if output.exists() {
        fs::remove_dir_all(&output)
            .map_err(|error| format!("cannot delete {}: {error}", output.display()))?;
    }
    let status = Command::new("java")
        .arg("-jar")
        .arg(&jar)
        .args(["generate", "--generator-name", "rust", "--input-spec"])
        .arg(spec)
        .arg("--output")
        .arg(&output)
        .arg("--config")
        .arg(&config)
        .status()
        .map_err(|error| {
            format!("cannot run `java` ({error}); install a Java 11+ runtime and put it on PATH")
        })?;
    if !status.success() {
        return Err(format!("openapi-generator failed ({status})"));
    }
    normalise_line_endings(&output)?;
    println!(
        "generate: openapi-generator {GENERATOR_VERSION} wrote {}",
        output.display()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{jar_url, sha256_hex};

    #[test]
    fn jar_url_points_at_maven_central() {
        assert_eq!(
            jar_url(),
            "https://repo1.maven.org/maven2/org/openapitools/openapi-generator-cli/7.28.0/\
             openapi-generator-cli-7.28.0.jar"
        );
    }

    #[test]
    fn sha256_hex_is_lowercase_hex() {
        assert_eq!(
            sha256_hex(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }
}
