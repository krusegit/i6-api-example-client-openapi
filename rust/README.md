# i6 API example client (Rust)

[`src/main.rs`](src/main.rs) calls the i6 platform with clients that
[progenitor](https://github.com/oxidecomputer/progenitor) generates from the
per-API OpenAPI documents, one crate per API. It does not use the platform's
Rust SDK.

```rust
let base = std::env::var("I6_BASE_URL").unwrap_or_else(|_| "https://localhost:8443".into());
let alpha = echo_alpha::Client::new(&format!("{base}/echo-alpha"))?;
let beta = echo_beta::Client::new(&format!("{base}/echo-beta"))?;

// Repeat a message three times.
let request = EchoRequest::builder().message("hello ").repeat(3);
let reply = alpha.echo().body(request).send().await?;
println!("{}", reply.message);
```

All declared errors of an operation are one enum:

```rust
match alpha.echo().body(request).send().await {
    Ok(reply) => println!("{}", reply.message),
    Err(Error::ErrorResponse(response)) => match response.into_inner() {
        EchoError::ForbiddenWord(e) => println!("{:?} is not allowed", e.word),
        EchoError::ValidationError(e) => println!("{}: {}", e.field, e.reason),
        other => return Err(format!("{other:?}").into()),
    },
    Err(other) => return Err(other.into()),
}
```

## Run it

From `rust/`, with Rust 1.88 or newer:

```sh
cargo run                                   # $I6_BASE_URL, else https://localhost:8443
cargo fmt --check
cargo clippy --all-targets -- -D warnings   # the generated crates are excluded
```

An unexpected error or an unreachable platform is returned from `main`, exit
code 1. TLS is reqwest's default, rustls with the platform verifier. On Linux a
private CA is trusted with `SSL_CERT_FILE=/path/ca.pem`, which replaces the
system store. On macOS and Windows the verifier asks the OS and ignores that
variable, so add the CA to the OS trust store.

## Use it in your own project

1. Generate a client crate per API (see [Regenerating](#regenerating)), or copy
   `echo-alpha-client/` and `echo-beta-client/`.
2. Copy `src/main.rs` and the dependencies from [`Cargo.toml`](Cargo.toml).
   **Keep the `reqwest` line:** the generated crates use reqwest without its
   default features, so without TLS. This line turns them on for that same
   reqwest. Without it every `https://` call fails with
   `client error (Connect): invalid URL, scheme is not http`.

## Layout

```text
rust/
  Cargo.toml, Cargo.lock  the example; excludes the generated crates from its workspace
  src/main.rs             the example
  echo-alpha-client/      generated from ../openapi/echo-alpha.openapi.json (never edited)
  echo-beta-client/       generated from ../openapi/echo-beta.openapi.json (never edited)
```

## Regenerating

From the repository root:

```sh
cargo run --manifest-path tools/rust/Cargo.toml -- fetch-spec --proxy https://localhost:8443
cargo run --manifest-path tools/rust/Cargo.toml -- generate
```

`fetch-spec` GETs `<base>/<api>/openapi.json` with reqwest's defaults (base:
`--proxy`, then `I6_BASE_URL`, then `https://localhost:8443`) and writes it
pretty-printed, byte-identical to Python's
`json.dumps(doc, indent=2, ensure_ascii=False) + "\n"`. The proxy derives
`servers` from the request's authority, so `fetch-spec` sends
`Host: localhost:8443` (`--authority` to change it) over HTTP/1.1
(`http1_only()`: over HTTP/2 reqwest takes `:authority` from the URL and the
proxy ignores the extra `host` header). The snapshots thus say
`https://localhost:8443/<api>` from any port; fetching over `http://` still
changes the scheme.

`generate` is progenitor's documented `build.rs` recipe
(`Generator::build`, `generate_sdk()`, `syn::parse2`, `prettyplease::unparse`),
run as a tool so the output is committed. Its one non-default setting is
`InterfaceStyle::Builder`, which gives requests and calls builders. It
writes `Cargo.toml` (from `to_toml_dependencies()`) and `src/lib.rs` per API,
replacing the directories. Running it twice gives no diff. progenitor is pinned at `=0.17.1`, still the latest release.

Before progenitor sees a document, `generate` applies **one documented
input workaround** (`tools/rust/src/merge_errors.rs`), because progenitor
can't take the documents as served (see the first finding). The snapshots in
`openapi/` are not changed; the generated files' header names the merged
types.

## Findings: progenitor 0.17.1 and the per-API documents

The example shows only a small part of this.

- **Per-status error schemas make progenitor panic.** Every operation has
  one error schema per status (`400` `ValidationError`, `404` `NotFound`,
  `422` `ForbiddenWord`/`ResultTooLarge`, `429` `QuotaExceeded`, …,
  `4XX`/`5XX` `UnknownError`). progenitor allows one error type per
  operation and panics in `Generator::build`. Running `generate`
  without the merge step:
  ```text
  thread 'main' panicked at …/progenitor-impl-0.17.1/src/method.rs:1202:9:
  assertion failed: response_types.len() <= 1
  ```
  progenitor's `main` branch has the same `assert!` with the TODO "to deal
  with multiple response types, we'll need to create an enum type with
  variants for each of the response types". **Workaround:**
  `generate` does exactly that on the document. Per operation it adds
  `components.schemas.<OperationId>Error = oneOf[...]` (the schemas of the
  single status codes in document order, then those of `4XX`/`5XX`, i.e.
  `UnknownError` last; duplicates dropped) and points every error response
  at it. typify turns that into an untagged enum, so each method returns
  `Result<ResponseValue<types::EchoResponse>, Error<types::EchoError>>` with
  `pub enum EchoError { ValidationError(ValidationError), NotFound(NotFound), …, ForbiddenWord(ForbiddenWord), QuotaExceeded(QuotaExceeded), …, UnknownError(UnknownError) }`
  (`TransformError` and `InfoError` likewise). You lose the
  status-to-type mapping in the types (`EchoError` doesn't say that
  `ForbiddenWord` is a 422); `response.status()` still has it.
- **The open `UnknownError` must stay last.** serde tries the variants of an
  untagged enum in order and takes the first that decodes. Each typed error
  struct has a one-value `code` enum (`ForbiddenWordCode::ForbiddenWord`)
  and `deny_unknown_fields`, so only its own body matches. `UnknownError`
  (`additionalProperties: true`) is `pub struct UnknownError { code: String, message: String }`
  **without** `deny_unknown_fields`: it accepts every error body, so
  anywhere but last it would swallow `ForbiddenWord` & co. The merge step
  orders ranges after single codes on purpose (not by relying on the
  document's key order).
- **`UnknownError` keeps only `code` and `message`.** typify maps
  `additionalProperties: true` to "ignore unknown fields", not to a
  `#[serde(flatten)]` map, so the undeclared 400 on `info`
  (`{"code":"ValidationError","message":"empty path segment","field":"","reason":"empty path segment"}`)
  decodes as `InfoError::UnknownError { code: "ValidationError", message: "empty path segment" }`;
  `field` and `reason` are dropped.
- **Unreachable status arms (generator bug).** With `4XX` plus single 4xx
  codes, progenitor sorts `4XX` as if it were `400` and emits
  `400u16..=499u16 => …` before `404u16 => …`, `422u16 => …`. rustc warns
  `unreachable pattern` for each code. Since all error codes share one type
  after the merge, the workaround also drops the codes covered by
  `4XX`/`5XX` with the same schema; the status match is `200u16`,
  `400u16..=499u16`, `500u16..=599u16 => Err(Error::ErrorResponse(…))`,
  else `Error::UnexpectedResponse`. The generated crates compile without
  warnings.
- **`x-amzn-errortype` and `Retry-After`:** declared in the documents
  (per-status one-value `enum`; the 429's `Retry-After` required), but
  progenitor 0.17.1 does not generate response headers. Read them
  from `ResponseValue::headers()` (`x-amzn-errortype` equals the body's
  `code` for every error, including the undeclared 400; `retry-after` →
  `"1"`), and the client never retries.
- **`x-i6-error` / retryable / `retry_after`:** dropped. Only the operation's
  description (copied into the method's doc comment) mentions
  `QuotaExceeded (429, retryable)` and `Retry-After: 1`.
  `QuotaExceeded { code, message, retry_after_ms: i64 }`.
- **`style` enum:** `pub enum EchoStyle { Plain, Shout, Whisper }` with
  `Display`/`FromStr` (`"plain"`). The `allOf: [$ref]` wrapper doesn't hurt:
  the field is `pub style: EchoStyle`, not a wrapper type.
- **Defaults:** `repeat` and `style` are not `Option`.
  `#[serde(default = "defaults::default_nzu64::<NonZeroU32, 1>")] pub repeat: NonZeroU32`
  and `#[serde(default = "defaults::echo_request_style")] pub style: EchoStyle`
  only apply when deserializing. `EchoRequest::builder()` fills them in, so you
  can leave them out; they are still sent (`"repeat":1,"style":"plain"`). With
  progenitor's default positional interface there is no builder and no
  `Default`, and every struct literal has to write them.
- **Builder errors come late.** A setter takes anything that converts and keeps
  a failure until `send()`, which returns `Error::InvalidRequest` without sending
  (`error converting supplied value for repeat: …` for `repeat(0)`,
  `no value supplied for message`).
- **`Transform` union (oneOf without discriminator, single-key objects):**
  a proper externally tagged enum,
  `pub enum Transform { Reverse(Reverse), Case(Case), Replace(Replace), Truncate(Truncate) }`
  (each variant `#[serde(rename = "reverse")]` etc.), with `pub struct Reverse {}`. Steps are built as `Transform::Reverse(Reverse {})`,
  `Transform::Case(Case { style: CaseStyle::Title })`. `AppliedStep.step` is a
  `Transform` again and `AppliedStep.kind` a `StepKind` enum. `Transform` only
  derives `Clone, Debug, Serialize, Deserialize` (no `PartialEq`).
- **`stats` map:** `pub stats: ::std::collections::HashMap<String, i64>`
  (iteration order is random).
- **Unsigned ranges become `i64`.** `int64` + `minimum: 0` (+
  `maximum: 4294967295`) is `i64` everywhere: `repeated`, `step_index`,
  `max_chars`, `retry_after_ms`, the `stats` values. typify ignores
  the bounds for `int64` and never reads `x-i6-format`. Only `repeat`
  (`int32`, `minimum: 1`) becomes `NonZeroU32`.
- **Length checks are enforced, item and value bounds are not.**
  `maxLength` and `minLength` are checked by newtypes with `FromStr`
  (`EchoRequestMessage`, `TransformRequestText`, `ReplaceFrom`,
  `ReplaceTo`): `"".parse::<ReplaceFrom>()` is
  `Err("shorter than 1 characters")`, so the empty pattern can't reach the
  server. `maxItems: 16` on
  `steps` is not: it is a plain `Vec<Transform>`, and 17 steps get the
  server's 400 `ValidationError { field: "steps", reason: "must have at most 16 items" }`.
  `maximum` isn't checked either (`NonZeroU32::new(101)` builds; the server
  answers `must be at most 100, got 101`), while `minimum: 1` makes
  `repeat: 0` unrepresentable (`NonZeroU32`).
- **Shared schemas are duplicated** per crate (`echo_alpha::types::UnknownError` ≠
  `echo_beta::types::UnknownError`). `Error` and `ResponseValue` are shared:
  both crates re-export `progenitor_client`'s.
- **Extra request header:** every call sends `api-version: 0.1.0` (from
  `info.version`).
- **Error `Display`:** `CommunicationError` displays without its cause
  (`Communication Error: error sending request for url (…)`), so
  the example's message doesn't say "Connection refused" or `UnknownIssuer`;
  walk `source()` for that.
- **Generated manifest:** `progenitor-client = "0.17.1"`,
  `reqwest = { version = "0.13", default-features = false, features = ["json", "query"] }`
  and `serde`: no TLS (see [Use it in your own project](#use-it-in-your-own-project)).
- **`cargo progenitor` needs nightly rustfmt** (`Unstable("wrap_comments, normalize_doc_attributes")`
  on stable), which is why `generate` uses the library recipe.
