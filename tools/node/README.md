# tools/node: spec snapshots and code generation for `node/`

Repository tooling only; the example in [`../../node/`](../../node/) does not
depend on it. Node 24+ (runs `.ts` directly), npm 11+. The commands work in
cmd.exe, PowerShell and POSIX shells.

```sh
npm ci
npm run fetch-spec -- --proxy http://127.0.0.1:8080  # ../../openapi/<api>.openapi.json
npm run generate                                     # ../../node/generated/<api>.ts (openapi-typescript 7.13.0)
npm run generate:check                               # fail if node/generated is stale
npm run typecheck                                    # tsc, strict, no emit
npm test                                             # pretty-json tests (no network)
```

| File | Contents |
| --- | --- |
| `fetch-spec.ts` | GETs `<proxy>/<api>/openapi.json` for `echo-alpha` and `echo-beta` over HTTP/2 cleartext (`node:http2`; Node's `fetch` gets `505` from the proxy) and writes the snapshots. `--proxy`, else `I6_PROXY_URL`, else `http://127.0.0.1:8080`. |
| `pretty-json.ts` | Re-indents the served JSON |
| `pretty-json.test.ts` | Its tests |

## Snapshot format

The proxy serves compact JSON; `fetch-spec` writes it with 2-space indent, key
order and number literals as served, non-ASCII unescaped, LF and a trailing
newline (the same bytes as Python's `json.dumps(obj, indent=2,
ensure_ascii=False) + "\n"`). `JSON.stringify(JSON.parse(...), null, 2)` is not
used because JavaScript objects move integer-like keys such as `"200"` ahead of
all other keys, so `pretty-json.ts` re-indents the text while keeping the order.
