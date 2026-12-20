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

Each snippet below is the core of that language's single example file. The full file
also prints every answer, checks it, and exits non-zero on anything unexpected.

### C# (Kiota): [`dotnet/example/Program.cs`](dotnet/example/Program.cs)

```csharp
using var http = KiotaClientFactory.Create();
http.DefaultRequestVersion = HttpVersion.Version20;                  // h2c: HTTP/2 only,
http.DefaultVersionPolicy = HttpVersionPolicy.RequestVersionExact;   // no HTTP/1.1 fallback

IRequestAdapter H2cAdapter(string api) =>
    new DefaultRequestAdapter(new AnonymousAuthenticationProvider(), httpClient: http)
    { BaseUrl = new Uri(proxy, api).AbsoluteUri };

var alpha = new EchoAlphaClient(H2cAdapter("echo-alpha"));
var reply = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6 ", Repeat = 3 });

try
{
    await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6 ", Repeat = 0 });
}
catch (ApiError error)   // generated; HTTP 400 {"code","message"}
{
    Console.WriteLine($"HTTP {error.ResponseStatusCode} {error.Code}: {error.MessageEscaped}");
}
```

### TypeScript (openapi-typescript + openapi-fetch): [`node/main.ts`](node/main.ts)

```ts
import createClient from "openapi-fetch";
import type * as echoAlpha from "./generated/echo-alpha.ts";

const session = http2.connect(new URL(proxy).origin);   // h2c, via a small fetch adapter in the file
const alpha = createClient<echoAlpha.paths>({ baseUrl: `${proxy}/echo-alpha`, fetch: h2cFetch(session) });

const echoRequest: echoAlpha.EchoRequest = { message: "hello i6 ", repeat: 3 };
const echoed = ok("echo-alpha echo", await alpha.POST("/echo", { body: echoRequest }));   // ok(): data, else throw

const { data, error, response } = await alpha.POST("/echo", { body: { message: "hello i6 ", repeat: 0 } });
if (error === undefined) throw new Error(`echo with repeat 0: expected an error, got ${JSON.stringify(data)}`);
console.log(`code: ${error.code}\nmessage: ${error.message}`);   // HTTP 400, error is the generated ApiError
```

### Python (openapi-python-client): [`python/main.py`](python/main.py)

```python
from echo_alpha import Client as AlphaClient
from echo_alpha.api.echo_alpha import echo
from echo_alpha.models import ApiError, EchoRequest

H2C = {"http1": False, "http2": True}   # h2c: needs httpx2[http2]

alpha = AlphaClient(base_url=f"{proxy}/echo-alpha", httpx_args=H2C)
with alpha:
    echoed = echo.sync(client=alpha, body=EchoRequest(message="hello i6 ", repeat=3))

    reply = echo.sync_detailed(client=alpha, body=EchoRequest(message="hello i6 ", repeat=0))
    error = reply.parsed   # HTTP 400, decoded as the generated ApiError
    if reply.status_code != 400 or not isinstance(error, ApiError):
        sys.exit(f"error: expected HTTP 400 + ApiError, got {reply.status_code}")
    print(f"code: {error.code}, message: {error.message}")
```

### Rust (progenitor): [`rust/idiomatic/src/main.rs`](rust/idiomatic/src/main.rs)

```rust
let http = reqwest::Client::builder().http2_prior_knowledge().build()?;   // h2c
let alpha = echo_alpha::Client::new_with_client(&format!("{proxy}/echo-alpha"), http.clone());

let request = echo_alpha::types::EchoRequest {
    message: "hello i6 ".parse()?,             // length-checked newtype (maxLength)
    repeat: NonZeroU32::new(3).unwrap(),       // `repeat: 0` can't even be built
};
let echoed = alpha.echo(&request).await?.into_inner();

let request = echo_alpha::types::EchoRequest { message: "hello i6 ".parse()?, repeat: NonZeroU32::new(101).unwrap() };
match alpha.echo(&request).await {
    Err(echo_alpha::Error::ErrorResponse(response)) => {
        let status = response.status();          // 400
        let error = response.into_inner();       // types::ApiError { code, message }
    }
    other => panic!("expected HTTP 400, got {other:?}"),
}
```

