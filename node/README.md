# i6 API example client — Node.js / TypeScript

A client for the i6 API platform built **only** from the platform's OpenAPI
document (`GET <proxy>/openapi.json`, snapshotted in
[`../openapi/i6-api.openapi.json`](../openapi/i6-api.openapi.json)). All
request/response types are generated; every API call is type-checked against
the generated `paths` type. Nothing in `src/generated/` is edited by hand.

## Prerequisites

- Node.js 24+ (runs `.ts` files directly via built-in type stripping; no
  `tsx`/`ts-node`/build step) and npm 11+.
- A running i6 platform for the live commands (default proxy
  `http://127.0.0.1:8080`).

## Commands

All commands run from this `node/` directory and work in cmd.exe,
PowerShell and POSIX shells.

```sh
npm ci                                   # install the exact locked versions
npm run fetch-spec -- --proxy http://127.0.0.1:8080   # refresh ../openapi/i6-api.openapi.json
npm run generate                         # regenerate src/generated/i6-api.ts
npm run generate:check                   # fail if generated code is stale
npm run typecheck                        # tsc, strict, no emit
npm test                                 # unit tests (node:test, no network)
npm start -- --proxy http://127.0.0.1:8080            # run the example
npx i6-example --proxy http://127.0.0.1:8080          # same, via the package bin
```

The proxy URL comes from `--proxy URL`, else the `I6_PROXY_URL` environment
variable, else `http://127.0.0.1:8080`.

The example calls `echo-alpha` (info, echo with `repeat: 3`) and `echo-beta`
(info, reverse with tags and `uppercase: true`), verifies every field, then
sends `repeat: 0` and prints the decoded HTTP 400 error. It exits `0` only if
everything matched; it exits `1` on any unexpected outcome or when the
platform is unreachable (a one-line message, no stack trace) and `2` on bad
arguments.

## Layout

| Path | Contents |
| --- | --- |
| `src/generated/i6-api.ts` | **Generated** by openapi-typescript. Do not edit. |
| `src/h2c-fetch.ts` | `fetch`-compatible HTTP/2 cleartext adapter over `node:http2` |
| `src/client.ts` | `createClient<paths>()` from openapi-fetch wired to the adapter |
| `src/checks.ts`, `src/verify.ts` | Pure verification logic |
| `src/error-envelope.ts` | Reads the (untyped) error body |
| `src/main.ts` | CLI (`i6-example`) |
| `scripts/fetch-spec.ts` | Downloads and pretty-prints the spec snapshot |
| `test/` | `node:test` unit tests, including the adapter against a local h2c server |

## Generator choice

| Package | Version | Role |
| --- | --- | --- |
| `openapi-typescript` | 7.13.0 | Generates TypeScript types (`paths`, `components`, `operations`) |
| `openapi-fetch` | 0.17.0 | Small runtime client typed by those `paths` |
| `typescript` | 5.9.3 | Type checking only |
| `@types/node` | 24.19.5 | Node 24 typings |

All versions are pinned exactly and locked in `package-lock.json`.

Why: this pair is the most widely used "types only, no runtime codegen"
option for TypeScript. The generated file contains only types, so it is
erased at runtime and imports cleanly under Node's type stripping
(`erasableSyntaxOnly`). Generator options used: `--root-types
--root-types-no-schema-prefix`, which add readable aliases such as
`EchoAlphaEchoRequest` next to `components["schemas"]["echo-alpha.EchoRequest"]`.

TypeScript is pinned to 5.9.3, not the latest 7.x: openapi-typescript
7.13.0 declares `peerDependencies: { "typescript": "^5.x" }`. Installing it
next to `typescript@7.1.2` fails with npm `ERESOLVE` (`Could not resolve
dependency: peer typescript@"^5.x" from openapi-typescript@7.13.0`).

## Generated code is committed

`src/generated/i6-api.ts` is checked in so that readers can see exactly what
the generator produces from the spec, diffs show how spec changes affect the
client, and the example type-checks without running the generator first.
Generation is deterministic (no timestamps; same input → same bytes), and
`npm run generate:check` verifies the committed file is current.

## Friction: Node's `fetch` cannot talk to the platform

