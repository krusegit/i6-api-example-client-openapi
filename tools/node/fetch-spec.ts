// Downloads each API's OpenAPI document, `<proxy>/<api>/openapi.json`, over
// HTTP/2 cleartext and writes it to `openapi/<api>.openapi.json` at the
// repository root, re-indented by `prettyJson` (2 spaces, key order and
// number literals as served, LF, trailing newline) so diffs stay readable.
//
//   npm run fetch-spec -- [--proxy URL]   (default: $I6_PROXY_URL or http://127.0.0.1:8080)
import http2 from "node:http2";
import { writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { prettyJson } from "./pretty-json.ts";

const APIS = ["echo-alpha", "echo-beta"];
const USAGE = "usage: npm run fetch-spec -- [--proxy URL]  (default: $I6_PROXY_URL or http://127.0.0.1:8080)";

async function main(args: string[]): Promise<number> {
  if (args.includes("--help") || args.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  let proxy = process.env["I6_PROXY_URL"] || "http://127.0.0.1:8080";
  if (args.length > 0) {
    if (args.length !== 2 || args[0] !== "--proxy") {
      console.error(`error: bad arguments: ${args.join(" ")}\n${USAGE}`);
      return 2;
    }
    proxy = args[1] ?? "";
  }
  if (!/^http:\/\/[^/?#]+(\/[^?#]*)?$/.test(proxy)) {
    console.error(`error: proxy must be an http:// URL: ${proxy}`);
    return 2;
  }
  proxy = proxy.replace(/\/+$/, "");

  const session = http2.connect(new URL(proxy).origin);
  session.on("error", () => {}); // connection errors are reported by the request
  try {
    for (const api of APIS) {
      const source = `${proxy}/${api}/openapi.json`;
      const { status, body } = await get(session, new URL(source));
      if (status !== 200) throw new Error(`GET ${source} returned HTTP ${status}`);
      // Strict UTF-8 decoding: invalid bytes fail instead of becoming U+FFFD.
      const text = new TextDecoder("utf-8", { fatal: true }).decode(body);
      const target = new URL(`../../openapi/${api}.openapi.json`, import.meta.url);
      const bytes = Buffer.from(prettyJson(text), "utf8");
      await writeFile(target, bytes);
      console.log(`wrote ${bytes.byteLength} bytes from ${source} to ${fileURLToPath(target)}`);
    }
    return 0;
  } catch (err) {
    console.error(`error: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  } finally {
    session.close();
  }
}

function get(session: http2.ClientHttp2Session, url: URL): Promise<{ status: number; body: Buffer }> {
  return new Promise((resolve, reject) => {
    const stream = session.request({ ":path": url.pathname + url.search });
    let status = 0;
    const chunks: Buffer[] = [];
    stream.on("response", (headers) => (status = Number(headers[":status"])));
    stream.on("data", (chunk: Buffer) => chunks.push(chunk));
    stream.on("end", () => resolve({ status, body: Buffer.concat(chunks) }));
    stream.on("error", (err: Error) => {
      const cause = err.cause instanceof Error ? err.cause : err; // e.g. ECONNREFUSED
      reject(new Error(`HTTP/2 request to ${url.href} failed: ${cause.message}`));
    });
  });
}

process.exitCode = await main(process.argv.slice(2));
