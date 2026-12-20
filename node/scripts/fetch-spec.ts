// Downloads `<proxy>/openapi.json` over h2c and writes it, pretty-printed,
// to `../openapi/i6-api.openapi.json` (the repository snapshot). The proxy
// serves compact JSON; the snapshot is re-indented (2 spaces, key order and
// number literals preserved, LF, trailing newline) so diffs stay readable.
//
//   npm run fetch-spec -- [--proxy URL]
import { mkdir, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { createH2cFetch, H2cConnectionError } from "../src/h2c-fetch.ts";
import { prettyJson } from "../src/pretty-json.ts";
import { parseArgs, PROXY_ENV_VAR } from "../src/options.ts";

const SNAPSHOT_DIR = new URL("../../openapi/", import.meta.url);
const SNAPSHOT_FILE = new URL("i6-api.openapi.json", SNAPSHOT_DIR);

async function main(): Promise<number> {
  const args = parseArgs(process.argv.slice(2), process.env);
  if (args.kind === "help") {
    console.log(`usage: npm run fetch-spec -- [--proxy URL]  (default: $${PROXY_ENV_VAR} or http://127.0.0.1:8080)`);
    return 0;
  }
  if (args.kind === "error") {
    console.error(`error: ${args.message}`);
    return 2;
  }

  const source = `${args.proxyUrl}/openapi.json`;
  const h2c = createH2cFetch();
  try {
    const response = await h2c.fetch(new Request(source));
    if (response.status !== 200) {
      console.error(`error: GET ${source} returned HTTP ${response.status}`);
      return 1;
    }
    // Strict UTF-8 decoding: invalid bytes fail instead of becoming U+FFFD.
    const body = new TextDecoder("utf-8", { fatal: true }).decode(await response.arrayBuffer());
    const bytes = Buffer.from(prettyJson(body), "utf8");
    await mkdir(SNAPSHOT_DIR, { recursive: true });
    await writeFile(SNAPSHOT_FILE, bytes);
    console.log(`wrote ${bytes.byteLength} bytes from ${source} to ${fileURLToPath(SNAPSHOT_FILE)}`);
    return 0;
  } catch (err) {
    if (err instanceof H2cConnectionError) {
      console.error(`error: ${err.message}`);
      console.error("is the i6 platform running? (pass --proxy URL or set I6_PROXY_URL)");
      return 1;
    }
    throw err;
  } finally {
    await h2c.close();
  }
}

process.exitCode = await main();
