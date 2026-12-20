# tools/node: spec snapshots and code generation for `node/`

Repository tooling only; the example in [`../../node/`](../../node/) does not
depend on it. Node 24+ (runs `.ts` directly), npm 11+. The commands work in
cmd.exe, PowerShell and POSIX shells.

```sh
npm ci
npm run fetch-spec -- --proxy https://localhost:38444  # ../../openapi/<api>.openapi.json
npm run generate                                       # ../../node/generated/<api>.ts (orval 8.54.0)
npm run generate:check                                 # orval --outdated: fail if node/generated is stale
npm run typecheck                                      # tsc, strict, no emit
npm test                                               # pretty-json tests (no network)
```

The proxy's dev certificate is trusted the standard Node way, with no TLS code:
`NODE_EXTRA_CA_CERTS=/tmp/i6-live-tls/ca.pem npm run fetch-spec -- --proxy https://localhost:38444`.
Each document's `servers` URL is derived from the request's scheme and
`Host`. `fetch-spec` sends `Host: localhost:8443` (`--authority HOST:PORT` to
change it), so the snapshots say `https://localhost:8443/<api>` whatever port
the proxy listens on. It uses `node:https`/`node:http` `get` rather than the
global `fetch`, because undici's `fetch` silently drops a `host` header. Fetch
over `https://`: a fetch over `http://` gives `http://localhost:8443/<api>`.

`generate` runs `orval --config orval.config.ts --fail-on-warnings`: one
fetch client per API (`mode: "single"`, `client: "fetch"`,
`override.fetch.httpClientInjection: "factory"`) from the snapshot into one
file. It is deterministic (two runs, no diff). `generate:check` adds orval's
own `--outdated`: it compares without writing and exits 1 listing every
`missing` or `outdated` file. In `single` mode it does not report extra files
in `node/generated/`.

`npm ci` installs one package with an install script, `esbuild` (a
dependency of `@orval/core`; its `postinstall` checks the native binary from
the optional `@esbuild/<platform>` package and only downloads it from npm if
that is missing). `npm ci --ignore-scripts` skips it, and generation works
the same (checked).

orval can also load a document by URL with the same trust: with
`input.target: "https://localhost:38444/echo-alpha/openapi.json"` and
`NODE_EXTRA_CA_CERTS=/tmp/i6-live-tls/ca.pem` the output is byte-identical to
generating from the snapshot. Without the variable it fails with
`fetch failed` / `Cause: unable to verify the first certificate`. The
snapshots stay, because they make the generated code reviewable and
reproducible without a running proxy.

| File | Contents |
| --- | --- |
| `fetch-spec.ts` | GETs `<proxy>/<api>/openapi.json` for `echo-alpha` and `echo-beta` with Node's built-in `node:https`/`node:http` and `Host: <authority>`, and writes the snapshots. `--proxy`, else `I6_BASE_URL`, else `https://localhost:8443`; `--authority`, else `localhost:8443`. |
| `orval.config.ts` | The orval configuration, one project per API. A plain object: importing `defineConfig` would pull orval's own `.d.mts` into `npm run typecheck`, which fails under `skipLibCheck: false` (missing types for its optional peers `@faker-js/faker`, `@modelcontextprotocol/server`, and for `picomatch` under `fdir`). orval rejects an invalid config when it loads it (`client: "fetchx"` → `Unknown generator module: fetchx`, exit 1). |
| `pretty-json.ts` | Re-indents the served JSON |
| `pretty-json.test.ts` | Its tests |

## Snapshot format

The proxy serves compact JSON; `fetch-spec` writes it with 2-space indent, key
order and number literals as served, non-ASCII unescaped, LF and a trailing
newline (the same bytes as Python's `json.dumps(obj, indent=2,
ensure_ascii=False) + "\n"`). `JSON.stringify(JSON.parse(...), null, 2)` is not
used because JavaScript objects move integer-like keys such as `"200"` ahead of
all other keys, so `pretty-json.ts` re-indents the text while keeping the order.
