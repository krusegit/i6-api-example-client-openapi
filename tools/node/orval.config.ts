// orval configuration: one fetch client per API, generated from the committed
// snapshot into one file, ../../node/generated/<api>.ts. Used by
// `npm run generate` (write) and `npm run generate:check` (orval --outdated).
//
// A plain object rather than `defineConfig` from "orval": importing orval's
// types fails this directory's `skipLibCheck: false` typecheck (its .d.mts
// imports the optional peers @faker-js/faker and @modelcontextprotocol/server).
// orval rejects an invalid configuration when it loads it.
const api = (name: string) => ({
  input: { target: `../../openapi/${name}.openapi.json` },
  output: {
    mode: "single",
    client: "fetch",
    target: `../../node/generated/${name}.ts`,
    // `get<Title>(fetchFn)` wraps the operations, so each client instance has
    // its own `fetch` (the example's prefixes the base URL). Responses keep the
    // default `includeHttpResponseReturnType`: `{ data, status, headers }`, one
    // union member per declared status.
    override: { fetch: { httpClientInjection: "factory" } },
  },
});

export default { "echo-alpha": api("echo-alpha"), "echo-beta": api("echo-beta") };
