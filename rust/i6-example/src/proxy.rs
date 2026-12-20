//! Proxy URL resolution and the HTTP/2 cleartext (h2c) transport.
//!
//! The i6 proxy speaks HTTP/2 over cleartext with *prior knowledge* only: an
//! HTTP/1.1 request is answered with `505 HTTP Version Not Supported`. For an
//! `http://` URL reqwest always starts with HTTP/1.1 (there is no TLS ALPN to
//! negotiate HTTP/2), and the generated `Configuration::default()` uses
//! `reqwest::Client::new()`. So the example builds its own client with
//! `http2_prior_knowledge()` (needs reqwest's `http2` feature) and hands it to
//! the generated `Configuration`, which is the generator's supported hook.

use std::time::Duration;

use i6_api_client::apis::configuration::Configuration;

/// Environment variable that overrides the default proxy URL.
pub const PROXY_ENV_VAR: &str = "I6_PROXY_URL";
/// Proxy URL used when neither `--proxy` nor `I6_PROXY_URL` is set.
pub const DEFAULT_PROXY_URL: &str = "http://127.0.0.1:8080";
/// Per-request timeout.
const TIMEOUT: Duration = Duration::from_secs(10);

/// Pick the proxy URL: `--proxy`, then a non-empty `I6_PROXY_URL`, then the
/// default.
#[must_use]
pub fn resolve_proxy_url(cli: Option<String>, env: Option<String>) -> String {
    cli.or(env.filter(|value| !value.is_empty()))
        .unwrap_or_else(|| DEFAULT_PROXY_URL.to_owned())
}

/// Build a reqwest client that opens every connection with the HTTP/2 preface.
///
/// # Errors
///
/// Fails if reqwest cannot initialise the client.
pub fn h2c_client() -> reqwest::Result<reqwest::Client> {
    reqwest::Client::builder()
        .http2_prior_knowledge()
        .timeout(TIMEOUT)
        .build()
}

/// Build the generated client's `Configuration` for `proxy`.
///
/// The document's only server is the relative URL `/`, which the generator
/// cannot resolve, so the generated default base path is `http://localhost`;
/// it always has to be set. The generated functions append
/// paths with `format!("{}/echo-alpha/echo", base_path)`, so a trailing slash
/// is trimmed to avoid `//`.
#[must_use]
pub fn configuration(proxy: &str, client: reqwest::Client) -> Configuration {
    Configuration {
        base_path: proxy.trim_end_matches('/').to_owned(),
        client,
        ..Configuration::default()
    }
}

#[cfg(test)]
mod tests {
    use super::{DEFAULT_PROXY_URL, configuration, h2c_client, resolve_proxy_url};

    #[test]
    fn cli_wins_then_env_then_default() {
        let cli = Some("http://cli:1".to_owned());
        let env = Some("http://env:2".to_owned());
        assert_eq!(resolve_proxy_url(cli, env.clone()), "http://cli:1");
        assert_eq!(resolve_proxy_url(None, env), "http://env:2");
        assert_eq!(
            resolve_proxy_url(None, Some(String::new())),
            DEFAULT_PROXY_URL
        );
        assert_eq!(resolve_proxy_url(None, None), DEFAULT_PROXY_URL);
    }

    #[test]
    fn configuration_trims_trailing_slash() {
        let client = h2c_client().expect("client");
        assert_eq!(configuration("http://h:1/", client).base_path, "http://h:1");
    }
}
