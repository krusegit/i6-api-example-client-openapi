# i6 API: example clients built from the OpenAPI documents

This repository shows what working with the i6 API platform looks like in a language that
has **no SDK**, only the **OpenAPI documents** the platform serves. Each API behind the
proxy publishes its own document at `GET <proxy>/<api>/openapi.json`. Every language
here generates one client per API from those documents with a mainstream generator. Its
whole example is **one file** that you can copy into your own project.

| Tier | Languages | What the platform ships |
|---|---|---|
| First | Rust | A typed SDK crate (`i6-api-sdk-client`) plus an example app |
| Second | .NET, Node/TypeScript, Python, and Rust without the SDK | The OpenAPI documents only |

## What using the platform looks like

Each snippet is the core of that language's single example file. The full file runs all
eight [scenarios](#what-every-example-does), prints every answer, checks it and exits
non-zero on anything unexpected. **No example configures HTTP or TLS**: each uses its
language's standard HTTP stack with default settings, over `https://` (HTTP/2 or HTTP/1.1
via ALPN) or `http://` (HTTP/1.1).

### C# (Kiota): [`dotnet/example/Program.cs`](dotnet/example/Program.cs)

```csharp
using var adapter = new DefaultRequestAdapter(new AnonymousAuthenticationProvider()) { BaseUrl = $"{root}/echo-alpha" };
var alpha = new EchoAlphaClient(adapter);
var shout = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6", Repeat = 2, Style = EchoStyle.Shout });

try
{
    await alpha.Echo.PostAsync(new EchoRequest { Message = "trigger:quota" },
        c => c.Options.Add(new RetryHandlerOption { MaxRetry = 0 }));   // else Kiota retries 429 itself
}
catch (QuotaExceeded e)   // generated exception class for the 429 response
{
    Console.WriteLine($"HTTP {e.ResponseStatusCode} {e.Code}: retry_after_ms {e.RetryAfterMs}");
}
```

### TypeScript (openapi-typescript + openapi-fetch): [`node/main.ts`](node/main.ts)

```ts
const beta = createClient<echoBeta.paths>({ baseUrl: `${base}/echo-beta` });   // Node's global fetch
const steps: echoBeta.Transform[] = [
  { case: { style: "title" } }, { replace: { from: "World", to: "There" } }, { reverse: {} }, { truncate: { max_chars: 5 } },
];
const { data, error, response } = await beta.POST("/transform", { body: { text: "hello world", steps } });

// `error` is the union of every error body of the operation; `code` plus the variant's own field narrows it.
if (error && error.code === "EmptyPattern" && "step_index" in error) console.log(error.step_index);
```

### Python (openapi-python-client): [`python/main.py`](python/main.py)

```python
from echo_alpha import Client as AlphaClient
from echo_alpha.api.default import echo
from echo_alpha.models import EchoRequest, ForbiddenWord

alpha = AlphaClient(base_url=f"{base}/echo-alpha")   # plain httpx2 defaults
with alpha:
    reply = echo.sync_detailed(client=alpha, body=EchoRequest(message="top secret plan"))
    # reply.parsed is decoded per status: 422 -> ForbiddenWord | OutputTooLarge
    if reply.status_code == 422 and isinstance(reply.parsed, ForbiddenWord):
        print(reply.parsed.word)
```

### Rust (progenitor): [`rust/idiomatic/src/main.rs`](rust/idiomatic/src/main.rs)

```rust
let alpha = echo_alpha::Client::new(&format!("{base}/echo-alpha"))?;   // reqwest defaults (rustls)
let request = EchoRequest {
    message: "top secret plan".parse()?,       // length-checked newtype (maxLength)
    repeat: NonZeroU32::new(1).unwrap(),       // no builder, no Option: defaults are written out
    style: EchoStyle::Plain,
};
match alpha.echo(&request).await {
    Err(echo_alpha::Error::ErrorResponse(response)) => match response.into_inner() {
        EchoError::ForbiddenWord(error) => println!("word: {}", error.word),   // see "progenitor" below
        other => panic!("expected ForbiddenWord, got {other:?}"),
    },
    other => panic!("expected HTTP 422, got {other:?}"),
}
```

[`rust/functional/src/main.rs`](rust/functional/src/main.rs) does the same in a strictly
functional style: a table of scenarios, pure observation functions with exhaustive
`match`es on the generated types, a thin async shell, clippy pedantic plus no-panic lints.
See [`rust/README.md`](rust/README.md).

## Using an example in your own project

Each language README starts with a "use it in your own project" section. The steps are
the same in every language:

