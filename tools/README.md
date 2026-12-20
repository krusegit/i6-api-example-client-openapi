# tools: spec snapshots and code generation

This directory holds the repository's own tooling. None of the examples depend on it.
Each subdirectory serves one language and does two steps:

1. **fetch-spec** downloads `<proxy>/echo-alpha/openapi.json` and
   `<proxy>/echo-beta/openapi.json` with the language's standard HTTP client and default
   settings (HTTPS via ALPN, or cleartext HTTP/1.1) into `../openapi/<api>.openapi.json`.
   It writes 2-space indent, key order as served, non-ASCII unescaped, LF and a trailing
   newline. All four implementations write byte-identical files. `--proxy` defaults to
   `$I6_BASE_URL`, then `https://localhost:8443`. The proxy's development CA is trusted
   only through the standard environment variables (`SSL_CERT_FILE`,
   `NODE_EXTRA_CA_CERTS`), never in code.
   - Each document's `servers` URL is built from the `Host` the document was requested
     with. The committed snapshots were fetched from `https://localhost:38444`, so
     fetching from another address shows up as a one-line diff per document. The examples
     never use `servers`; they always set the base URL.
2. **generate** runs that language's pinned generator against the snapshots, once per API,
   into the language directory. It cleans the output first and is deterministic: running it
   twice leaves no diff.

| Directory | Generator | Commands (run from that directory; same on Windows, macOS, Linux) |
|---|---|---|
| [`dotnet/`](dotnet/README.md) | Kiota 1.40.0 (local dotnet tool) | `dotnet tool restore`, `dotnet run --project FetchSpec -- --proxy URL`, `dotnet run --project Generate` |
| [`node/`](node/README.md) | openapi-typescript 7.13.0 | `npm ci`, `npm run fetch-spec -- --proxy URL`, `npm run generate`, `npm run generate:check` |
| `python/` | openapi-python-client 0.30.0 | `uv run fetch_spec.py --proxy URL`, `uv run generate.py` (configs: `echo-alpha.yaml`, `echo-beta.yaml`) |
| `rust/` | progenitor 0.17.1 (library) + prettyplease, after merging each operation's error schemas into one `oneOf` in memory (`src/merge_errors.rs`; progenitor panics otherwise, see the top-level README) | `cargo run -- fetch-spec --proxy URL`, `cargo run -- generate` |
