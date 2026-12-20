# i6 API example client: Node.js / TypeScript

The whole example is one file, [`main.ts`](main.ts) (198 lines). This is what
using the i6 platform from TypeScript looks like:

```ts
import * as echoAlpha from "./generated/echo-alpha.ts";
import * as echoBeta from "./generated/echo-beta.ts";

// orval's fetch clients call `fetch("/echo", …)`; each factory takes the `fetch` to use.
const fetchAt = (root: string): typeof fetch => (path, init) => fetch(`${root}${String(path)}`, init);
const alpha = echoAlpha.getEchoAlpha(fetchAt(`${base}/echo-alpha`));
const beta = echoBeta.getEchoBeta(fetchAt(`${base}/echo-beta`));

const shout = await alpha.echo({ message: "hello i6", repeat: 2, style: echoAlpha.EchoStyle.shout });
if (shout.status === 200) console.log(shout.data.message); // "HELLO I6HELLO I6"

// Typed errors: the response is a union with one member per declared status.
const forbidden = await alpha.echo({ message: "top secret plan" });
if (forbidden.status === 422) console.log(forbidden.data.word); // "secret", data: ForbiddenWord
```

There are **no runtime dependencies**: the generated clients call Node's
global `fetch`, over `https://` or plain `http://`, with default settings.

`main.ts` reads top to bottom: argument parsing, the two clients, ten
scenarios, each under a `== <title>` header and checked, then small helpers:
`describe` (a `Transform` step as text), `printError` (prints an error
response and checks its `x-amzn-errortype` header against `code`),
`unexpected`, `expect` (throw on a mismatch) and `describeError` (the network
cause of a failed `fetch`).

| Scenario | Request | Checked |
| --- | --- | --- |
| `echo (plain)` | `{ message: "hello i6 ", repeat: 3 }`, no `style` | message, `repeated` 3, `style` `plain` (server default) |
| `echo (style: shout)` | `style: EchoStyle.shout` | `HELLO I6HELLO I6`, `style` `shout` |
| `transform` | `case` title, `replace` World→There, `reverse`, `truncate` 5 | result `erehT`, the 4 applied steps (index, kind, step, output), `stats` |
| `error: ForbiddenWord` | `top secret plan` | 422, `word` `secret` |
| `error: QuotaExceeded` | `trigger:quota` | 429, `retry_after_ms` 1000, `Retry-After` header `1` |
| `error: ValidationError (repeat)` | `{ message: "m", repeat: 0 }` | 400, `field` `repeat`, `reason` `must be at least 1, got 0` |
| `error: ValidationError (steps)` | 17 `reverse` steps | 400, `field` `steps`, `reason` `must have at most 16 items` |
| `error: ValidationError (empty pattern)` | `replace` with `from: ""` | 400, `field` `steps[0].replace.from` |
| `error: ResultTooLarge` | `"a"`×200, `reverse`, `replace` a→`"b"`×64 | 422, `step_index` 1, `max_chars` 10000 |
| `error: UnknownError (undeclared 400)` | `info` through a client on `<base>/echo-alpha/` (`/echo-alpha//info`) | 400 decoded as the `4XX` `UnknownError`: `code` `ValidationError`, `field` `""`, `reason` `empty path segment` |

Every error prints `x-amzn-errortype` and checks that it equals `code`.

## Use it in your own project

