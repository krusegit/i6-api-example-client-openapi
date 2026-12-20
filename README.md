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
ten [scenarios](#what-every-example-does), prints every answer, checks it and exits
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
    await alpha.Echo.PostAsync(new EchoRequest { Message = "top secret plan" });
}
catch (ForbiddenWord e)   // generated exception class for the 422 response
{
    Console.WriteLine($"HTTP {e.ResponseStatusCode} {e.Code}: word {e.Word}");
}
```

### TypeScript (orval, fetch client): [`node/main.ts`](node/main.ts)

```ts
// orval's fetch clients call `fetch("/echo", …)`; each client factory takes the `fetch` to use.
const fetchAt = (root: string): typeof fetch => (path, init) => fetch(`${root}${String(path)}`, init);
const alpha = echoAlpha.getEchoAlpha(fetchAt(`${base}/echo-alpha`));   // Node's global fetch

const shout = await alpha.echo({ message: "hello i6", repeat: 2, style: echoAlpha.EchoStyle.shout });

// The response is a union with one member per declared status: `status` narrows `data`.
const forbidden = await alpha.echo({ message: "top secret plan" });
if (forbidden.status === 422) console.log(forbidden.data.word);   // data: ForbiddenWord
```

### Python (openapi-python-client): [`python/main.py`](python/main.py)

```python
from echo_alpha import Client as AlphaClient
from echo_alpha.api.default import echo
from echo_alpha.models import EchoRequest, ForbiddenWord

