# i6 API: example clients built from the OpenAPI document

This repository shows how a user of a **second-tier language** (.NET, Node/TypeScript or
Python) works with the i6 API platform. These users get no SDK, only the
**OpenAPI document** that the platform publishes at `GET <proxy>/openapi.json`.

| Tier | Languages | What the platform ships |
|---|---|---|
| First | Rust | A typed SDK crate (`i6-api-sdk-client`) plus an example app |
| Second | .NET, Node/TypeScript, Python | Only the unified OpenAPI 3.1 document |

Each client here is written the way an external user would write it:

- The only input is the OpenAPI JSON served by the proxy, snapshotted to
  [`openapi/i6-api.openapi.json`](openapi/i6-api.openapi.json).
- All request/response types and operation calls come from a **mainstream, pinned
  generator**. There are no hand-written DTOs and no hand-written HTTP paths for API
  operations, and generated code is never edited by hand.
- `rust/` covers the remaining case: a Rust user who does **not** use the first-tier SDK
  and generates their own client from the same document, like any other OpenAPI consumer.
- When the document causes a generator to fail or produce awkward output, the client
  lives with it, and the problem is listed under [Findings](#findings) so it can be
  fixed in the platform. Neither the spec snapshot nor the generated code is patched.

```
openapi/i6-api.openapi.json   snapshot of <proxy>/openapi.json (pretty-printed, content as served)
dotnet/                       .NET 10 CLI: Kiota-generated client
node/                         Node 24 / TypeScript CLI: openapi-typescript + openapi-fetch
python/                       Python 3.13 CLI: openapi-python-client (httpx2)
rust/                         Rust CLI built from the document alone (no first-tier SDK)
```

## Generators

Every generator is version-pinned and runs against the committed snapshot, never against
a live server.

| Client | Generator (pinned) | Runtime | Why |
|---|---|---|---|
| `dotnet/` | Microsoft Kiota 1.40.0, as a local `dotnet tool` | `Microsoft.Kiota.Bundle` 2.2.0 | Microsoft's own generator. It reads OpenAPI 3.1 natively, installs as a pinned tool, and its output is analyzer-clean once marked as generated. |
| `node/` | openapi-typescript 7.13.0 | openapi-fetch 0.17.0 | The de facto TypeScript choice. It generates types only, has no runtime codegen, and takes a pluggable `fetch` hook. |
| `python/` | openapi-python-client 0.30.0 | httpx2 2.18.1 + h2 | The most widely used Python generator. Its output is fully typed and passes `mypy --strict` on its own. |
| `rust/` | openapi-generator 7.28.0 (`rust` generator, async reqwest). The jar is fetched and SHA-256-checked by `cargo xtask generate`, which needs Java 11+. | reqwest 0.13.5 | The Rust-native choice, progenitor 0.17.1, can't generate this document. It used to reject 3.1 outright, and on the 3.0.3 document it now panics on every operation (`assertion failed: response_types.len() <= 1`, because of `200` plus `default`). openapi-generator is the next most widely used option and handles the document as is. |

**Generated code is committed.** Readers can see exactly what each generator produces
from the platform's document, the repository works right after cloning, and any change to
the spec shows up as a reviewable diff of the generated code. Each `generate` step cleans
its output directory first and is deterministic: running it twice leaves no diff.

## HTTP/2 cleartext (h2c) friction

The proxy accepts only HTTP/2 with prior knowledge over plain TCP. None of the
ecosystems' default HTTP stacks does that, so every client has to opt in explicitly.
Without that, the proxy answers `505` or the connection fails.

| Client | Default behaviour | What the client does |
|---|---|---|
| .NET | `HttpClient` sends HTTP/1.1 to `http://` URLs and gets `505` | `HttpClient` from `KiotaClientFactory.Create(...)`, with `DefaultRequestVersion = HttpVersion.Version20` and `DefaultVersionPolicy = HttpVersionPolicy.RequestVersionExact`, passed to Kiota's `DefaultRequestAdapter` |
| Node | Built-in `fetch` (undici) has no h2c prior-knowledge mode | A small `fetch`-compatible adapter over `node:http2` (one session per origin), passed to `createClient({ baseUrl, fetch })` |
| Python | `httpx2` speaks HTTP/1.1 and gets `505`. `http2=True` alone still gets `505` because it needs TLS/ALPN | `httpx_args={"http1": False, "http2": True}` passed through the generated `Client`, with the `httpx2[http2]` extra installed (the generated package doesn't depend on `h2`) |
| Rust | `reqwest::Client` speaks HTTP/1.1 to `http://` URLs and gets `505` | `reqwest::Client::builder().http2_prior_knowledge()` (reqwest `http2` feature, which the generated crate doesn't enable), passed in as `Configuration { client, base_path, .. }` |

## The platform in one paragraph

A single entrypoint proxy (default `http://127.0.0.1:8080`) fronts several upstream
APIs. In this proof of concept those are `echo-alpha` (`GET /echo-alpha/info`,
`POST /echo-alpha/echo`) and `echo-beta` (`GET /echo-beta/info`,
`POST /echo-beta/reverse`). The proxy speaks **HTTP/2 over cleartext with prior knowledge
only (h2c)**. It has no TLS and no HTTP/1.1, and an HTTP/1.x request gets `505`. Every
error is a non-200 response with the JSON body `{"error":{"code":"…","message":"…"}}`. The
unified document prefixes each API's paths with `/<api>`, renames its schemas to
`<api>.<Schema>` (for example `echo-alpha.EchoRequest`) and its operationIds to
`<api>.<op>`, and tags each operation with `<api>`.

### Running the platform locally

From a checkout of the platform repository, start each process in its own terminal, all
from the same directory (they share the `.i6/registry` discovery directory):

```sh
cargo run -q -p echo-alpha
cargo run -q -p echo-beta
cargo run -q -p i6-api-proxy -- --listen 127.0.0.1:8080
```

Check that it works with `curl --http2-prior-knowledge -sS http://127.0.0.1:8080/openapi.json`.

## What every client does

`i6-example [--proxy URL]` defaults to `$I6_PROXY_URL`, or `http://127.0.0.1:8080` if
that is not set. It then:

1. Calls `echo-alpha` info, then `echo` with `repeat: 3`, and checks that the message
   comes back repeated three times and concatenated, `repeated == 3`, and
   `served_by == "echo-alpha"`.
2. Calls `echo-beta` info, then `reverse` with tags and `uppercase: true`. It checks
   that the text is reversed by Unicode scalar value and then uppercased, that the tags
   come back unchanged, that `char_count` equals the number of scalar values, and that
   `served_by == "echo-beta"`.
3. Shows error handling by calling `echo` with `repeat: 0`. It expects HTTP 400 and
   prints the decoded `{"error":{code,message}}`.
4. Prints a summary. On any unexpected outcome, including an unreachable proxy, it
   prints a clear message and exits with a non-zero code.

The same three steps apply in every language:

| Step | Purpose |
|---|---|
| `fetch-spec` | Downloads `<proxy>/openapi.json` over h2c into `openapi/i6-api.openapi.json`. All implementations write byte-identical files. |
| `generate` | Runs the pinned generator against the snapshot into a clearly marked generated directory. |
| run | Builds and runs the CLI. |

See [`dotnet/README.md`](dotnet/README.md), [`node/README.md`](node/README.md),
[`python/README.md`](python/README.md) and [`rust/README.md`](rust/README.md) for the exact
commands.

## Findings

These are problems the unified OpenAPI document causes for mainstream generators. They
are deliberately not worked around in the spec or in generated code. Each per-language
README has the full details and the exact generator output.

### Resolved by the platform (spec now 3.0.3, with a shared `ApiError`, constraints, `servers` and PascalCase names)

- **Typed errors:** every client now decodes the 400 through the generated `ApiError`.
  - Kiota: `ApiError : ApiException`, mapped as `XXX`.
  - openapi-fetch: `error` is typed as `ApiError`.
  - openapi-python-client: `parsed` is `ApiError`.
  - openapi-generator: `EchoAlphaEchoError::DefaultResponse(models::ApiError)`.

  The untyped-JSON fallbacks are gone.
- **`repeat` range and defaults:** these now match the server (1..100, default 1). The server message is now `invalid request body at `repeat`: must be at least 1, got 0`.
- **Unsigned 32-bit values:** they fit everywhere now (`int64` plus `minimum`/`maximum`).
- **Dotted names:** gone, along with openapi-generator's 34 rename warnings, its 3.1-beta warning and openapi-typescript's invalid `--root-types-keep-casing` output.
- **Kiota:** `No server url found in the OpenAPI document…` is gone, and the models are now flat (`Models.EchoAlphaEchoRequest`).
- **Docs:** operation descriptions now become doc comments in all four clients.

### Still problematic (spec side)

1. **`servers: [{"url":"/"}]` doesn't help any generator.** Kiota still warns on every
   run: `OpenAPI warning: #/ - A servers entry (v3) or host + basePath + schemes
   properties (v2) was not present in the OpenAPI description. The root URL will need to
   be set manually with the request adapter.` openapi-generator still logs `'host' (OAS
   2.0) or 'servers' (OAS 3.0) not defined in the spec. Default to [http://localhost]…`.
   Nothing is lost, since every client has to be given the proxy URL anyway, but the
   warning remains.
2. **Progenitor can't handle `200` plus `default`.** On every operation it panics with
   `assertion failed: response_types.len() <= 1` (`progenitor-impl-0.17.1/src/method.rs:1202:9`)
   because it treats `default` as a possible success type. In a throwaway copy, declaring
   `4XX` and `5XX` instead of `default` let progenitor generate a fully typed client
   (`Error<types::ApiError>`, `repeat: NonZeroU64`, validated string newtypes,
   `deny_unknown_fields`). Kiota maps `4XX`/`5XX` just as well; that change would let the
   Rust client drop Java.
3. **The error message is nested.** Kiota's `ApiError.Message` is the generic
   `Exception of type '…ApiError' was thrown.` because it can only promote a top-level
   string property (`x-ms-primary-error-message`). openapi-generator's `Display` likewise
   prints only `error in response: status code 400 Bad Request`.
4. **Operation names still stutter in Python and Rust.** The tag is `echo-alpha` and the
   operationId is `echoAlphaEcho`, which gives `api.echo_alpha.echo_alpha_echo` and
   `echo_alpha_api::echo_alpha_echo`. operationIds without the API prefix (`echo`) would
   still be unique inside each tag, but some generators need globally unique
   operationIds, so this is a trade-off rather than a clear fix.
5. **Each API gets its own copy of identical schemas.** `EchoAlphaInfoResponse` and
   `EchoBetaInfoResponse` are still two unrelated types in every client.
6. **There is no `info.license`.** openapi-generator still stamps the crate `license = "Unlicense"`.
7. **Non-JSON error bodies break the "every non-200 is `ApiError`" promise.** The
   platform's own HTTP/1.x rejection is a `text/plain` 505. A Python client that
   reaches it gets `json.decoder.JSONDecodeError` from inside the generated call.

### New with this spec version (generator behaviour triggered by it)

- **openapi-typescript 7 makes every property with a `default` required, even in request
  bodies.** `repeat` and `uppercase` become mandatory, and type-checking fails with
  `Property 'repeat' is missing in type '{ message: string; }' but required in type '{ message: string; repeat: number; }'`.
  The client passes `--default-non-nullable false` to keep them optional.
- **openapi-python-client always sends defaults.** `repeat: int | Unset = 1` turns
  `EchoAlphaEchoRequest(message="x")` into `{"message": "x", "repeat": 1}`.
  `from_dict` doesn't apply the default. `sync()` is typed
  `ApiError | EchoAlphaEchoResponse | None` and hides the status code.
- **openapi-generator (Rust) widens integers.** It picks the type from `format` alone, so
  `repeat` and `repeated` went from `u32` to `u64`, and `x-i6-format` and `maximum` are
  ignored. Declaring `format: int32` for values whose maximum fits (i.e. `repeat`) would
  give it a narrower type.

### Generator limitations (not the platform's fault)

- No generator enforces `minimum`/`maximum`/`maxLength`/`maxItems` client-side, so all
  four send `repeat: 0` and get the server's 400. Progenitor would, if it could run.
- Kiota makes every property nullable with a public setter, even required ones, and
  stamps `[GeneratedCode("Kiota", "1.0.0")]`.
- openapi-fetch doesn't reject extra literal properties in `body`, and TypeScript `number`
  loses precision above 2^53 for `int64`.
- openapi-python-client renames `reversed` to `reversed_`, needs
  `package_name_override`, depends on `httpx2` without the `http2` extra, and doesn't pin
  its build backend in `uv.lock`.
- openapi-generator (Rust) ignores defaults and `additionalProperties: false`, emits 10 ×
  `ApplicationJson cannot be used as a model name. Renamed to ApplicationSlashJson`, and
  its output fails `clippy -D warnings` (11 × `needless_return`) and rustfmt. Its crate
  therefore lives outside the example's workspace.
- progenitor's CLI needs a nightly rustfmt on stable:
  `Unstable("wrap_comments, normalize_doc_attributes")`.