[`rust/functional/src/main.rs`](rust/functional/src/main.rs) does the same thing in a strictly
functional style. It has a pure core (a `ProxyUrl` newtype, a reference model, an exhaustive
`match` on the generated `Error`, an `Outcome` enum) and a thin async shell, and it builds
with clippy pedantic plus no-panic lints. See [`rust/README.md`](rust/README.md) for the two
versions side by side.

## Using an example in your own project

Each language README starts with a "use it in your own project" section. The steps are
the same in every language:

1. Download each API's document **over h2c**:
   `curl --http2-prior-knowledge -o echo-alpha.openapi.json http://127.0.0.1:8080/echo-alpha/openapi.json`.
   The generators can't fetch it themselves, because they speak HTTP/1.1 and the proxy
   answers `505`.
2. Generate a client per API with the generator and options listed below.
3. Copy the example file, then add the runtime dependency (and the h2c switch) it names.

`<proxy>` defaults to `$I6_PROXY_URL`, then `http://127.0.0.1:8080`; pass `--proxy URL`
to override. The examples exit `0` when everything matched, `1` on an unexpected answer
or an unreachable proxy (one-line message), and `2` on bad arguments. The idiomatic Rust
example instead panics (`101`) when a check fails.

**The base URL is always set explicitly to `<proxy>/<api>`.** Each per-API document has an
absolute `servers` URL: the proxy address it was served from, `http://127.0.0.1:8080/<api>`
in the snapshots, because they were fetched on the documented default port. That URL only
reflects where the proxy ran when the document was fetched. Kiota bakes it in as the
default (`RequestAdapter.BaseUrl = "http://127.0.0.1:8080/echo-alpha"` when unset), and the
other generators ignore it.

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

Every generator is version-pinned, runs against the committed snapshots (never against a
live server), and is deterministic: running it twice leaves no diff. **Generated code is
committed** and never edited by hand, so any change to the platform's documents shows up
as a reviewable diff.

| Client | Generator (pinned) | Runtime | Notes |
|---|---|---|---|
| `dotnet/` | Microsoft Kiota 1.40.0 (local `dotnet tool`) | `Microsoft.Kiota.Bundle` 2.2.0 | `--class-name EchoAlphaClient --namespace-name I6Example.Client.EchoAlpha` |
| `node/` | openapi-typescript 7.13.0 | openapi-fetch 0.17.0 | `--root-types --root-types-no-schema-prefix --default-non-nullable false` |
| `python/` | openapi-python-client 0.30.0 | httpx2 2.18.1 + h2 | `package_name_override: echo_alpha` / `echo_beta` |
| `rust/` | progenitor 0.17.1 as a library (its documented `build.rs` recipe, run as a tool, prettyplease 0.3.0) | reqwest 0.13.5 | Replaces openapi-generator 7.28.0: no Java and no jar download any more |

## HTTP/2 cleartext (h2c)

The proxy accepts only HTTP/2 with prior knowledge over plain TCP. An HTTP/1.x request
gets `505` with the JSON body
`{"code":"http_version_not_supported","message":"This server only speaks HTTP/2 with prior knowledge (h2c). …"}`.
No ecosystem's default HTTP stack does that, so every example opts in explicitly:

