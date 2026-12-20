// Downloads each API's OpenAPI document, `<proxy>/<api>/openapi.json`, with
// Node's built-in fetch and writes it to `openapi/<api>.openapi.json` at the
// repository root, re-indented by `prettyJson` (2 spaces, key order and
// number literals as served, LF, trailing newline) so diffs stay readable.
//
//   npm run fetch-spec -- [--proxy URL]   (default: $I6_BASE_URL or https://localhost:8443)
//
// For the dev CA, trust it the standard way: NODE_EXTRA_CA_CERTS=/path/to/ca.pem.
import { writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { prettyJson } from "./pretty-json.ts";

const APIS = ["echo-alpha", "echo-beta"];
const USAGE = "usage: npm run fetch-spec -- [--proxy URL]  (default: $I6_BASE_URL or https://localhost:8443)";

async function main(args: string[]): Promise<number> {
  if (args.includes("--help") || args.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  let proxy = process.env["I6_BASE_URL"] || "https://localhost:8443";
  if (args.length > 0) {
    if (args.length !== 2 || args[0] !== "--proxy") {
      console.error(`error: bad arguments: ${args.join(" ")}\n${USAGE}`);
      return 2;
    }
    proxy = args[1] ?? "";
  }
  if (!/^https?:\/\/[^/?#]+(\/[^?#]*)?$/.test(proxy)) {
    console.error(`error: proxy must be an http:// or https:// URL: ${proxy}`);
    return 2;
  }
  proxy = proxy.replace(/\/+$/, "");

  try {
    for (const api of APIS) {
      const source = `${proxy}/${api}/openapi.json`;
      const response = await get(source);
      if (response.status !== 200) throw new Error(`GET ${source} returned HTTP ${response.status}`);
      // Strict UTF-8 decoding: invalid bytes fail instead of becoming U+FFFD.
      const text = new TextDecoder("utf-8", { fatal: true }).decode(await response.arrayBuffer());
      const target = new URL(`../../openapi/${api}.openapi.json`, import.meta.url);
      const bytes = Buffer.from(prettyJson(text), "utf8");
      await writeFile(target, bytes);
      console.log(`wrote ${bytes.byteLength} bytes from ${source} to ${fileURLToPath(target)}`);
    }
    return 0;
  } catch (err) {
    console.error(`error: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  }
}

/** `fetch`, with the network cause (e.g. ECONNREFUSED, a TLS error) in the message. */
async function get(url: string): Promise<Response> {
  try {
    return await fetch(url);
  } catch (err) {
    // fetch throws "fetch failed"; the cause says why ("bad port", a TLS error,
    // or an AggregateError with an empty message and code ECONNREFUSED).
    const cause = err instanceof Error && err.cause instanceof Error ? err.cause : err;
    const code = cause instanceof Error && "code" in cause ? String(cause.code) : "";
    throw new Error(`GET ${url} failed: ${(cause instanceof Error && cause.message) || code || String(cause)}`);
  }
}

process.exitCode = await main(process.argv.slice(2));
