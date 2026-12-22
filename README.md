# i6 API: example clients built from the OpenAPI documents

Small programs that call the i6 platform from C#, TypeScript, Python and Rust without an
SDK. Each API behind the proxy publishes its OpenAPI document at
`GET <proxy>/<api>/openapi.json`; the clients here are generated from those documents with a
mainstream generator per language. (For Rust the platform also ships a typed SDK,
`i6-api-sdk-client`; this repository does not use it.)

Every example is one file that makes the same four calls: repeat a message, shout it, run a
text through a list of transform steps, and handle the typed errors of a rejected call.

## Run an example

You need a running platform ([below](#running-the-platform-locally)). The base URL is
`$I6_BASE_URL`, else `https://localhost:8443`.

| Example | Run | Needs |
|---|---|---|
| C#: [`dotnet/example/Program.cs`](dotnet/example/Program.cs) | `cd dotnet && dotnet run --project example` | .NET SDK 10 |
| TypeScript: [`node/main.ts`](node/main.ts) | `cd node && node main.ts` | Node 24+ |
| Python: [`python/main.py`](python/main.py) | `cd python && uv run main.py` | uv |
| Rust: [`rust/src/main.rs`](rust/src/main.rs) | `cd rust && cargo run` | Rust 1.88+ |

If the proxy uses a private CA, trust it through the environment: `SSL_CERT_FILE=ca.pem`
(.NET, Python and Rust on Linux) or `NODE_EXTRA_CA_CERTS=ca.pem` (Node). `http://` works
too. Each program prints:

```text
hello hello hello 
HELLO I6
DLROW
"secret" is not allowed
```

An unexpected error ends the program with a non-zero exit code.

## What the code looks like

### C# (Kiota)

```csharp
var baseUrl = Environment.GetEnvironmentVariable("I6_BASE_URL") ?? "https://localhost:8443";
var anonymous = new AnonymousAuthenticationProvider();
var alpha = new EchoAlphaClient(new DefaultRequestAdapter(anonymous) { BaseUrl = $"{baseUrl}/echo-alpha" });
var beta = new EchoBetaClient(new DefaultRequestAdapter(anonymous) { BaseUrl = $"{baseUrl}/echo-beta" });

// Repeat a message three times.
var repeated = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello ", Repeat = 3 });
Console.WriteLine(repeated?.Message);
```

### TypeScript (orval, fetch client)

```ts
import { echo, EchoStyle } from "./generated/echo-alpha.ts";
import { CaseStyle, transform } from "./generated/echo-beta.ts";

// Repeat a message three times.
const repeated = await echo({ message: "hello ", repeat: 3 });
if (repeated.status !== 200) throw new Error(repeated.data.message);
console.log(repeated.data.message);
```

### Python (openapi-python-client)

```python
base_url = os.environ.get("I6_BASE_URL", "https://localhost:8443")
alpha = EchoAlphaClient(base_url=f"{base_url}/echo-alpha")
beta = EchoBetaClient(base_url=f"{base_url}/echo-beta")

# Repeat a message three times.
reply = echo.sync(client=alpha, body=EchoRequest(message="hello ", repeat=3))
if not isinstance(reply, EchoResponse):
    sys.exit(f"Unexpected reply: {reply}")
print(reply.message)
```

### Rust (progenitor)

```rust
let base = std::env::var("I6_BASE_URL").unwrap_or_else(|_| "https://localhost:8443".into());
let alpha = echo_alpha::Client::new(&format!("{base}/echo-alpha"))?;
let beta = echo_beta::Client::new(&format!("{base}/echo-beta"))?;

// Repeat a message three times.
let request = EchoRequest::builder().message("hello ").repeat(3);
let reply = alpha.echo().body(request).send().await?;
println!("{}", reply.message);
```

## Using an example in your own project

1. Generate a client per API from `<proxy>/<api>/openapi.json`. orval (`input.target`),
   openapi-python-client (`--url`) and Kiota (`-d`) can read the document by URL directly.
   progenitor needs the extra step described under [progenitor](#progenitor-0171-rust). The
   settings used here are in [`tools/`](tools/README.md).
2. Copy the example file and add the dependencies its README names (TypeScript has none).
3. Point each client at `<base>/<api>` (for TypeScript that is the `baseUrl` in the
   [orval configuration](tools/node/orval.config.ts)). The documents' `servers` URL is only the
   address they were fetched from. Kiota bakes it in as a fallback; the other generators
   ignore it.

## Layout

```
openapi/echo-alpha.openapi.json   snapshot of <proxy>/echo-alpha/openapi.json (pretty-printed, content as served to Host localhost:8443)
openapi/echo-beta.openapi.json    snapshot of <proxy>/echo-beta/openapi.json
dotnet/    example/ (Program.cs + .csproj), client/ (Kiota output: EchoAlpha, EchoBeta)
node/      main.ts, generated/echo-alpha.ts, generated/echo-beta.ts (orval output), package.json, tsconfig.json
python/    main.py, generated/echo-alpha-client (echo_alpha), generated/echo-beta-client (echo_beta)
rust/      src/main.rs, echo-alpha-client/, echo-beta-client/ (progenitor output)
tools/     fetch-spec and generate tooling, one subdirectory per language (see tools/README.md)
```

The language directories hold only what a user would keep in their own repository. The
repository's own tooling lives in [`tools/`](tools/README.md).

### Snapshots and the `servers` URL

The proxy writes the authority of the request (`Host`, or HTTP/2 `:authority`) into each
document's `servers` URL. All four fetch tools send `Host: localhost:8443` (`--authority
HOST:PORT` to change it) while connecting to `--proxy`. The proxy itself then renders `servers` as
`https://localhost:8443/<api>`, the documented default address, so a fetch from any local
port gives the same bytes. Nothing in a served document is rewritten afterwards; the
snapshot is exactly what the proxy serves to a client that names `localhost:8443`. The
scheme still comes from the connection, so fetch over `https://` (a fetch over `http://`
gives `http://localhost:8443/<api>`). How each tool sets it:

- Python (`httpx2`) and .NET (`HttpRequestMessage.Headers.Host`): a `Host` header, default
  client otherwise. .NET would also use it as `:authority` over HTTP/2.
- Node: the global `fetch` (undici) silently drops a `host` header, so `fetch-spec.ts` uses `node:https`/`node:http` `get` with `headers.host`.
- Rust: over HTTP/2 reqwest sends `:authority` from the URL and the extra `host` header is
  ignored by the proxy, so `fetch-spec` uses `ClientBuilder::http1_only()` plus the header.

All four write byte-identical snapshots.

## Generators

Every generator is version-pinned, runs against the committed snapshots and is
deterministic: running it twice leaves no diff. **Generated code is committed** and never
edited by hand.

| Client | Generator (pinned) | Runtime | HTTP stack (defaults) |
|---|---|---|---|
| `dotnet/` | Microsoft Kiota 1.40.0 (local `dotnet tool`) | `Microsoft.Kiota.Bundle` 2.2.0 | `KiotaClientFactory` `HttpClient`: HTTP/2 via ALPN, else HTTP/1.1 |
| `node/` | orval 8.54.0, `client: "fetch"`, `mode: "single"`, a runtime `baseUrl` ([`tools/node/orval.config.ts`](tools/node/orval.config.ts)) | none: the generated code calls the global `fetch` | Node 24 global `fetch` (undici) |
| `python/` | openapi-python-client 0.30.0 (+ ruff 0.17.8 post-hook) | httpx2 2.18.1 | `httpx2.Client` (HTTP/1.1; no `h2` installed) |
| `rust/` | progenitor 0.17.1 as a library (builder interface) + prettyplease 0.3.0, after an error-merging step (below) | reqwest 0.13.5, progenitor-client | reqwest default features: rustls + `rustls-platform-verifier`, HTTP/2 via ALPN |

### Why orval for TypeScript

openapi-fetch returned `{ data, error, response }`, where `error` was the union of every
error body of the operation, not tied to `response.status`. Because the fallback had
`code: string`, `error.code === "ForbiddenWord"` still left `ForbiddenWord | ApiError`, so
`.word` was TS2339 until an extra `"word" in error` check. orval's fetch client returns
`{ data, status, headers }` as a union with **one member per declared status**:
`if (r.status === 422) r.data.word` compiles with no cast and no `in`, and `r.data.word`
without the status check is TS2339. Its output passes the repository's full strict
`tsconfig` (`exactOptionalPropertyTypes`, `noUncheckedIndexedAccess`,
`noPropertyAccessFromIndexSignature`, `erasableSyntaxOnly`, no `skipLibCheck`) and runs
under Node 24 type stripping as is (no imports, enums as `as const` objects). It also
needs **no runtime package** (openapi-fetch was the only one) and rejects unknown keys in
inline request bodies (TS2353). What is lost: openapi-typescript typed the response
headers per status (although openapi-fetch never applied those types); orval types every
response's `headers` as a plain `Headers`.

orval 8.54.0 is the `latest` npm tag (8.x stable; no rc/next/alpha). It is a dev
dependency of `tools/node` only, installed with `--ignore-scripts` (its one install script,
esbuild's `postinstall` binary check, is not needed for generation). `npm run
generate:check` is orval's own `--outdated` mode (exit 1 for a stale or missing file).
`output.baseUrl` in its `runtime` form puts an expression in front of every generated path:
`I6_BASE_URL`, else `https://localhost:8443`, read at each call. The operations are therefore
plain functions that need no client object. To use one generated file with several base URLs,
set `httpClientInjection: "factory"` instead and pass each client a `fetch` that adds the base.

## Findings

What each generator makes of the documents, checked against the generated code and a live
platform (i6-api `348403c`). The examples show only a small part of this. The documents
declare one error schema per operation and status, plus an open `UnknownError` for the rest
of `4XX`/`5XX`. They are used exactly as served; the only input change anywhere is the progenitor
error-merging step, which runs in memory and is documented below. The language READMEs
have the exact generator output.

Common to all four:

- **One schema per status types every error in every generator.** Kiota generates
  an exception class for every status (400 `ValidationError`, 422 `ForbiddenWord` /
  `ResultTooLarge`); openapi-python-client decodes each status to exactly one class; orval
  types `data` per status; progenitor needs one type per *operation* (merge step, below).
- **The open `UnknownError` keeps unknown errors decodable.** An undeclared 400 on
  `info` arrives as `UnknownError {code: "ValidationError", …}` everywhere.
  The extra members (`field`, `reason`) are kept by Kiota (`AdditionalData`),
  openapi-python-client (`additional_properties`) and orval (`[key: string]: unknown`), and
  dropped (ignored) by progenitor.
- **The error headers are declared, and no generator models them.** Every per-status
  error response declares `x-amzn-errortype` (`required`, a one-value `enum`;
  `4XX`/`5XX`: plain optional string), the 429 a required `Retry-After` (integer ≥ 1) and
  every 503 an optional one.

  | Generator | `x-amzn-errortype` | `Retry-After` | Built-in retry |
  |---|---|---|---|
  | Kiota 1.40.0 | not modeled (raw `ResponseHeaders`) | not modeled (raw) | `RetryHandler` honours it: 4 requests over ~3.1 s, then `AggregateException` of untyped `ApiException`s, losing `QuotaExceeded` |
  | orval 8.54.0 (fetch) | not modeled (every response member has `headers: Headers`, `get` → `string \| null`) | not modeled (`get("retry-after")` → `"1"`) | none |
  | openapi-python-client 0.30.0 | ignored (raw `Response.headers`) | ignored | none |
  | progenitor 0.17.1 | ignored (raw `ResponseValue::headers()`) | ignored | none |

  Both can be read from the raw response. The type header always equals the body's `code`.
- **`retryable` (`x-i6-error: {status, retryable, retry_after}`) is ignored by all four.**
  Retryability survives only as prose in the operation description.
- **Unsigned ranges are not used.** `int64` + `minimum: 0` (+ `maximum: 4294967295`) is
  `long?` / `number` / `int` / `i64`; `x-i6-format: uint32|uint64` is ignored. No client
  checks `maximum` or `maxItems` (17 steps reach the server everywhere); only progenitor
  checks `minimum: 1` (`NonZeroU32`) and `minLength`/`maxLength` (newtypes).
- **Shared schemas are generated once per API** (`UnknownError`, `ValidationError`,
  `InfoResponse`, …), so a program using both APIs needs aliases or separate imports.

### Kiota 1.40.0 (.NET)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum (`allOf` + `$ref`, default) | ✅ | `public EchoStyle? Style`, `enum EchoStyle { Plain, Shout, Whisper }` |
| Defaults | ⚠️ always sent | constructor sets `Repeat = 1; Style = EchoStyle.Plain;` → body `{"message":"m","repeat":1,"style":"plain"}`; every property nullable |
| `Transform` union (oneOf, no discriminator, externally tagged) | ⚠️ write-only | `Transform : IComposedTypeWrapper` with `TransformMember1..4`; warning `The schema Transform is a polymorphic type but does not define a discriminator. This will result in serialization errors.` (the only warning). Requests serialize correctly (`{"case":{"style":"title"}}`), but `AppliedStep.Step` comes back with all four members `null` |
| `stats` map (`additionalProperties: integer`) | ⚠️ untyped | empty class `TransformResponse_stats : IAdditionalDataHolder`; values are boxed `decimal` in `AdditionalData` |
| Error statuses (one schema each) | ✅ | an exception class per status: 400 `ValidationError {Field, Reason}`, 422 `ForbiddenWord {Word}` / `ResultTooLarge {StepIndex, MaxChars}`, 429 `QuotaExceeded {RetryAfterMs}`, 404/413/415/5xx; `Exception.Message` = server message |
| `UnknownError` fallback | ✅ | `{ "XXX", UnknownError.CreateFromDiscriminatorValue }`; open, so it is an `IAdditionalDataHolder`: the undeclared 400 gives `Code == "ValidationError"`, `AdditionalData {field: "", reason: "empty path segment"}` |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, not modeled | no response-header models; raw `ApiException.ResponseHeaders` |
| retryable | ⚠️ ignored, and still lossy | after the retries it throws `AggregateException: Too many retries performed…` of four untyped `ApiException`s (429) |
| Unsigned ranges | ❌ | `long?` / `int?`; `minimum`/`minLength` unchecked (`Repeat = 0`, `From = ""` reach the server) |

To get the typed `QuotaExceeded`, turn the retries off for the call with
`RetryHandlerOption { MaxRetry = 0 }`. To know which step was applied, read the `StepKind` enum.
No Kiota option names the `TransformMember1..4` or shortens the adapter setup.

### orval 8.54.0, fetch client (Node)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum | ✅ | `export const EchoStyle = { plain: 'plain', shout: 'shout', whisper: 'whisper' } as const` + `type EchoStyle = typeof EchoStyle[keyof typeof EchoStyle]`: a runtime list of values; `"loud"` is TS2322 |
| Defaults | ✅ not sent | `repeat?: number`, `style?: EchoStyle`; the body is the argument as given, so the server applies `1`/`plain` |
| `Transform` union | ✅ mostly | `{ reverse: Reverse } \| { case: Case } \| { replace: Replace } \| { truncate: Truncate }`, narrowed with `"case" in step`; `{ reverse: {}, case: {…} }` still type-checks; `kind` not linked to the key |
| `stats` map | ✅ | `{[key: string]: number}` (`number \| undefined` on access) |
| Error responses (one `$ref` per status) | ✅ per status | `echoResponse422 = { data: ForbiddenWord; status: 422 }`, the response is the union of all statuses: `if (r.status === 422) r.data.word`, no cast. Errors are returned, not thrown. Bodies are `JSON.parse`d and cast, not validated at runtime |
| `UnknownError` fallback (open) | ✅ | `interface UnknownError { code: string; message: string; [key: string]: unknown }` for every undeclared 4xx/5xx; extras read as `data["field"]` (`unknown`) |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, not modeled | `headers: Headers` on every member |
| retryable | ❌ ignored | JSDoc text only; no retry |
| Unsigned ranges | ❌ | `number`; `minimum`/`maximum`/`maxItems`/`minLength` only as JSDoc (`repeat: 0` type-checks) |
| Other | | operations by `operationId` (`echo(body)`); orval's `HTTPStatusCode4xx`/`5xx` lists omit some codes (e.g. `status === 425` is TS2367) |

`orval.config.ts` is a plain object, because importing orval's
`defineConfig` types fails `tools/node`'s `skipLibCheck: false` (its `.d.mts` imports
optional peers).

### openapi-python-client 0.30.0 (Python)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum | ✅ | `class EchoStyle(StrEnum)`; field `style: EchoStyle \| Unset = EchoStyle.PLAIN` |
| Defaults | ⚠️ always sent | `EchoRequest(message="x").to_dict()` → `{'message': 'x', 'repeat': 1, 'style': 'plain'}` |
| `Transform` union | ⚠️ anonymous | members would be `TransformType0..3`; `class_overrides` in [`tools/python/echo-beta.yaml`](tools/python/echo-beta.yaml) names them `ReverseStep`, `CaseStep`, `ReplaceStep`, `TruncateStep`. No `Transform` alias; decoding tries each `from_dict` in order (correct here); `applied[].step` compares equal to the sent step |
| `stats` map | ✅ | `TransformResponseStats.additional_properties: dict[str, int]` |
| Error responses | ✅ one class per status | `_parse_response`: 400 → `ValidationError`, 422 → `ForbiddenWord` (echo) / `ResultTooLarge` (transform), 429 → `QuotaExceeded`, other 4xx/5xx → `UnknownError`; no trial decoding. `parsed` is still statically the union of all bodies, so `isinstance` narrows it |
| `UnknownError` fallback (open) | ✅ extras kept | `additional_properties == {"field": "", "reason": "empty path segment"}` |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, ignored | readable on `Response.headers` (`"1"`) |
| retryable | ❌ ignored | docstring text only; no retry |
| Unsigned ranges | ❌ | `int`, no checks |
| Other | | `echo_alpha.api.default.echo`; renamed field `Replace.from_` |

### progenitor 0.17.1 (Rust)

| Feature | Result | Evidence |
|---|---|---|
| Per-status error schemas | ❌ panics as served | `progenitor-impl-0.17.1/src/method.rs:1202:9: assertion failed: response_types.len() <= 1`; one error type per **operation** only, so a merge step is needed |
| … after the merge step | ✅ typed | `Result<ResponseValue<types::EchoResponse>, Error<types::EchoError>>`; `EchoError` is an untagged enum `ValidationError(..) \| NotFound(..) \| … \| ForbiddenWord(..) \| QuotaExceeded(..) \| … \| UnknownError(..)`; the type doesn't say which status carries which error (`response.status()` does) |
| `UnknownError` fallback (open) | ⚠️ must be last; extras dropped | no `deny_unknown_fields`, so it matches **any** error body; the merge step puts it last. Undeclared 400 → `InfoError::UnknownError { code: "ValidationError", .. }`, `field`/`reason` ignored |
| `style` enum | ✅ | `enum EchoStyle { Plain, Shout, Whisper }` with `Display`/`FromStr` |
| Defaults | ✅ with builders, always sent | the builder interface (`InterfaceStyle::Builder`, set in `tools/rust`) fills them in; with the default positional interface every struct literal must write them |
| `Transform` union | ✅ best of the four | externally tagged `enum Transform { Reverse(Reverse), Case(Case), Replace(Replace), Truncate(Truncate) }`; decodes `applied[].step`; no `PartialEq` |
| `stats` map | ✅ | `HashMap<String, i64>` |
| `minLength` / `minimum` | ✅ enforced client-side | `"".parse::<ReplaceFrom>()` → `Err("shorter than 1 characters")`; `repeat` is a `NonZeroU32`, so 0 is refused before sending (`Error::InvalidRequest`) |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, ignored | `response.headers().get(…)` |
| retryable | ❌ ignored | doc comment text only; no retry |
| Unsigned ranges | ⚠️ | `int64` + `minimum: 0` → `i64`; `maximum`/`maxItems` not checked |
| Other | | every request sends `api-version: 0.1.0`; `CommunicationError`'s message drops the cause |

**Worked around:**
- [`tools/rust/src/merge_errors.rs`](tools/rust/src/merge_errors.rs) does what
  progenitor's own TODO at that assertion describes, on the document instead of in the
  generator: per operation it adds `<OperationId>Error = oneOf[...]` of its error schemas
  (single-code schemas first in document order, `4XX`/`5XX` `UnknownError` last,
  duplicates dropped) and points every error response at it. It also drops status codes already covered by
  `4XX`/`5XX` with the now-identical schema; without that progenitor still emits a
  `400u16..=499u16` arm before `404u16` (`unreachable pattern` warnings). The snapshots in
  `openapi/` are not changed; a user has to repeat this step.
- The generated crates and progenitor-client use reqwest with `default-features = false`
  (no TLS): over `https://` they fail with `invalid URL, scheme is not http`. The example
  adds a plain `reqwest = "0.13.5"` line, which turns on reqwest's defaults (rustls with
  the platform verifier; on Linux it reads `SSL_CERT_FILE`). No TLS code. On
  macOS/Windows the verifier asks the OS and ignores `SSL_CERT_FILE` (documented, not
  tested).

## The platform in one paragraph

A single entrypoint proxy fronts several upstream APIs, here `echo-alpha`
(`GET /info`, `POST /echo`) and `echo-beta` (`GET /info`, `POST /reverse`,
`POST /transform`). On **one port** it serves HTTPS (ALPN `h2` or `http/1.1`), h2c and
cleartext HTTP/1.1. Each API's own OpenAPI 3.0.3 document at `/<api>/openapi.json` uses
unprefixed names, declares per-status error responses (one error schema per status,
with the response headers `x-amzn-errortype` and, where a type has a retry hint,
`Retry-After`) plus `4XX`/`5XX` `UnknownError` fallbacks (open schema), and has a
`servers` URL built from the request's `Host`. Error
bodies are `{"code":"<Type>","message":…,<fields>}` with the header
`x-amzn-errortype: <Type>`; `QuotaExceeded` also sends `Retry-After: 1`.

## Running the platform locally

With TLS, from a checkout of the platform repository:

```sh
cargo xtask dev-cert                                  # .i6/tls/{ca.pem,cert.pem,key.pem}
cargo run -q -p echo-alpha
cargo run -q -p echo-beta
cargo run -q -p i6-api-proxy -- --listen 127.0.0.1:8443 --tls-cert .i6/tls/cert.pem --tls-key .i6/tls/key.pem
curl --cacert .i6/tls/ca.pem https://localhost:8443/echo-alpha/openapi.json
```

Then run any example with `SSL_CERT_FILE=.i6/tls/ca.pem` (Node:
`NODE_EXTRA_CA_CERTS=.i6/tls/ca.pem`).