The proxy speaks **HTTP/2 cleartext with prior knowledge only** and answers
HTTP/1.x with 505. Node's built-in `fetch` (undici) only does HTTP/2 when it is
negotiated over TLS (ALPN), so it cannot reach the platform at all.
openapi-fetch's supported `fetch` option is the way around this:
`src/h2c-fetch.ts` wraps `node:http2` as a `(Request) => Promise<Response>`
function. It keeps one `ClientHttp2Session` per origin (requests are
multiplexed), forwards method, path, headers (minus HTTP/1-only headers) and
body, maps status/headers/body into a `Response`, turns `ECONNREFUSED` and
protocol errors into a single `H2cConnectionError`, and closes the sessions
at the end so the process exits. Every Node client of the platform needs
something like this; it is not a one-liner.

## Spec snapshot format

The proxy serves compact JSON. `fetch-spec` writes it pretty-printed (2-space
indent, key order preserved, non-ASCII unescaped, LF, trailing newline).
`JSON.stringify(JSON.parse(...), null, 2)` is not used because JavaScript
objects move integer-like keys such as `"200"` ahead of other keys, so
`src/pretty-json.ts` re-indents the document while keeping key order and
number literals as served.

## Findings: this spec with openapi-typescript / openapi-fetch

Generation produced **no warnings or errors**, and the output passes the
strict `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`,
`exactOptionalPropertyTypes`, `noPropertyAccessFromIndexSignature`, ...)
without `skipLibCheck`. Issues found:

1. **No error responses are declared** (only `"200"`), so openapi-fetch
   types `error` as `undefined` (`error?: never`). The HTTP 400 body
   `{"error":{"code","message"}}` still arrives at runtime in `error`, but a
   spec-only client has no type for it. `src/error-envelope.ts` reads it as
   `unknown` and narrows it by hand, using platform documentation that the
   spec doesn't contain. *(Spec problem.)*
2. **Schema constraints don't match server behaviour.** `repeat` is
   `minimum: 0` with no `maximum`, so the generated type (and any schema
   validator) accepts `repeat: 0`, but the server rejects it with
   `repeat must be between 1 and 100, got 0`. *(Spec problem; TypeScript
   cannot express numeric ranges anyway.)*
3. **Unsigned integers are described as signed formats.** Fields are
   `format: int32`/`int64` plus `minimum: 0` and a vendor `x-i6-format:
   uint32`/`uint64`. A `uint32` value above 2^31−1 is not a valid `int32`.
   openapi-typescript ignores `format`, `minimum` and `x-i6-format` and
   emits plain `number` (the format only appears in a JSDoc comment), so
   `uint64` fields (`uptime_ms`, `char_count`) lose precision above 2^53.
   *(Spec inconsistency + generator limitation: no bigint option.)*
4. **Dotted, dashed schema names** (`echo-alpha.EchoRequest`) are not valid
   identifiers. By default they only appear as quoted keys
   (`components["schemas"]["echo-alpha.EchoRequest"]`); `--root-types`
   gives `SchemaEchoAlphaEchoRequest`, with `--root-types-no-schema-prefix`
   `EchoAlphaEchoRequest`. `--root-types-keep-casing` emits **invalid
   TypeScript** (`export type Schemaecho-alpha.EchoRequest = ...` →
   `TS1005: '=' expected`). *(Generator bug, triggered by the naming.)*
5. **Dotted operationIds** (`echo-alpha.echo`) appear only as keys
   `operations["echo-alpha.echo"]`; openapi-fetch calls by path, so this
   does not matter here.
6. **`additionalProperties: false` is not enforced at compile time by
   openapi-fetch.** The generated object types have no index signature,
   but `api.POST("/echo-alpha/echo", { body: { message: "x", extra: 1 } })`
   still type-checks (the body parameter's generic type skips excess
   property checks); the server rejects it with 400 `unknown field`.
   Assigning the literal to a variable typed `EchoAlphaEchoRequest` first
   does catch it, which is what `src/main.ts` does. *(Library limitation.)*
7. Optional properties (`repeat?`, `uppercase?`) are generated as optional,
   without `| undefined`; under `exactOptionalPropertyTypes` you must omit
   them, not pass `undefined`. Defaults appear only in descriptions
   ("default 1"), not as `default:`, so the client hard-codes them for
   verification.
8. **No `servers` entry**, so the base URL must always come from
   configuration.
9. `echo-alpha.InfoResponse` and `echo-beta.InfoResponse` are identical
   but generated as two separate types.