| Client | Default behaviour | What the example does |
|---|---|---|
| .NET | `HttpClient` sends HTTP/1.1 to `http://` URLs | `DefaultRequestVersion = HttpVersion.Version20`, `DefaultVersionPolicy = RequestVersionExact` on the `HttpClient` from `KiotaClientFactory.Create()` |
| Node | Built-in `fetch` (undici) has no h2c prior-knowledge mode | A ~30-line `fetch`-compatible function over one `node:http2` session, passed to `createClient({ baseUrl, fetch })` |
| Python | `httpx2` speaks HTTP/1.1; `http2=True` alone needs TLS/ALPN | `httpx_args={"http1": False, "http2": True}` with the `httpx2[http2]` extra (the generated package doesn't depend on `h2`) |
| Rust | `reqwest` speaks HTTP/1.1 to `http://` URLs | `reqwest::Client::builder().http2_prior_knowledge()` (reqwest `http2` feature, which the generated crates don't enable), passed to `Client::new_with_client` |

## The platform in one paragraph

A single entrypoint proxy (default `http://127.0.0.1:8080`) fronts several upstream APIs.
In this proof of concept they are `echo-alpha` (`GET /echo-alpha/info`,
`POST /echo-alpha/echo`) and `echo-beta` (`GET /echo-beta/info`,
`POST /echo-beta/reverse`). Each API's own OpenAPI 3.0.3 document at
`/<api>/openapi.json` uses unprefixed names (`EchoRequest`, operationIds `echo`/`info`/`reverse`),
declares `200` plus `4XX`/`5XX` with the shared flat error body `ApiError {code, message}`,
and has an absolute `servers` URL `http://<authority>/<api>`. A unified document for all
APIs is still served at `/openapi.json`. It is not used here.

To run the platform locally, start each process from a checkout of the platform
repository, all from the same directory (they share the `.i6/registry` discovery
directory):

```sh
cargo run -q -p echo-alpha
cargo run -q -p echo-beta
cargo run -q -p i6-api-proxy -- --listen 127.0.0.1:8080
```

Check it with `curl --http2-prior-knowledge -sS http://127.0.0.1:8080/echo-alpha/openapi.json`.

## What every example does

1. `echo-alpha` `info`, then `echo` with `message: "hello i6 "`, `repeat: 3`. It checks the
   name, the message repeated three times, and `repeated == 3`.
2. `echo-beta` `info`, then `reverse` with `text: "hello from i6"`,
   `tags: ["example","http2"]` and `uppercase: true`. It checks `6I MORF OLLEH` and that
   the tags come back unchanged.
3. Typed error: `echo` with `repeat: 0` (or `101` in Rust, see below) gets HTTP 400. The
   body is decoded as the generated `ApiError`, and its `code` (`bad_request`) and
   `message` are printed.
4. `all checks passed against <proxy>`. Anything unexpected exits non-zero.

## Findings

These are problems the documents cause for mainstream generators. They are reported here,
not worked around: neither the snapshots nor the generated code is patched. Each language
README has the details and the exact generator output.

### Resolved by the per-API documents and platform round 2

- **One client per API with unprefixed names.** `EchoRequest`, `alpha.Echo.PostAsync`,
  `alpha.echo(&request)`, `echo.sync(...)`, `alpha.POST("/echo")`. The
  `EchoAlphaEchoRequest` / `echo_alpha_echo` stutter is gone.
- **Flat error body.** `{"code","message"}` replaces `{"error":{…}}`:
  - Kiota now promotes the message: `public override string Message { get => MessageEscaped ?? string.Empty; }`, so `Exception.Message` is the server's text. It used to be `Exception of type '…ApiError' was thrown.`
  - Every client reads `error.code` / `error.message` directly.
- **`4XX` + `5XX` instead of `default`.**
  - **progenitor works now.** It used to panic on every operation with
    `assertion failed: response_types.len() <= 1`. It now generates
    `Result<ResponseValue<types::EchoResponse>, Error<types::ApiError>>`, with
    `400u16..=499u16 | 500u16..=599u16 => Error::ErrorResponse`.
  - Kiota maps both to one `"XXX"` entry.
  - openapi-python-client decodes `ApiError` for `400 <= status <= 499` and
    `500 <= status <= 599`, and `raise_on_unexpected_status` works again.
  - openapi-fetch types `error` as `ApiError`.
- **Absolute `servers`.** Kiota's warning on every run (`A servers entry (v3) … was not present
  in the OpenAPI description. The root URL will need to be set manually with the request
  adapter.`) is gone. Kiota now prints only `Generation completed successfully` /
  `Client base url set to http://127.0.0.1:8080/echo-alpha`. The other generators ignore
  `servers`.
- **`int32` for `repeat` (1..100).** Kiota gives `int?` with default 1, progenitor gives
  `NonZeroU32`, and Python and TS give `int`/`number` as before.
- **The JSON `505`.** A client that forgets h2c now gets a typed error instead of a crash:
  - Python: `status 505, parsed ApiError(code='http_version_not_supported', …)`. It used to
    be `json.decoder.JSONDecodeError` inside the generated call.
  - Kiota: `I6Example.Client.EchoAlpha.Models.ApiError: This server only speaks HTTP/2 …`.
  - progenitor: `ErrorResponse 505 … ApiError { code: "http_version_not_supported", … }`.
- **Rust needs no Java.** progenitor replaces openapi-generator, which also removes its
  `ApplicationJson cannot be used as a model name` warnings, its `needless_return` clippy
  failures, `u64` for `repeat`, and `license = "Unlicense"`.

### Still problematic

1. **Generators can't download the document themselves.** They fetch over HTTP/1.1 and get `505`:
   - openapi-typescript: `ResolveError: Failed to load http://127.0.0.1:28471/echo-alpha/openapi.json: 505 HTTP Version Not Supported`
   - openapi-python-client `--url` parses the JSON error body as the document: `Failed to parse OpenAPI document` / `3 validation errors for OpenAPI` / `info  Field required [type=missing, input_value={'code': 'http_version_no...`

   Users have to `curl --http2-prior-knowledge` the document first.
2. **The absolute `servers` URL carries the snapshot-time port.** Kiota bakes it in as the
   fallback base URL, so a client that forgets to set one silently talks to
   `http://127.0.0.1:8080/echo-alpha`. The snapshots stay stable only because they are
   fetched on the default port 8080.
3. **The per-API tag repeats the API name.** openapi-python-client always groups by tag, which
   gives `echo_alpha.api.echo_alpha.echo`. No option avoids it. Without a tag it would be
   `echo_alpha.api.default.echo`.
4. **Shared schemas are duplicated per API.** `InfoResponse` and `ApiError` exist once per
   client in every language, so a program using both APIs needs import aliases
   (`using AlphaError = …`, `info as alpha_info`).
5. **Unsigned values are still `int64` + `minimum: 0`.** progenitor makes `repeated`,
   `uptime_ms` and `char_count` `i64`. `x-i6-format: uint32/uint64` is ignored everywhere.
   TypeScript `number` loses precision above 2^53.
6. **`default` on request properties.**
   - openapi-typescript makes them required unless you pass `--default-non-nullable false`:
     `TS2741: Property 'repeat' is missing in type '{ message: string; }' but required in type '{ message: string; repeat: number; }'`.
   - openapi-python-client always sends them: `EchoRequest(message='x').to_dict()` gives
     `{'message': 'x', 'repeat': 1}`.
7. **No `info.license`.** progenitor's generated `Cargo.toml` has no license.
8. **The Rust error demo can't send `repeat: 0`.** progenitor's `NonZeroU32` rejects it at
   construction (`number would be zero for non-zero type`), which is arguably a feature. The
   Rust examples show that rejection, then send `repeat: 101`, because `maximum: 100` is not
   enforced client-side. The server answers 400 `must be at most 100, got 101`.

### Generator limitations (not the platform's fault)

- **Client-side validation:** none in Kiota, openapi-fetch or openapi-python-client.
  progenitor enforces `minimum` (`NonZeroU32`) and `maxLength` (`EchoRequestMessage`
  newtypes, built with `.parse()?`), but not `maximum` or `maxItems`.
- **Kiota:** every property is nullable with a public setter. It stamps
  `[GeneratedCode("Kiota", "1.0.0")]` and renames `message` to `MessageEscaped`.
- **openapi-fetch:** calls are by path and method (`alpha.POST("/echo")`), not by
  operationId. It doesn't reject extra literal properties in inline bodies.
- **openapi-python-client:**
  - `sync()` returns `EchoResponse | ApiError | None` and drops the status.
  - `reversed` is renamed to `reversed_`.
  - Unknown keys are silently dropped.
  - The generated package depends on `httpx2` without the `http2` extra.
- **progenitor:**
  - Every request sends an extra `api-version: 0.1.0` header.
  - `CommunicationError`'s `Display` drops the cause (`Connection refused`).
  - The generated manifest doesn't enable reqwest `http2`.
  - `cargo progenitor` still needs nightly rustfmt on stable:
    `Unstable("wrap_comments, normalize_doc_attributes")`. That is why the tooling uses
    the library and prettyplease instead.