1. Copy `main.ts`, `tsconfig.json` and `generated/` into your project. The
   `generated/*.ts` files are orval fetch clients, one per API; to make your
   own, see [Regenerating](#regenerating).
2. Nothing to install at runtime. Add `"type": "module"` to your
   `package.json`; for type checking only:

   ```sh
   npm install --save-dev typescript@5.9.3 @types/node@24
   ```

3. Run it with Node 24+ (built-in type stripping, no build step):
   `node main.ts https://localhost:8443`.

The base URL of each client is always set explicitly to `<base>/<api>`, by
the `fetch` handed to the client factory (`fetchAt` above). The documents'
`servers` entry (`https://localhost:8443/echo-alpha`) is not used: orval
generates paths only (`/echo`) unless `output.baseUrl` is configured.

## Commands

From this `node/` directory (cmd.exe, PowerShell and POSIX shells):

```sh
npm ci                                       # typescript and @types/node (dev only)
npm run typecheck                            # tsc, strict, no emit (main.ts and generated/)
npm start -- https://localhost:8443          # run the example
```

`i6-example [BASE_URL] [--help]`: the base URL is the argument, else
`I6_BASE_URL`, else `https://localhost:8443`. Exit code `0` = everything
matched, `1` = an unexpected answer or the platform is unreachable (one-line
message, no stack trace), `2` = bad arguments. There are no unit tests: the
live run is the test.

The platform's development certificate is trusted through Node's standard
environment variable, not in code:

```sh
NODE_EXTRA_CA_CERTS=/tmp/i6-live-tls/ca.pem node main.ts https://localhost:38444
node main.ts http://localhost:38444          # cleartext HTTP/1.1, no CA needed
```

Without the variable, the run stops with
`error: cannot reach https://localhost:38444: unable to verify the first certificate; ...`.
A closed port gives `error: cannot reach https://localhost:38499: ECONNREFUSED`.
Port 9 never gets that far: Node's `fetch` follows the Fetch standard's
"bad port" list and refuses it before connecting
(`error: cannot reach https://localhost:9: bad port`).

## Layout

```text
node/
  main.ts            the example
  generated/         echo-alpha.ts, echo-beta.ts: generated by orval, do not edit
  package.json       no dependencies; typescript and @types/node for tsc
  package-lock.json
  tsconfig.json      strict type checking
```

## Regenerating

The generator lives outside this directory, in [`../tools/node/`](../tools/node/)
(own `package.json`, lock file and `orval.config.ts`), so this directory holds
only what a user's own repository would:

```sh
cd ../tools/node
npm ci
NODE_EXTRA_CA_CERTS=/tmp/i6-live-tls/ca.pem npm run fetch-spec -- --proxy https://localhost:38444
npm run generate          # orval: rewrite ../../node/generated/*.ts
npm run generate:check    # orval --outdated: fail if generated code is stale
```

The configuration, per API: `input.target` the snapshot,
`output: { mode: "single", client: "fetch", target: "../../node/generated/<api>.ts",
override: { fetch: { httpClientInjection: "factory" } } }`. Everything else is
orval's default (`includeHttpResponseReturnType: true`, const-object enums,
no formatter).

orval can also read the document straight from the proxy
(`input.target: "https://localhost:38444/echo-alpha/openapi.json"`) with the
same `NODE_EXTRA_CA_CERTS` trust; the output is byte-identical to the
committed files. Generated code is committed, and generation is
deterministic (two runs, no diff).

## Generator choice

| Package | Version | Where | Role |
| --- | --- | --- | --- |
| `orval` | 8.54.0 | `tools/node` | Generates the models and a fetch client per API |
| `typescript` | 5.9.3 | both | Type checking only |
| `@types/node` | 24.19.5 | both | Node 24 typings |

**Why orval** instead of openapi-typescript 7.13.0 + openapi-fetch 0.17.0
(the previous setup): openapi-fetch returns `{ data, error, response }`, where
`error` is the union of every error body of the operation, not tied to
`response.status`. Because the `4XX`/`5XX` fallback has `code: string`,
`error.code === "ForbiddenWord"` left `ForbiddenWord | UnknownError`, and
`error.word` was `TS2339` without an extra `"word" in error` check. orval's
fetch client returns one union member per declared status
(`{ data: ForbiddenWord; status: 422 }`), so `status === 422` alone narrows
`data`. It also needs no runtime package (openapi-fetch was the one runtime
dependency), and passing an object literal with an unknown property to an
operation is now a compile error (`TS2353`).

The generated files contain the models (interfaces, plus a `const` object per
enum), the client factory and its response types. `as const` objects are
plain JavaScript, so they run under Node's type stripping
(`erasableSyntaxOnly`); each file imports nothing, so no import-extension
setting is needed.

## Findings: orval 8.54.0 (fetch client) with the i6 documents

Generation prints no warnings (`--fail-on-warnings`), and the output passes
the strict `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`,
`exactOptionalPropertyTypes`, `noPropertyAccessFromIndexSignature`,
`erasableSyntaxOnly`, `verbatimModuleSyntax`, `noUnused*`) without
`skipLibCheck`.

1. **Enum: a const object plus a union type.**
   `export const EchoStyle = { plain: 'plain', shout: 'shout', whisper: 'whisper' } as const`
   and `type EchoStyle = typeof EchoStyle[keyof typeof EchoStyle]`, so there
   is a runtime list of values (`EchoStyle.shout`) and a plain string literal
   also type-checks. `style: "loud"` fails with
   `error TS2322: Type '"loud"' is not assignable to type 'EchoStyle'.`
   Every error's one-value `code` enum gets the same treatment
   (`ForbiddenWordCode`).