1. Generate a client per API from `<proxy>/<api>/openapi.json`. The documents are plain
   HTTPS resources now, so any tool can fetch them, and openapi-typescript,
   openapi-python-client (`--url`) and Kiota (`-d`) can read them by URL directly (tested
   against the live proxy; output identical to the committed clients). progenitor needs
   the extra step described under [progenitor](#progenitor-0171-rust).
2. Copy the example file and add the runtime dependency it names.
3. If the proxy uses a private CA (the platform's `cargo xtask dev-cert`), trust it the
   standard way: `SSL_CERT_FILE=ca.pem` (.NET on Linux, Python `httpx2`, Rust `reqwest`
   on Linux) or `NODE_EXTRA_CA_CERTS=ca.pem` (Node). Nothing in the code touches TLS.

Every example takes the base URL as its only argument, else `$I6_BASE_URL`, else
`https://localhost:8443`, and sets each client's base URL to `<base>/<api>`. They exit `0`
when everything matched, `1` on an unexpected answer or an unreachable platform (one-line
`error: …`), and `2` on bad arguments. The idiomatic Rust example panics (`101`) when a
check fails.

**The base URL is always set explicitly.** Each document's `servers` URL is built from the
`Host` it was fetched with (`https://localhost:38444/<api>` in the snapshots). Kiota bakes
it in as the fallback base URL; the other generators ignore it.

## What every example does

| # | Call | Checked |
|---|---|---|
| 1 | echo-alpha `echo` `{message: "hello i6 ", repeat: 3}` (no `style`) | `hello i6 hello i6 hello i6 `, `repeated` 3, `style` `plain` |
| 2 | `echo` with `style: shout` (generated enum) | `HELLO I6HELLO I6`, `style` `shout` |
| 3 | echo-beta `transform` `"hello world"` with the union steps `case(title)`, `replace(World→There)`, `reverse`, `truncate(5)` | result `erehT`; each applied step (index, kind, output) printed; `stats` map `chars_in 11, chars_out 5, steps 4` |
| 4 | `echo` `"top secret plan"` | 422 `ForbiddenWord`, `word` = `secret` |
| 5 | `echo` `"trigger:quota"` | 429 `QuotaExceeded`, `retry_after_ms` = 1000 |
| 6 | `echo` with `repeat: 101` | 400 `ValidationError`, `field` = `repeat`, `reason` printed |
| 7 | `transform` with 17 `reverse` steps | 400 `TooManySteps`, `max` = 16 |
| 8 | `transform` with `replace.from = ""` | 422 `EmptyPattern`, `step_index` = 0 |

Then `all checks passed against <base>`. Every example also prints the `x-amzn-errortype`
header of each error.

| Example | Lines | `https://` | `http://` | platform down |
|---|---|---|---|---|
| `dotnet/example/Program.cs` | 215 | exit 0 | exit 0 | exit 1, `error: cannot reach the i6 proxy at … (Connection refused …)` |
| `node/main.ts` | 177 | exit 0 | exit 0 | exit 1, `error: cannot reach …: ECONNREFUSED` |
| `python/main.py` | 209 | exit 0 | exit 0 | exit 1, `error: cannot reach the i6 proxy at …: ConnectError: [Errno 111] Connection refused` |
| `rust/idiomatic/src/main.rs` | 235 | exit 0 | exit 0 | exit 1, `Error: Communication Error: error sending request for url (…)` |
| `rust/functional/src/main.rs` | 295 | exit 0 | exit 0 | exit 1, `error: echo (plain): cannot reach the platform: … Connection refused (os error 111)` |

Without the CA in the environment every example fails the TLS handshake with exit 1
(`PartialChain`, `CERTIFICATE_VERIFY_FAILED`, `unable to verify the first certificate`,
`UnknownIssuer`). Node's `fetch` refuses some ports outright (port 9 gives `bad port`),
so test "down" with a closed unprivileged port.

## Layout

```
openapi/echo-alpha.openapi.json   snapshot of <proxy>/echo-alpha/openapi.json (pretty-printed, content as served)
openapi/echo-beta.openapi.json    snapshot of <proxy>/echo-beta/openapi.json
dotnet/    example/ (Program.cs + .csproj), client/ (Kiota output: EchoAlpha, EchoBeta)
node/      main.ts, generated/echo-alpha.ts, generated/echo-beta.ts, package.json, tsconfig.json
python/    main.py, generated/echo-alpha-client (echo_alpha), generated/echo-beta-client (echo_beta)
rust/      idiomatic/, functional/ (Cargo.toml + src/main.rs each), echo-alpha-client/, echo-beta-client/
tools/     fetch-spec and generate tooling, one subdirectory per language (see tools/README.md)
```

The language directories hold only what a user would keep in their own repository: the
manifest, the lockfile, the one example file, the generated clients and a README. The
repository's own tooling lives in [`tools/`](tools/README.md).


## Generators

Every generator is version-pinned (none was bumped for this round; progenitor 0.17.1 is
still the latest release), runs against the committed snapshots and is deterministic:
running it twice leaves no diff. **Generated code is committed** and never edited by hand.

| Client | Generator (pinned) | Runtime | HTTP stack (defaults) |
|---|---|---|---|
| `dotnet/` | Microsoft Kiota 1.40.0 (local `dotnet tool`) | `Microsoft.Kiota.Bundle` 2.2.0 | `KiotaClientFactory` `HttpClient`: HTTP/2 via ALPN, else HTTP/1.1 |
| `node/` | openapi-typescript 7.13.0 (`--root-types --root-types-no-schema-prefix --default-non-nullable false`) | openapi-fetch 0.17.0 | Node 24 global `fetch` (undici) |
| `python/` | openapi-python-client 0.30.0 (+ ruff 0.17.8 post-hook) | httpx2 2.18.1 | `httpx2.Client` (HTTP/1.1; no `h2` installed) |
| `rust/` | progenitor 0.17.1 as a library + prettyplease 0.3.0, after an error-merging step (below) | reqwest 0.13.5, progenitor-client | reqwest default features: rustls + `rustls-platform-verifier`, HTTP/2 via ALPN |

## Findings

What each generator makes of the new API features, checked against the generated code
and the live platform. The documents are used exactly as served; the only input change
anywhere is the progenitor error-merging step, which runs in memory and is documented
below. The language READMEs have the exact generator output.

Common to all four:

- **`x-amzn-errortype` is not in the documents.** No response declares a `headers`
  entry, so no generator models it. Every example reads it from the raw response
  (`ResponseHeaders`, `response.headers.get`, `reply.headers`, `response.headers()`); it
  always equals the body's `code`.
- **`retryable` (`x-i6-error: {status, retryable}`) is ignored by all four.** It survives
  only as prose in the operation description ("`QuotaExceeded` (429, retryable)").
- **The `discriminator` on `code` is ignored by all four.** The error unions still decode
  to the right type because every error schema has a one-value `code` enum and
  `additionalProperties: false`, so only one member matches.
- **Unsigned ranges are not used.** `int64` + `minimum: 0` (+ `maximum: 4294967295`) is
  `long?` / `number` / `int` / `i64`; `x-i6-format: uint32|uint64` is ignored. No
  client checks `maximum` (`repeat: 101` reaches the server everywhere).
- **Shared schemas are generated once per API** (`ApiError`, `ValidationError`,
  `InfoResponse`, …), so a program using both APIs needs aliases or separate variables.

### Kiota 1.40.0 (.NET)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum (`allOf` + `$ref`, default) | ✅ | `public EchoStyle? Style`, `enum EchoStyle { Plain, Shout, Whisper }` |
| Defaults | ⚠️ always sent | constructor sets `Repeat = 1; Style = EchoStyle.Plain;` → body `{"message":"m","repeat":1,"style":"plain"}`; every property nullable |
| `Transform` union (oneOf, no discriminator, externally tagged) | ⚠️ write-only | `Transform : IComposedTypeWrapper` with `TransformMember1..4`; warning `The schema Transform is a polymorphic type but does not define a discriminator. This will result in serialization errors.` Requests serialize correctly (`{"case":{"style":"title"}}`), but `AppliedStep.Step` comes back with all four members `null` |
| `stats` map (`additionalProperties: integer`) | ⚠️ untyped | empty class `TransformResponse_stats : IAdditionalDataHolder`; values are boxed `decimal` in `AdditionalData` |
| Single-schema error statuses (404, 413, 415, 429, 5xx) | ✅ | status-specific exception classes, e.g. `QuotaExceeded : ApiException` with `long? RetryAfterMs`; `Exception.Message` = server message |
| `oneOf` + discriminator error statuses (400, 422) | ❌ | `.kiota.log`: `Could not create error type for 422 in echo` (and 400 in echo/transform/reverse, 422 in transform). No `ForbiddenWord`, `ValidationError`, `TooManySteps`, `EmptyPattern` … classes at all; these fall back to the `4XX` `ApiError {Code, Message}`, fields lost |
| `x-amzn-errortype` | ⚠️ undeclared | readable via `ApiException.ResponseHeaders` |
| retryable | ⚠️ ignored, and worse | the default `RetryHandler` retries 429/503/504 itself (3 times, ~21 s here, no `Retry-After` header is sent) and then throws `AggregateException` of untyped `ApiException`s, losing `QuotaExceeded` |
| Unsigned ranges | ❌ | `long?` / `int?`, no checks |

**Worked around:** 400/422 fields are read from the body Kiota keeps when asked
(`BodyInspectionHandlerOption { InspectResponseBody = true }`) with Kiota's own JSON parse
node (`GetChildNode("word")?.GetStringValue()`), untyped. The 429 call sets
`RetryHandlerOption { MaxRetry = 0 }`. Applied steps are printed from the `StepKind`
enum, because the echoed `step` can't be decoded.

### openapi-typescript 7.13.0 + openapi-fetch 0.17.0 (Node)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum | ✅ | `EchoStyle: "plain" \| "shout" \| "whisper"`; `"loud"` is TS2322; no runtime list of values |
| Defaults | ✅ with `--default-non-nullable false` | `repeat?`, `style?` optional and not sent; without the flag: `TS2741: Property 'style' is missing` |
| `Transform` union | ✅ mostly | `{ reverse: Reverse } \| { case: Case } \| { replace: Replace } \| { truncate: Truncate }`, narrowed with `"case" in step`; `{ reverse: {}, case: {…} }` still type-checks ("exactly one key" not enforced); `kind` not linked to the key |
| `stats` map | ✅ | `{ [key: string]: number }` (`number \| undefined` on access under `noUncheckedIndexedAccess`) |
| Error responses (`oneOf` + discriminator per status) | ⚠️ flattened | `error` is one union of every error body of the operation, not tied to `response.status`; because the `4XX`/`5XX` `ApiError` has `code: string`, `error.code === "ForbiddenWord"` still leaves `ForbiddenWord \| ApiError` (`.word` is TS2339) |
| `x-amzn-errortype` | ⚠️ undeclared | `headers: { [name: string]: unknown }`; read from the `Response` |
| retryable | ❌ ignored | description text only |
| Unsigned ranges | ❌ | `number` (above 2^53 loses precision), only a `Format:` JSDoc line |

**Worked around:** narrowing needs `code` plus an `in` check on the variant's own field
(`error.code === "ForbiddenWord" && "word" in error`); no casts. Network errors are
reported from `err.cause` (an `AggregateError` with an empty message for a refused
connection). The old `node:http2` fetch adapter is gone.

### openapi-python-client 0.30.0 (Python)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum | ✅ | `class EchoStyle(StrEnum)`; field `style: EchoStyle \| Unset = EchoStyle.PLAIN` |
| Defaults | ⚠️ always sent | `EchoRequest(message="x").to_dict()` → `{'message': 'x', 'repeat': 1, 'style': 'plain'}` |
| `Transform` union | ⚠️ anonymous | members are `TransformType0..3` (reverse, case, replace, truncate), no `Transform` alias; decoding tries each `from_dict` in order (correct here, each member needs its own key); round-trips, `applied[].step` compares equal to the sent step |
| `stats` map | ✅ | `TransformResponseStats.additional_properties: dict[str, int]` |
| Error responses | ✅ per status | `sync_detailed().parsed` is a union decoded by status: 422 → `ForbiddenWord \| OutputTooLarge`, 400 → `BadRequest \| ValidationError` (+ `TooManySteps`), 429 → `QuotaExceeded`, other 4xx/5xx → `ApiError`; errors are returned, not raised |
| `x-amzn-errortype` | ⚠️ undeclared | readable on `Response.headers` |
| retryable | ❌ ignored | docstring text only |
| Unsigned ranges | ❌ | `int`, no checks |
| Other | | no tags → `echo_alpha.api.default.echo` (the old `api.echo_alpha` stutter is gone); renamed fields `Replace.from_`, `TooManySteps.max_` |

**Worked around:** nothing generated by hand. The two packages each have their own
`types.Response`, so the example's `expect()` helper takes a small structural `Protocol`.

### progenitor 0.17.1 (Rust)

| Feature | Result | Evidence |
|---|---|---|
| Per-status error schemas | ❌ panics as served | `progenitor-impl-0.17.1/src/method.rs:1202:9: assertion failed: response_types.len() <= 1` — one error type per operation only, so **no client can be generated from the documents as served** |
| … after the merge step | ✅ typed | `Result<ResponseValue<types::EchoResponse>, Error<types::EchoError>>`; `EchoError` is an untagged enum `ForbiddenWord(..) \| OutputTooLarge(..) \| QuotaExceeded(..) \| ValidationError(..) \| … \| ApiError(..)`; the type no longer says which status carries which error (`response.status()` does) |
| `style` enum | ✅ | `enum EchoStyle { Plain, Shout, Whisper }` with `Display`/`FromStr`; field `pub style: EchoStyle` |
| Defaults | ⚠️ must be written | `repeat: NonZeroU32`, `style: EchoStyle` are not `Option`; `#[serde(default)]` only helps decoding; no builder or `Default` with default settings |
| `Transform` union | ✅ best of the four | externally tagged `enum Transform { Reverse(Reverse), Case(Case), Replace(Replace), Truncate(Truncate) }`; decodes `applied[].step`; no `PartialEq` |
| `stats` map | ✅ | `HashMap<String, i64>` |
| `x-amzn-errortype` | ⚠️ undeclared | `response.headers().get("x-amzn-errortype")` |
| retryable | ❌ ignored | doc comment text only |
| Unsigned ranges | ⚠️ | `int64` + `minimum: 0` + `maximum` → `i64`; only `repeat` (int32, `minimum: 1`) → `NonZeroU32`; `maxLength` → checked newtypes (`.parse()?`); `ReplaceFrom` accepts `""` (no `minLength`) |
| Other | | with the merged document, `4XX` sorts as `400` and its `400..=499` arm shadows the `404`/`422` arms (`unreachable pattern` warnings in the generated crate); every request sends `api-version: 0.1.0`; `CommunicationError`'s message drops the cause (no "Connection refused"/`UnknownIssuer`) |

**Worked around:**
- [`tools/rust/src/merge_errors.rs`](tools/rust/src/merge_errors.rs) does what
  progenitor's own TODO at that assertion describes, on the document instead of in the
  generator: per operation it adds `<OperationId>Error = oneOf[...]` of all its error
  schemas (nested `oneOf`s flattened, duplicates dropped, `ApiError` last) and points
  every error response at it. It also drops status codes already covered by `4XX`/`5XX`
  with the now-identical schema, which removes the `unreachable pattern` warnings. The
  snapshots in `openapi/` are not changed; a user has to repeat this step.
- The generated crates and progenitor-client use reqwest with `default-features = false`
  (no TLS): over `https://` they fail with `client error (Connect): invalid URL, scheme
  is not http`. The examples add a plain `reqwest = "0.13.5"` line, which turns on
  reqwest's defaults (rustls with the platform verifier; on Linux it reads
  `SSL_CERT_FILE`). No TLS code. On macOS/Windows the verifier asks the OS and ignores
  `SSL_CERT_FILE` (documented, not tested).

### Resolved since the last round

- **h2c is gone.** The `HttpVersion.Version20`/`RequestVersionExact` settings, the
  `node:http2` fetch adapter, `httpx_args={"http1": False, "http2": True}` with the
  `httpx2[http2]` extra and reqwest `http2_prior_knowledge()` are all removed, from the
  examples and from `tools/`.
- **Generators can fetch the documents themselves** (by URL over HTTPS with the CA from
  the environment) instead of failing with `505`.
- **No per-API tag**, so openapi-python-client's module path is `api.default`.
- **Typed errors with fields** replace the flat `ApiError {code, message}`: fully typed in
  Python, typed with narrowing in TypeScript, typed in Rust after the merge step, typed
  only for single-schema statuses in Kiota.

## The platform in one paragraph

A single entrypoint proxy fronts several upstream APIs, here `echo-alpha`
(`GET /info`, `POST /echo`) and `echo-beta` (`GET /info`, `POST /reverse`,
`POST /transform`). On **one port** it serves HTTPS (ALPN `h2` or `http/1.1`), h2c and
cleartext HTTP/1.1. Each API's own OpenAPI 3.0.3 document at `/<api>/openapi.json` uses
unprefixed names, declares per-status error responses (`oneOf` + `discriminator` on
`code` where a status has several error types) plus `4XX`/`5XX` `ApiError` fallbacks,
and has a `servers` URL built from the request's `Host`. Error bodies are
`{"code":"<Type>","message":…,<fields>}` with the header `x-amzn-errortype: <Type>`.

To run the platform locally with TLS, from a checkout of the platform repository:

```sh
cargo xtask dev-cert                                  # .i6/tls/{ca.pem,cert.pem,key.pem}
cargo run -q -p echo-alpha
cargo run -q -p echo-beta
cargo run -q -p i6-api-proxy -- --listen 127.0.0.1:8443 --tls-cert .i6/tls/cert.pem --tls-key .i6/tls/key.pem
curl --cacert .i6/tls/ca.pem https://localhost:8443/echo-alpha/openapi.json
```

Then run any example with `SSL_CERT_FILE=.i6/tls/ca.pem` (Node:
`NODE_EXTRA_CA_CERTS=.i6/tls/ca.pem`).
