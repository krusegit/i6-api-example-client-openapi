#!/usr/bin/env node
// Using the i6 platform from TypeScript: calls echo-alpha (info, echo) and
// echo-beta (info, reverse) through the i6 proxy, prints each answer, checks
// it, and shows a typed error. Exit 0 = all matched, 1 = failure, 2 = bad args.
//
//   node main.ts [--proxy URL]   (default: $I6_PROXY_URL or http://127.0.0.1:8080)
//
// Copy this file into your project with `generated/` (types made by
// openapi-typescript from each API's OpenAPI document) and add the
// dependency `openapi-fetch`. See README.md.
import http2 from "node:http2";
import createClient from "openapi-fetch";
import type * as echoAlpha from "./generated/echo-alpha.ts";
import type * as echoBeta from "./generated/echo-beta.ts";

const USAGE = "usage: i6-example [--proxy URL] [--help]  (default: $I6_PROXY_URL or http://127.0.0.1:8080)";

async function main(args: string[]): Promise<number> {
  if (args.includes("--help") || args.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  let proxy = process.env["I6_PROXY_URL"] || "http://127.0.0.1:8080";
  if (args.length > 0) {
    if (args.length !== 2 || args[0] !== "--proxy") return usageError(`bad arguments: ${args.join(" ")}`);
    proxy = args[1] ?? "";
  }
  if (!/^http:\/\/[^/?#]+(\/[^?#]*)?$/.test(proxy)) return usageError(`proxy must be an http:// URL: ${proxy}`);
  proxy = proxy.replace(/\/+$/, "");
  console.log(`i6 proxy: ${proxy} (HTTP/2 cleartext)`);

  // One HTTP/2 cleartext session to the proxy, shared by both clients. The base
  // URL is always <proxy>/<api>; the specs' absolute `servers` URL is not used.
  const session = http2.connect(new URL(proxy).origin);
  session.on("error", () => {}); // connection errors are reported by the request
  const fetch = h2cFetch(session);
  const alpha = createClient<echoAlpha.paths>({ baseUrl: `${proxy}/echo-alpha`, fetch });
  const beta = createClient<echoBeta.paths>({ baseUrl: `${proxy}/echo-beta`, fetch });

  try {
    const alphaInfo = ok("echo-alpha info", await alpha.GET("/info"));
    show("echo-alpha info", alphaInfo);
    expect("echo-alpha info: name", alphaInfo.name, "echo-alpha");

    const echoRequest: echoAlpha.EchoRequest = { message: "hello i6 ", repeat: 3 };
    const echoed = ok("echo-alpha echo", await alpha.POST("/echo", { body: echoRequest }));
    show("echo-alpha echo", echoed);
    expect("echo-alpha echo: message", echoed.message, "hello i6 hello i6 hello i6 ");
    expect("echo-alpha echo: repeated", echoed.repeated, 3);

    const betaInfo = ok("echo-beta info", await beta.GET("/info"));
    show("echo-beta info", betaInfo);
    expect("echo-beta info: name", betaInfo.name, "echo-beta");

    const reverseRequest: echoBeta.ReverseRequest = { text: "hello from i6", tags: ["example", "http2"], uppercase: true };
    const reversed = ok("echo-beta reverse", await beta.POST("/reverse", { body: reverseRequest }));
    show("echo-beta reverse", reversed);
    expect("echo-beta reverse: reversed", reversed.reversed, "6I MORF OLLEH");
    expect("echo-beta reverse: tags", reversed.tags, ["example", "http2"]);

    // `repeat: 0` type-checks (TypeScript has no integer ranges) but breaks the
    // spec's `minimum: 1`: the server answers 400 and `error` is the generated `ApiError`.
    const { data, error, response } = await alpha.POST("/echo", { body: { message: "hello i6 ", repeat: 0 } });
    if (error === undefined) throw new Error(`echo with repeat 0: expected an error, got ${JSON.stringify(data)}`);
    console.log(`\n== echo-alpha echo with repeat 0 -> HTTP ${response.status}`);
    console.log(`code: ${error.code}\nmessage: ${error.message}`);
    expect("error demo: HTTP status", response.status, 400);
    expect("error demo: code", error.code, "bad_request");
  } catch (err) {
    console.error(`error: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  } finally {
    session.close();
  }
  console.log(`\nall checks passed against ${proxy}`);
  return 0;
}

/** The `data` of a successful call; otherwise throws its HTTP status and error body. */
function ok<T>(call: string, result: { data?: T; error?: unknown; response: Response }): T {
  if (result.data === undefined) {
    throw new Error(`${call}: HTTP ${result.response.status} ${JSON.stringify(result.error)}`);
  }
  return result.data;
}

function show(label: string, value: unknown): void {
  console.log(`\n== ${label}\n${JSON.stringify(value, null, 2)}`);
}

function expect(what: string, actual: unknown, expected: unknown): void {
  const [a, e] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (a !== e) throw new Error(`${what} is ${a}, expected ${e}`);
}

function usageError(message: string): number {
  console.error(`error: ${message}\n${USAGE}`);
  return 2;
}

/**
 * A `fetch` for openapi-fetch over an HTTP/2 cleartext session. The i6 proxy
 * speaks only HTTP/2 with prior knowledge (HTTP/1.1 gets 505), and Node's
 * built-in fetch does HTTP/2 only over TLS, so requests go through node:http2.
 */
function h2cFetch(session: http2.ClientHttp2Session) {
  return async (request: Request): Promise<Response> => {
    const url = new URL(request.url);
    const headers: http2.OutgoingHttpHeaders = { ":method": request.method, ":path": url.pathname + url.search };
    request.headers.forEach((value, name) => (headers[name] = value));
    const body = request.body === null ? null : Buffer.from(await request.arrayBuffer());
    return new Promise((resolve, reject) => {
      const stream = session.request(headers, { endStream: body === null });
      const responseHeaders = new Headers();
      let status = 0;
      const chunks: Buffer[] = [];
      stream.on("response", (h) => {
        status = Number(h[":status"]);
        for (const [name, value] of Object.entries(h)) {
          if (!name.startsWith(":") && value !== undefined) responseHeaders.append(name, String(value));
        }
      });
      stream.on("data", (chunk: Buffer) => chunks.push(chunk));
      stream.on("end", () => {
        const content = chunks.length === 0 ? null : Buffer.concat(chunks);
        resolve(new Response(content, { status, headers: responseHeaders }));
      });
      stream.on("error", (err: Error) => {
        const cause = err.cause instanceof Error ? err.cause : err; // e.g. ECONNREFUSED
        reject(new Error(`HTTP/2 request to ${request.url} failed: ${cause.message}`));
      });
      if (body !== null) stream.end(body);
    });
  };
}

process.exitCode = await main(process.argv.slice(2));