2. **Defaults are not sent.** `repeat?: number`, `style?: EchoStyle`; the body
   is `JSON.stringify` of what you pass, so omitted fields stay omitted and
   the server applies `1` and `plain`. Unlike openapi-typescript, the default
   values are not even in the JSDoc (no `@default`).
3. **Transform union.** `Transform = { reverse: Reverse } | { case: Case } | { replace: Replace } | { truncate: Truncate }`
   with `interface Reverse { [key: string]: never }`. `{}` is rejected
   (`TS2322`), `applied[].step` is narrowed with `"case" in step` (see
   `describe`). Not enforced: exactly one key
   (`{ reverse: {}, case: { style: "upper" } }` type-checks), and
   `AppliedStep.kind` (`StepKind`) has no type-level link to the key.
4. **`stats` map.** `type TransformResponseStats = {[key: string]: number}`,
   read as `stats["chars_in"]` (`number | undefined`).
5. **Errors are typed per status.** For `/echo` the generated return type is

   ```ts
   export type echoResponse422 = { data: ForbiddenWord; status: 422 }
   export type echoResponse4xx = { data: UnknownError; status: Exclude<HTTPStatusCode4xx, 400 | 404 | 413 | 415 | 422 | 429> }
   export type echoResponseSuccess = (echoResponse200) & { headers: Headers };
   export type echoResponseError = (echoResponse400 | echoResponse404 | … | echoResponse422 | echoResponse429 | … | echoResponse4xx | echoResponse5xx) & { headers: Headers };
   export type echoResponse = (echoResponseSuccess | echoResponseError)
   ```

   `if (r.status === 422) r.data.word` and `if (r.status === 429) r.data.retry_after_ms`
   compile without casts or `in` checks; `r.data.word` without the status
   check is `TS2339 … does not exist on type 'EchoResponse | ForbiddenWord | …'`.
   Errors are returned, not thrown; only network failures throw (`fetch`'s
   `TypeError` with the cause). Caveats: the `HTTPStatusCode4xx`/`5xx` lists are
   orval's own and miss some codes (`425`, `506`, …: `status === 425` is
   `TS2367`, no overlap), and the body is `JSON.parse`d and cast to the
   response type without runtime validation.
6. **UnknownError fallback.** The open `UnknownError`
   (`additionalProperties: true`) becomes
   `interface UnknownError { code: string; message: string; [key: string]: unknown }`,
   used for every `4XX`/`5XX` status the operation does not declare. The
   undeclared 400 from `info` narrows (`status === 400`) to it; the extra
   members are kept and read as `data["field"]` (`unknown`).
7. **Response headers are not typed.** `x-amzn-errortype` (declared per status
   with a one-value enum) and `Retry-After` (required integer on the 429) are
   ignored: every response variant has `headers: Headers`, so
   `headers.get("x-amzn-errortype")` is `string | null` and `Retry-After` is
   the string `"1"`. (`serializeResponseHeaders` would only turn it into a
   `Record<string, string>`; `output.headers` is about request headers.)
8. **`retryable` is ignored.** `x-i6-error` is not in the output; the fetch
   client never retries. Retryability is only in the operation's JSDoc.
9. **Integer ranges are only JSDoc.** `int64` + `minimum: 0` (+ `maximum`) and
   `int32` 1..100 are `number` with `@minimum`/`@maximum`; `repeat: 0`
   type-checks and the server answers `ValidationError`. `maxItems: 16` and
   `maxLength` are JSDoc too; `replace.from: ""` is sent and refused by the
   server. 64-bit values above 2^53−1 would lose precision in `JSON.parse`.
10. **Calls by operationId**: `alpha.echo(body)`, `beta.transform(body)`,
    `alpha.info()`; the client factory is named after the document title
    (`getEchoAlpha`, `getEchoBeta`).
11. **Base URL.** The generated URLs are paths (`/echo`). orval documents
    `output.baseUrl` (a constant, the spec's `servers`, or a `runtime`
    expression, all per generated module) and, per instance, the injected
    `fetch` of `httpClientInjection: "factory"`; the example uses the latter
    with a one-line `fetch` that prefixes `<base>/<api>`.
12. **Shared schemas are duplicated per API** (`echoAlpha.ValidationError`,
    `echoBeta.ValidationError`, ...), structurally identical; the example
    imports each file as a namespace.
