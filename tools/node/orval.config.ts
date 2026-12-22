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
    // Read at request time, so the generated functions need no client object:
    // <I6_BASE_URL, else the platform's default address>/<api>/<path>.
    baseUrl: { runtime: `(process.env["I6_BASE_URL"] ?? "https://localhost:8443") + "/${name}"` },
  },
});

export default { "echo-alpha": api("echo-alpha"), "echo-beta": api("echo-beta") };
