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
| `rust/` | openapi-generator 7.28.0 (`rust` generator, async reqwest). The jar is fetched and SHA-256-checked by `cargo xtask generate`, which needs Java 11+. | reqwest 0.13.5 | The Rust-native choice, progenitor 0.17.1, rejects the document outright (`invalid version: 3.1.0`; it accepts only `3.0.x`). openapi-generator is the next most widely used option and accepts 3.1, though it labels its 3.1 support beta. |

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

### Problems in the document

1. **No error responses are declared.** Every operation lists only `"200"`, so no
   generator can produce a typed error for the `{"error":{code,message}}` envelope, and
   every client has to decode it from untyped JSON:
   - Kiota throws a bare `ApiException`: `The server returned an unexpected status code and no error factory is registered for this code: 400`. It has no body, so the client reads the body through `BodyInspectionHandlerOption`.
   - openapi-fetch types `error` as `never`/`undefined`.
   - openapi-python-client returns `parsed=None`, or raises `UnexpectedStatus` with raw bytes. Because undeclared statuses yield `None`, even `sync()` returns `T | None`.
   - openapi-generator (Rust) gives `XxxError::UnknownValue(serde_json::Value)`, and its `Display` drops the server message.

   Fix: declare a shared `Error` schema and a `default` (or `4XX`/`5XX`) response on every operation.
2. **`repeat` documents the wrong range.** The schema has `minimum: 0` and no `maximum`,
   and "default 1" appears only in the description. The server accepts only 1..100
   (`repeat must be between 1 and 100, got 0`). Every generated client accepts `0` and
   `101` without complaint. Fix: `minimum: 1`, `maximum: 100`, `default: 1`.
3. **Unsigned integers are declared as signed formats.** `format: int32` / `int64` plus
   `minimum: 0` plus `x-i6-format: uint32/uint64` gives `int?`/`long?` in .NET, `number`
   in TypeScript (which loses precision above 2^53 and has no bigint option) and `int` in
   Python. In Rust it gives `i32`/`i64`, or `u32`/`u64` only with `preferUnsignedInt`.
   Every generator ignores `x-i6-format`. A uint32 above 2^31-1 isn't a valid int32
   either.
4. **There is no `servers` entry.** Kiota warns on every run (`A servers entry (v3) or
   host + basePath + schemes properties (v2) was not present in the OpenAPI description…`
   / `No server url found in the OpenAPI document…`), and openapi-generator falls back to
   `http://localhost`. A relative `servers: [{"url": "/"}]` would do.
5. **Dotted names (`<api>.<Schema>`, `<api>.<op>`).**
   - openapi-generator emits 34 rename warnings, for example `echo_alpha/echo_request cannot be used as a model file name. Renamed to echo_alpha_echo_request`.
   - openapi-typescript's `--root-types-keep-casing` emits invalid TypeScript (`export type Schemaecho-alpha.EchoRequest`, `TS1005`).
   - Elsewhere the names become `EchoAlphaEchoRequest` (Python, TypeScript root types and Rust) or, in Kiota, the `Models.EchoAlpha.EchoRequest` namespace.
   - Because the API name is in both the tag and the operationId, Python and Rust calls stutter: `api.echo_alpha.echo_alpha_echo.sync_detailed(...)` and `echo_alpha_api::echo_alpha_echo(...)`.

   A separator that generators read as a word boundary (for example
   `EchoAlpha_EchoRequest`), or operationIds without the API prefix (the tag already
   scopes them), would avoid most of this.
6. **Each API gets its own copy of identical schemas.** `echo-alpha.InfoResponse` and
   `echo-beta.InfoResponse` become two unrelated types everywhere. Shared code needs
   aliases (.NET), a constrained type variable (Python) or duplicated handling.
7. **The document has no operation `summary`/`description`, `info.description` or
   `info.license`.** Generated methods have no doc comments, and openapi-generator stamps
   the Rust crate `license = "Unlicense"`.
8. **It is OpenAPI 3.1.** That is valid, but progenitor (the main Rust-native generator)
   rejects it (`unexpected or unhandled format in the OpenAPI document invalid version:
   3.1.0`), and openapi-generator warns `OpenAPI 3.1 support is still in beta`. With only
   the version string changed to `3.0.3`, a throwaway copy generates fine with progenitor.
   The document uses no 3.1-only features, so the platform could serve `3.0.3`.

### Generator limitations seen along the way (not the platform's fault)

- Kiota makes every property nullable with a public setter, even required ones, and
  stamps `[GeneratedCode("Kiota", "1.0.0")]` regardless of version.
- openapi-fetch doesn't reject extra literal properties in `body` (`additionalProperties:
  false` is only enforced when you assign to a typed variable first).
- openapi-python-client renames `reversed` to `reversed_`. It needs
  `project_name_override`/`package_name_override` to avoid `i_6_api_client`, depends on
  `httpx2` without the `http2` extra, and its build backend (`uv_build`) isn't pinned by
  `uv.lock`.
- openapi-generator (Rust) output fails `clippy -D warnings` (11 × `needless_return`,
  plus pedantic lints) and isn't rustfmt-formatted. It ignores `additionalProperties:
  false`, ships unused dependencies plus `git_push.sh`/`.travis.yml`, and has no
  `[lints]` table, so the generated crate lives outside the example's workspace.