alpha = AlphaClient(base_url=f"{base}/echo-alpha")   # plain httpx2 defaults
with alpha:
    reply = echo.sync_detailed(client=alpha, body=EchoRequest(message="top secret plan"))
    # reply.parsed is decoded per status: 422 -> ForbiddenWord (typed as the union of all bodies)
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
        EchoError::ForbiddenWord(error) => println!("word: {}", error.word),   // one enum for all statuses, see "progenitor"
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
   HTTPS resources now, so any tool can fetch them, and orval (`input.target`),
   openapi-python-client (`--url`) and Kiota (`-d`) can read them by URL directly (tested
   against the live proxy; output identical to the committed clients). progenitor needs
   the extra step described under [progenitor](#progenitor-0171-rust).
2. Copy the example file and add the runtime dependency it names (TypeScript has none).
3. If the proxy uses a private CA (the platform's `cargo xtask dev-cert`), trust it the
   standard way: `SSL_CERT_FILE=ca.pem` (.NET on Linux, Python `httpx2`, Rust `reqwest`
   on Linux) or `NODE_EXTRA_CA_CERTS=ca.pem` (Node). Nothing in the code touches TLS.

Every example takes the base URL as its only argument, else `$I6_BASE_URL`, else
`https://localhost:8443`, and sets each client's base URL to `<base>/<api>`. They exit `0`
when everything matched, `1` on an unexpected answer or an unreachable platform (one-line
`error: …`), and `2` on bad arguments. The idiomatic Rust example panics (`101`) when a
check fails.

**The base URL is always set explicitly.** Each document's `servers` URL is built from the
`Host` it was fetched with. The snapshots say `https://localhost:8443/<api>` (the default
address) because `tools/` sends `Host: localhost:8443` whatever port it fetches from (see
[Snapshots](#snapshots-and-the-servers-url)). Kiota bakes it in as the fallback base URL;
the other generators ignore it.

## What every example does

| # | Call | Checked |
|---|---|---|
| 1 | echo-alpha `echo` `{message: "hello i6 ", repeat: 3}` (no `style`) | `hello i6 hello i6 hello i6 `, `repeated` 3, `style` `plain` |
| 2 | `echo` with `style: shout` (generated enum) | `HELLO I6HELLO I6`, `style` `shout` |
| 3 | echo-beta `transform` `"hello world"` with the union steps `case(title)`, `replace(World→There)`, `reverse`, `truncate(5)` | result `erehT`; each applied step (index, kind, output) printed; `stats` map `chars_in 11, chars_out 5, steps 4` |
| 4 | `echo` `"top secret plan"` | 422 `ForbiddenWord`, `word` = `secret` |
| 5 | `echo` `"trigger:quota"` | 429 `QuotaExceeded`, `retry_after_ms` = 1000, header `Retry-After` = `1` |
| 6 🆕 | `echo` with `repeat: 0` | 400 `ValidationError`, `field` = `repeat`, `reason` `must be at least 1, got 0` |
| 7 🆕 | `transform` with 17 `reverse` steps | 400 `ValidationError`, `field` = `steps` (was `TooManySteps`) |
| 8 🆕 | `transform` with `replace.from = ""` | 400 `ValidationError`, `field` = `steps[0].replace.from` (was 422 `EmptyPattern`) |
| 9 🆕 | `transform` `"a"`×200 with `reverse`, `replace(a→b×64)` | 422 `ResultTooLarge`, `step_index` 1, `max_chars` 10000 |
| 10 🆕 | `info` through a client whose base URL yields the path `/echo-alpha//info` | 400 `ValidationError` (`empty path segment`) on an operation that declares no 400, so it arrives as the `4XX` fallback `UnknownError` (`code` `ValidationError`) |

Then `all checks passed against <base>`. 🆕 Every example now checks the `x-amzn-errortype`
header against the body's `code` for every error (also for the `UnknownError`), and the
429's `Retry-After: 1`.

Where a client differs:

- **Rust** can't send #6 or #8: `repeat` is a `NonZeroU32` (`minimum: 1`), and
  `replace.from` a `minLength`-checked newtype. #6 uses the server-side rule instead
  (`"x"`×1001, `repeat: 100` → 400 at `repeat`, `the output would be 100100 characters; at
  most 100000 are allowed`), #8 checks the local refusal (`"".parse::<ReplaceFrom>()` →
  `shorter than 1 characters`). The other three send both and get the server's 400.
- **#10** needs a different base URL per HTTP stack, because each joins and normalises
  paths its own way: `<base>/echo-alpha/` (Node `fetch` wrapper, Rust `reqwest`),
  `<base>/echo-alpha//` (httpx2 drops the leading `/` of `/info`), `<base>//echo-alpha`
  (Kiota trims a trailing `/` from `BaseUrl`). Each proxy request is the same
  `/echo-alpha//info`.

| Example | Lines | `https://` | `http://` | platform down |
|---|---|---|---|---|
| `dotnet/example/Program.cs` | 240 | exit 0 | exit 0 | exit 1, `error: cannot reach the i6 proxy at … (Connection refused …)` |
| `node/main.ts` | 198 | exit 0 | exit 0 | exit 1, `error: cannot reach …: ECONNREFUSED` |
| `python/main.py` | 248 | exit 0 | exit 0 | exit 1, `error: cannot reach the i6 proxy at …: ConnectError: [Errno 111] Connection refused` |
| `rust/idiomatic/src/main.rs` | 282 | exit 0 | exit 0 | exit 1, `Error: Communication Error: error sending request for url (…)` |
| `rust/functional/src/main.rs` | 294 | exit 0 | exit 0 | exit 1, `error: echo (plain): cannot reach the platform: … Connection refused (os error 111)` |

Without the CA in the environment every example fails the TLS handshake with exit 1
(`PartialChain`, `CERTIFICATE_VERIFY_FAILED`, `unable to verify the first certificate`,
`UnknownIssuer`). Node's `fetch` refuses some ports outright (port 9 gives `bad port`),
so test "down" with a closed unprivileged port.

## Layout

```
openapi/echo-alpha.openapi.json   snapshot of <proxy>/echo-alpha/openapi.json (pretty-printed, content as served to Host localhost:8443)
openapi/echo-beta.openapi.json    snapshot of <proxy>/echo-beta/openapi.json
dotnet/    example/ (Program.cs + .csproj), client/ (Kiota output: EchoAlpha, EchoBeta)
node/      main.ts, generated/echo-alpha.ts, generated/echo-beta.ts (orval output), package.json, tsconfig.json
python/    main.py, generated/echo-alpha-client (echo_alpha), generated/echo-beta-client (echo_beta)
rust/      idiomatic/, functional/ (Cargo.toml + src/main.rs each), echo-alpha-client/, echo-beta-client/
tools/     fetch-spec and generate tooling, one subdirectory per language (see tools/README.md)
```

The language directories hold only what a user would keep in their own repository: the
manifest, the lockfile, the one example file, the generated clients and a README. The
repository's own tooling lives in [`tools/`](tools/README.md).

### Snapshots and the `servers` URL

The proxy writes the authority of the request (`Host`, or HTTP/2 `:authority`) into each
document's `servers` URL. Until now the snapshots therefore said wherever the proxy
happened to run (`https://localhost:38444/<api>`), and every fetch from another port was
a diff in the snapshot, in Kiota's baked-in base URL and in `kiota-lock.json`.

All four fetch tools now send `Host: localhost:8443` (`--authority HOST:PORT` to change
it) while connecting to `--proxy`. The proxy itself then renders `servers` as
`https://localhost:8443/<api>`, the documented default address, so a fetch from any local
port gives the same bytes. Nothing in a served document is rewritten afterwards; the
snapshot is exactly what the proxy serves to a client that names `localhost:8443`. The
scheme still comes from the connection, so fetch over `https://` (a fetch over `http://`
gives `http://localhost:8443/<api>`). How each tool sets it:

- Python (`httpx2`) and .NET (`HttpRequestMessage.Headers.Host`): a `Host` header, default
  client otherwise. .NET would also use it as `:authority` over HTTP/2.
- Node: the global `fetch` (undici) silently drops a `host` header (the snapshot still said
  `38444`), so `fetch-spec.ts` uses `node:https`/`node:http` `get` with `headers.host`.
- Rust: over HTTP/2 reqwest sends `:authority` from the URL and the extra `host` header is
  ignored by the proxy, so `fetch-spec` uses `ClientBuilder::http1_only()` plus the header.

All four write byte-identical snapshots from `https://localhost:38444` (checked).


## Generators

Every generator is version-pinned, runs against the committed snapshots and is
deterministic: running it twice leaves no diff. **Generated code is committed** and never
edited by hand. 🆕 This round TypeScript moved from openapi-typescript + openapi-fetch to
**orval** (see [why](#why-orval-for-typescript)); the other three are unchanged
(progenitor 0.17.1 is still the latest release).

| Client | Generator (pinned) | Runtime | HTTP stack (defaults) |
|---|---|---|---|
| `dotnet/` | Microsoft Kiota 1.40.0 (local `dotnet tool`) | `Microsoft.Kiota.Bundle` 2.2.0 | `KiotaClientFactory` `HttpClient`: HTTP/2 via ALPN, else HTTP/1.1 |
| 🆕 `node/` | orval 8.54.0, `client: "fetch"`, `mode: "single"`, `httpClientInjection: "factory"` ([`tools/node/orval.config.ts`](tools/node/orval.config.ts)) | none: the generated code calls the global `fetch` | Node 24 global `fetch` (undici) |
| `python/` | openapi-python-client 0.30.0 (+ ruff 0.17.8 post-hook) | httpx2 2.18.1 | `httpx2.Client` (HTTP/1.1; no `h2` installed) |
| `rust/` | progenitor 0.17.1 as a library + prettyplease 0.3.0, after an error-merging step (below) | reqwest 0.13.5, progenitor-client | reqwest default features: rustls + `rustls-platform-verifier`, HTTP/2 via ALPN |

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
`httpClientInjection: "factory"` wraps each document's operations in
`get<Title>(fetchFn = fetch)`; it injects a `fetch`, not a base URL, and orval's
documented base-URL options (`output.baseUrl`) are per generated file, so the example
passes a one-line `fetch` that prefixes `<base>/<api>` to the generated path.

## Findings

What each generator makes of the documents, checked against the generated code and the
live platform (proxy and echo APIs at i6-api `348403c`). 🆕 marks a row that changed with
this round: **one error type per (operation, status)**, so every per-status error
response is a single `$ref` (no `oneOf` + discriminator any more); `BadRequest` folded
into `ValidationError {field, reason}`; the fallback renamed `ApiError` → `UnknownError`
and opened (`additionalProperties: true`); and orval replacing openapi-typescript. The
documents are used exactly as served; the only input change anywhere is the progenitor
error-merging step, which runs in memory and is documented below. The language READMEs
have the exact generator output.

Common to all four:

- 🆕 **One schema per status types every error in every generator.** Kiota now generates
  an exception class for every status (400 `ValidationError`, 422 `ForbiddenWord` /
  `ResultTooLarge`) and no longer warns `Could not create error type`; openapi-python-client
  decodes each status to exactly one class; orval types `data` per status; progenitor
  still needs one type per *operation* (merge step, below).
- 🆕 **The open `UnknownError` keeps unknown errors decodable.** An undeclared 400 on
  `info` (scenario 10) arrives as `UnknownError {code: "ValidationError", …}` everywhere.
  The extra members (`field`, `reason`) are kept by Kiota (`AdditionalData`),
  openapi-python-client (`additional_properties`) and orval (`[key: string]: unknown`), and
  dropped (ignored) by progenitor.
- **The error headers are declared, and no generator models them.** Every per-status
  error response declares `x-amzn-errortype` (`required`, 🆕 a one-value `enum`;
  `4XX`/`5XX`: plain optional string), the 429 a required `Retry-After` (integer ≥ 1) and
  every 503 an optional one.

  | Generator | `x-amzn-errortype` | `Retry-After` | Built-in retry |
  |---|---|---|---|
  | Kiota 1.40.0 | not modeled (raw `ResponseHeaders`) | not modeled (raw) | `RetryHandler` honours it: 4 requests over ~3.1 s, then `AggregateException` of untyped `ApiException`s, losing `QuotaExceeded` |
  | 🆕 orval 8.54.0 (fetch) | not modeled (every response member has `headers: Headers`, `get` → `string \| null`) | not modeled (`get("retry-after")` → `"1"`) | none |
  | openapi-python-client 0.30.0 | ignored (raw `Response.headers`) | ignored | none |
  | progenitor 0.17.1 | ignored (raw `ResponseValue::headers()`) | ignored | none |

  So every example reads both headers from the raw response. The header always equals
  the body's `code`.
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
| `Transform` union (oneOf, no discriminator, externally tagged) | ⚠️ write-only | `Transform : IComposedTypeWrapper` with `TransformMember1..4`; warning `The schema Transform is a polymorphic type but does not define a discriminator. This will result in serialization errors.` (now the only warning). Requests serialize correctly (`{"case":{"style":"title"}}`), but `AppliedStep.Step` comes back with all four members `null` |
| `stats` map (`additionalProperties: integer`) | ⚠️ untyped | empty class `TransformResponse_stats : IAdditionalDataHolder`; values are boxed `decimal` in `AdditionalData` |
| 🆕 Error statuses (one schema each) | ✅ (was ❌ at 400/422) | an exception class per status: 400 `ValidationError {Field, Reason}`, 422 `ForbiddenWord {Word}` / `ResultTooLarge {StepIndex, MaxChars}`, 429 `QuotaExceeded {RetryAfterMs}`, 404/413/415/5xx; `Exception.Message` = server message; no `Could not create error type` warnings any more |
| 🆕 `UnknownError` fallback | ✅ | `{ "XXX", UnknownError.CreateFromDiscriminatorValue }`; open, so it is an `IAdditionalDataHolder`: the undeclared 400 gives `Code == "ValidationError"`, `AdditionalData {field: "", reason: "empty path segment"}` |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, not modeled | no response-header models; raw `ApiException.ResponseHeaders` |
| retryable | ⚠️ ignored, and still lossy | after the retries it throws `AggregateException: Too many retries performed…` of four untyped `ApiException`s (429) |
| Unsigned ranges | ❌ | `long?` / `int?`; `minimum`/`minLength` unchecked (`Repeat = 0`, `From = ""` reach the server) |

**Worked around:** 🆕 the `BodyInspectionHandlerOption` + untyped parse-node reading of
400/422 bodies is **removed**; the example catches the generated classes. Still needed:
`RetryHandlerOption { MaxRetry = 0 }` on the 429 call (the demo trigger always answers
429, and only a single attempt yields the typed `QuotaExceeded`), and printing applied
steps from the `StepKind` enum, because the echoed `step` can't be decoded.

### 🆕 orval 8.54.0, fetch client (Node)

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
| Other | | operations by `operationId` (`alpha.echo(body)`); client factory named after the document title (`getEchoAlpha`); orval's `HTTPStatusCode4xx`/`5xx` lists omit some codes (e.g. `status === 425` is TS2367) |

**Worked around:** the per-client base URL is a one-line `fetch` wrapper passed to the
generated factory (see [why orval](#why-orval-for-typescript)). The old `code` + `in`
narrowing is gone. `orval.config.ts` is a plain object, because importing orval's
`defineConfig` types fails `tools/node`'s `skipLibCheck: false` (its `.d.mts` imports
optional peers).

### openapi-python-client 0.30.0 (Python)

| Feature | Result | Evidence |
|---|---|---|
| `style` enum | ✅ | `class EchoStyle(StrEnum)`; field `style: EchoStyle \| Unset = EchoStyle.PLAIN` |
| Defaults | ⚠️ always sent | `EchoRequest(message="x").to_dict()` → `{'message': 'x', 'repeat': 1, 'style': 'plain'}` |
| `Transform` union | ⚠️ anonymous | members are `TransformType0..3` (reverse, case, replace, truncate), no `Transform` alias; decoding tries each `from_dict` in order (correct here); `applied[].step` compares equal to the sent step |
| `stats` map | ✅ | `TransformResponseStats.additional_properties: dict[str, int]` |
| 🆕 Error responses | ✅ one class per status | `_parse_response`: 400 → `ValidationError`, 422 → `ForbiddenWord` (echo) / `ResultTooLarge` (transform), 429 → `QuotaExceeded`, other 4xx/5xx → `UnknownError`; no trial decoding. `parsed` is still statically the union of all bodies, so `isinstance` narrows it |
| 🆕 `UnknownError` fallback (open) | ✅ extras kept | `additional_properties == {"field": "", "reason": "empty path segment"}` |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, ignored | readable on `Response.headers` (`"1"`) |
| retryable | ❌ ignored | docstring text only; no retry |
| Unsigned ranges | ❌ | `int`, no checks |
| Other | | `echo_alpha.api.default.echo`; renamed field `Replace.from_` (🆕 `TooManySteps.max_` gone with its type) |

**Worked around:** nothing generated by hand. The example's `expect()` helper narrows
`parsed` with `isinstance` and takes a small structural `Protocol` (each package has its
own `types.Response`).

### progenitor 0.17.1 (Rust)

| Feature | Result | Evidence |
|---|---|---|
| 🆕 Per-status error schemas | ❌ still panics as served | re-checked on the one-`$ref`-per-status documents: `progenitor-impl-0.17.1/src/method.rs:1202:9: assertion failed: response_types.len() <= 1`; one error type per **operation** only, so the merge step is still needed |
| … after the merge step | ✅ typed | `Result<ResponseValue<types::EchoResponse>, Error<types::EchoError>>`; `EchoError` is an untagged enum `ValidationError(..) \| NotFound(..) \| … \| ForbiddenWord(..) \| QuotaExceeded(..) \| … \| UnknownError(..)`; the type doesn't say which status carries which error (`response.status()` does) |
| 🆕 `UnknownError` fallback (open) | ⚠️ must be last; extras dropped | no `deny_unknown_fields` any more, so it matches **any** error body; the merge step puts it last. Undeclared 400 → `InfoError::UnknownError { code: "ValidationError", .. }`, `field`/`reason` ignored |
| `style` enum | ✅ | `enum EchoStyle { Plain, Shout, Whisper }` with `Display`/`FromStr` |
| Defaults | ⚠️ must be written | `repeat: NonZeroU32`, `style: EchoStyle` are not `Option`; no builder or `Default` |
| `Transform` union | ✅ best of the four | externally tagged `enum Transform { Reverse(Reverse), Case(Case), Replace(Replace), Truncate(Truncate) }`; decodes `applied[].step`; no `PartialEq` |
| `stats` map | ✅ | `HashMap<String, i64>` |
| 🆕 `minLength` / `minimum` | ✅ enforced client-side | `"".parse::<ReplaceFrom>()` → `Err("shorter than 1 characters")`; `repeat: 0` unrepresentable (`NonZeroU32`); so scenarios #6/#8 differ (above) |
| `x-amzn-errortype` / `Retry-After` | ⚠️ declared, ignored | `response.headers().get(…)` |
| retryable | ❌ ignored | doc comment text only; no retry |
| Unsigned ranges | ⚠️ | `int64` + `minimum: 0` → `i64`; `maximum`/`maxItems` not checked |
| Other | | every request sends `api-version: 0.1.0`; `CommunicationError`'s message drops the cause |

**Worked around:**
- [`tools/rust/src/merge_errors.rs`](tools/rust/src/merge_errors.rs) does what
  progenitor's own TODO at that assertion describes, on the document instead of in the
  generator: per operation it adds `<OperationId>Error = oneOf[...]` of its error schemas
  (🆕 single-code schemas first in document order, `4XX`/`5XX` `UnknownError` last,
  duplicates dropped; the nested-`oneOf` flattening is gone, there is nothing to flatten)
  and points every error response at it. It also drops status codes already covered by
  `4XX`/`5XX` with the now-identical schema; without that progenitor still emits a
  `400u16..=499u16` arm before `404u16` (`unreachable pattern` warnings). The snapshots in
  `openapi/` are not changed; a user has to repeat this step.
- The generated crates and progenitor-client use reqwest with `default-features = false`
  (no TLS): over `https://` they fail with `invalid URL, scheme is not http`. The examples
  add a plain `reqwest = "0.13.5"` line, which turns on reqwest's defaults (rustls with
  the platform verifier; on Linux it reads `SSL_CERT_FILE`). No TLS code. On
  macOS/Windows the verifier asks the OS and ignores `SSL_CERT_FILE` (documented, not
  tested).

### Changed in this round (one error type per status, platform `348403c`)

- **Kiota is fully typed for errors.** Classes at 400/422 appear; the
  `BodyInspectionHandlerOption` workaround is removed. `MaxRetry = 0` on the 429 stays.
- **TypeScript uses orval**: errors narrowed by `status` alone, no runtime dependency;
  openapi-typescript and openapi-fetch are removed.
- **openapi-python-client** decodes one class per status (no `ForbiddenWord |
  OutputTooLarge`), and keeps `UnknownError`'s extra members.
- **progenitor still needs the merge step** (one error type per operation); the step got
  simpler (no flattening) and now orders the open `UnknownError` last.
- **New scenarios**: `ValidationError` replaces `TooManySteps`/`EmptyPattern` (and the
  `repeat: 101` case), plus `ResultTooLarge` and the `UnknownError` fallback.
- Still needed everywhere: reading `x-amzn-errortype`/`Retry-After` from the raw response.

### Previous round (declared error headers, platform `c0defc9`)

- Snapshots became stable (fetched with `Host: localhost:8443`).
- Kiota's `RetryHandler` started honouring `Retry-After` (~3.5 s instead of ~21 s), still
  losing the typed `QuotaExceeded`.
- No workaround could be removed; the examples gained the `Retry-After` check.

Before that: h2c settings were removed from every example and tool, generators learned to
fetch the documents by URL over HTTPS, and typed errors with fields replaced the flat
`{code, message}`.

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
