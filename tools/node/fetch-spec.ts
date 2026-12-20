// Downloads each API's OpenAPI document, `<proxy>/<api>/openapi.json`, with
// Node's built-in `node:https` / `node:http` client and writes it to
// `openapi/<api>.openapi.json` at the repository root, re-indented by
// `prettyJson` (2 spaces, key order and number literals as served, LF,
// trailing newline) so diffs stay readable.
//
//   npm run fetch-spec -- [--proxy URL] [--authority HOST:PORT]
//
// `--proxy` defaults to $I6_BASE_URL, else https://localhost:8443. The request
// carries `Host: <authority>` (default localhost:8443, the documented proxy
// address): the proxy builds each document's `servers` URL from it, so the
// snapshots do not depend on the port the proxy was reached at. The global
// `fetch` cannot do this (undici drops a `host` header), hence `node:https`.
//
// For the dev CA, trust it the standard way: NODE_EXTRA_CA_CERTS=/path/to/ca.pem.
import { writeFile } from "node:fs/promises";
import { get as httpGet, type IncomingMessage } from "node:http";
import { get as httpsGet } from "node:https";
import { fileURLToPath } from "node:url";
import { prettyJson } from "./pretty-json.ts";

const APIS = ["echo-alpha", "echo-beta"];
const SNAPSHOT_AUTHORITY = "localhost:8443";
const USAGE =
  "usage: npm run fetch-spec -- [--proxy URL] [--authority HOST:PORT]\n" +
  `  (defaults: $I6_BASE_URL or https://localhost:8443; Host: ${SNAPSHOT_AUTHORITY})`;

async function main(args: string[]): Promise<number> {
  if (args.includes("--help") || args.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  let proxy = process.env["I6_BASE_URL"] || "https://localhost:8443";
  let authority = SNAPSHOT_AUTHORITY;
  for (let i = 0; i < args.length; i += 2) {
    const [flag, value] = [args[i], args[i + 1]];
    if (flag === "--proxy" && value !== undefined) proxy = value;
    else if (flag === "--authority" && value) authority = value;
    else {
      console.error(`error: bad arguments: ${args.join(" ")}\n${USAGE}`);
      return 2;
    }
  }
  if (!/^https?:\/\/[^/?#]+(\/[^?#]*)?$/.test(proxy)) {
    console.error(`error: proxy must be an http:// or https:// URL: ${proxy}`);
    return 2;
  }
  proxy = proxy.replace(/\/+$/, "");

  try {
    for (const api of APIS) {
      const source = `${proxy}/${api}/openapi.json`;
      const response = await get(source, authority);
      if (response.status !== 200) throw new Error(`GET ${source} returned HTTP ${response.status}`);
      // Strict UTF-8 decoding: invalid bytes fail instead of becoming U+FFFD.
      const text = new TextDecoder("utf-8", { fatal: true }).decode(response.body);
      const target = new URL(`../../openapi/${api}.openapi.json`, import.meta.url);
      const bytes = Buffer.from(prettyJson(text), "utf8");
      await writeFile(target, bytes);
      console.log(`wrote ${bytes.byteLength} bytes from ${source} (Host: ${authority}) to ${fileURLToPath(target)}`);
    }
    return 0;
  } catch (err) {
    console.error(`error: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  }
}

/** GET `url` with `Host: authority`; the network cause (ECONNREFUSED, a TLS error) is in the message. */
function get(url: string, authority: string): Promise<{ status: number; body: Buffer }> {
  const send = url.startsWith("https:") ? httpsGet : httpGet;
  return new Promise((resolve, reject) => {
    const fail = (err: Error & { code?: string }): void =>
      reject(new Error(`GET ${url} failed: ${err.message || err.code || String(err)}`));
    const request = send(url, { headers: { host: authority }, timeout: 10_000 }, (response: IncomingMessage) => {
      const chunks: Buffer[] = [];
      response.on("data", (chunk: Buffer) => chunks.push(chunk));
      response.on("end", () => resolve({ status: response.statusCode ?? 0, body: Buffer.concat(chunks) }));
      response.on("error", fail);
    });
    request.on("timeout", () => request.destroy(new Error("timed out after 10 s")));
    request.on("error", fail);
  });
}

process.exitCode = await main(process.argv.slice(2));
