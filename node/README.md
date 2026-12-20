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
| `src/main.ts` | CLI (`i6-example`) |
| `scripts/fetch-spec.ts` | Downloads and pretty-prints the spec snapshot |
| `test/` | `node:test` unit tests, including the adapter and the generated client against a local h2c server |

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
(`erasableSyntaxOnly`).

Generator options used (all documented openapi-typescript flags):

- `--root-types --root-types-no-schema-prefix`: also export each schema as
  a top-level alias, e.g. `export type EchoAlphaEchoRequest =
  components['schemas']['EchoAlphaEchoRequest']`, so code can write
  `EchoAlphaEchoRequest` instead of the indexed form. Without the second
  flag the alias would be `SchemaEchoAlphaEchoRequest`.
- `--default-non-nullable false`: see finding N1 below. Without it, request
  properties that have a `default` (`repeat`, `uppercase`) are generated as
  **required**, which contradicts the spec.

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

Generation produces **no warnings or errors** (output is only
`✨ openapi-typescript 7.13.0` and the `🚀 … → src/generated/i6-api.ts`
line), and the result passes the strict `tsconfig.json` (`strict`,
`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`,
`noPropertyAccessFromIndexSignature`, ...) without `skipLibCheck`.

The current spec (OpenAPI 3.0.3) fixed most problems found in the first
version (3.1.0, dotted names, no error responses).

### Resolved

1. **Error responses.** Each operation now has a `default` response with
   the shared `ApiError` schema. openapi-fetch types `error` as
   `{ error: { code: string; message: string; }; } | undefined`, and the
   400 demo reads `error.error.code` / `error.error.message` directly. The
   earlier hand-written `unknown` narrowing has been removed. (It was needed
   before because `error` was typed `undefined`, i.e. `error?: never`.)
2. **Constraints match the server.** `repeat` is `minimum: 1, maximum: 100,
   default: 1`. `repeat: 0` still type-checks (TypeScript has no numeric
   range types; openapi-typescript keeps only `Format`/`@default` in JSDoc
   and drops `minimum`/`maximum`/`maxLength`/`maxItems`), but it now
   violates the documented schema. The server answers
   ``invalid request body at `repeat`: must be at least 1, got 0``.
3. **Unsigned integers no longer use a signed format that is too small.**
   uint32 is now `format: int64, minimum: 0, maximum: 4294967295`, and
   uint64 is `format: int64, minimum: 0`.
4. **Schema names are valid identifiers** (`EchoAlphaEchoRequest`, `ApiError`,
   ...), so `components["schemas"]["EchoAlphaEchoRequest"]` and the root
   aliases read well. The generator bug is still there:
   `--root-types-keep-casing` with the old names emitted invalid TypeScript
   (`export type Schemaecho-alpha.EchoRequest = ...` →
   `TS1005: '=' expected`). It is just no longer triggered.
5. **operationIds** are camelCase (`operations["echoAlphaEcho"]`, ...).
6. **Defaults are declared** (`default: 1`, `default: false`), and every
   operation has a summary and description. Both appear as JSDoc in
   `paths`/`components`.
7. **`servers: [{"url": "/"}]`** is present. Neither openapi-typescript nor
   openapi-fetch reads `servers`, so `baseUrl` still comes from `--proxy` /
   `I6_PROXY_URL`.

### Remaining

- **R1 – 64-bit integers become `number`.** Every integer is
  `format: int64`. openapi-typescript emits `number` and shows the format
  only as `Format: int64` in JSDoc. It has no bigint mapping, and
  `JSON.parse` would lose precision anyway. Values above 2^53−1
  (`uptime_ms`, `char_count`: `minimum: 0`, no maximum) cannot be
  represented exactly. `repeated` (`maximum: 4294967295`) is safe, but the
  type is still plain `number`. *(Generator/JSON-in-JS limitation.)*
- **R2 – `additionalProperties: false` isn't enforced at compile time by
  openapi-fetch.** `api.POST("/echo-alpha/echo", { body: { message: "x",
  extra: 1 } })` type-checks without error. The server rejects it with
  ``invalid request body at `extra`: unknown field``. Assigning the literal
  to a variable typed `EchoAlphaEchoRequest` first does catch it, which is
  what `src/main.ts` does. *(Library limitation.)*
- **R3 – `EchoAlphaInfoResponse` and `EchoBetaInfoResponse`** are
  identical but are two separate types.
- **R4 – default values exist only as JSDoc `@default`**, not as runtime
  values, so `src/checks.ts` repeats `1`/`false` for verification.
- **R5 – optional props** (`repeat?`, `uppercase?`) have no `| undefined`;
  under `exactOptionalPropertyTypes` you omit them rather than pass
  `undefined` (TS2375 otherwise).

### New

- **N1 – `default` makes request properties required (generator
  default).** openapi-typescript 7 defaults to `defaultNonNullable: true`,
  which treats any property with a `default` as non-optional. It does this
  for request bodies too, so `repeat` (not in `required`) became
  `repeat: number` and `uppercase` became `uppercase: boolean`. Omitting
  them then fails to type-check:

  ```text
  error TS2345: Argument of type '{ message: string; }' is not assignable to parameter of type '{ message: string; repeat: number; }'.
    Property 'repeat' is missing in type '{ message: string; }' but required in type '{ message: string; repeat: number; }'.
  error TS2345: Argument of type '{ text: string; tags: never[]; }' is not assignable to parameter of type '{ text: string; tags: string[]; uppercase: boolean; }'.
    Property 'uppercase' is missing in type '{ text: string; tags: never[]; }' but required in type '{ text: string; tags: string[]; uppercase: boolean; }'.
  ```

  `--default-non-nullable false` (used here) generates `repeat?: number` /
  `uppercase?: boolean`, matching the spec. Response schemas have no
  defaults, so no response field is affected. *(Generator default, not a
  spec problem.)*
- **N2 – the `default` error type trusts the spec.** openapi-fetch puts any
  non-2xx body in `error`, typed `ApiError`. If something in between (not
  the platform itself) answered with a non-JSON body, `error` would hold a
  string at runtime despite the type. This doesn't happen with the
  platform's own errors.
