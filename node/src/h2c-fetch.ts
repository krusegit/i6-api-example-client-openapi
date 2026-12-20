// A `fetch`-compatible function that speaks HTTP/2 cleartext with prior
// knowledge (h2c) using the built-in `node:http2` module.
//
// Why this exists: the i6 proxy only accepts HTTP/2 over cleartext TCP and
// answers HTTP/1.x with 505. Node's global `fetch` (undici) negotiates
// HTTP/2 only via TLS ALPN and has no h2c prior-knowledge mode, so it cannot
// talk to the platform at all. openapi-fetch accepts a custom `fetch`
// (`createClient({ fetch })`), which is the supported hook used here.
import http2 from "node:http2";

/** The signature openapi-fetch expects for its `fetch` option. */
export type FetchLike = (input: Request) => Promise<Response>;

export interface H2cFetch {
  readonly fetch: FetchLike;
  /** Closes every HTTP/2 session so the process can exit. */
  close(): Promise<void>;
}

/** Raised when the TCP/HTTP2 connection to the origin cannot be used. */
export class H2cConnectionError extends Error {
  readonly origin: string;
  readonly code: string | undefined;

  constructor(origin: string, cause: unknown) {
    const code = errorCode(cause);
    const detail = cause instanceof Error ? cause.message : String(cause);
    super(`cannot reach ${origin} over HTTP/2 cleartext: ${detail}`, { cause });
    this.name = "H2cConnectionError";
    this.origin = origin;
    this.code = code;
  }
}

// Connection-specific headers are forbidden in HTTP/2 (RFC 9113 §8.2.2).
const FORBIDDEN_REQUEST_HEADERS = new Set([
  "connection",
  "host",
  "keep-alive",
  "proxy-connection",
  "transfer-encoding",
  "upgrade",
]);

// Statuses for which the Fetch standard forbids a response body.
const NULL_BODY_STATUSES = new Set([101, 103, 204, 205, 304]);

/** Creates an h2c fetch with one `ClientHttp2Session` per origin. */
export function createH2cFetch(): H2cFetch {
  const sessions = new Map<string, http2.ClientHttp2Session>();

  function sessionFor(origin: string): http2.ClientHttp2Session {
    const existing = sessions.get(origin);
    if (existing !== undefined && !existing.closed && !existing.destroyed) {
      return existing;
    }
    const session = http2.connect(origin);
    // Without a listener a connection error would crash the process; the
    // error is surfaced through the pending request instead.
    session.on("error", () => sessions.delete(origin));
    session.on("close", () => {
      if (sessions.get(origin) === session) sessions.delete(origin);
    });
    sessions.set(origin, session);
    return session;
  }

  async function h2cFetch(input: Request): Promise<Response> {
    const url = new URL(input.url);
    if (url.protocol !== "http:") {
      throw new TypeError(`h2c fetch only supports http:// URLs, got ${url.protocol}`);
    }
    input.signal.throwIfAborted();
    const body = input.body === null ? null : Buffer.from(await input.arrayBuffer());
    const session = sessionFor(url.origin);
    return send(session, url, input, body);
  }

  async function close(): Promise<void> {
    const open = [...sessions.values()];
    sessions.clear();
    await Promise.all(open.map(closeSession));
  }

  return { fetch: h2cFetch, close };
}

function send(
  session: http2.ClientHttp2Session,
  url: URL,
  input: Request,
  body: Buffer | null,
): Promise<Response> {
  const origin = url.origin;
  return new Promise<Response>((resolve, reject) => {
    let settled = false;
    const fail = (err: unknown): void => {
      if (settled) return;
      settled = true;
      session.off("error", onSessionError);
      const root = rootCause(err);
      reject(isConnectFailure(root) ? new H2cConnectionError(origin, root) : err);
    };
    const onSessionError = (err: Error): void => fail(err);
    session.once("error", onSessionError);

    const headers: http2.OutgoingHttpHeaders = {
      ":method": input.method,
      ":path": `${url.pathname}${url.search}`,
      ":scheme": "http",
      ":authority": url.host,
    };
    input.headers.forEach((value, name) => {
      if (!FORBIDDEN_REQUEST_HEADERS.has(name)) headers[name] = value;
    });

    let stream: http2.ClientHttp2Stream;
    try {
      stream = session.request(headers, { endStream: body === null });
    } catch (err) {
      fail(err);
      return;
    }

    const onAbort = (): void => {
      stream.close(http2.constants.NGHTTP2_CANCEL);
      fail(input.signal.reason);
    };
    input.signal.addEventListener("abort", onAbort, { once: true });

    const chunks: Buffer[] = [];
    let responseHeaders: http2.IncomingHttpHeaders | undefined;
    stream.on("response", (h) => {
      responseHeaders = h;
    });
    stream.on("data", (chunk: Buffer) => chunks.push(chunk));
    stream.on("error", fail);
    stream.on("end", () => {
      input.signal.removeEventListener("abort", onAbort);
      if (responseHeaders === undefined) {
        fail(new Error(`stream to ${origin} ended without response headers`));
        return;
      }
      if (settled) return;
      settled = true;
      session.off("error", onSessionError);
      resolve(toResponse(responseHeaders, Buffer.concat(chunks), input.method));
    });
    if (body !== null) stream.end(body);
  });
}

function toResponse(
  h: http2.IncomingHttpHeaders,
  body: Buffer,
  method: string,
): Response {
  const status = Number(h[":status"]);
  const headers = new Headers();
  for (const [name, value] of Object.entries(h)) {
    if (name.startsWith(":") || value === undefined) continue;
    for (const v of Array.isArray(value) ? value : [value]) headers.append(name, v);
  }
  const noBody = NULL_BODY_STATUSES.has(status) || method === "HEAD";
  return new Response(noBody ? null : body, { status, headers });
}

function closeSession(session: http2.ClientHttp2Session): Promise<void> {
  if (session.closed || session.destroyed) return Promise.resolve();
  return new Promise((resolve) => {
    // A session that never connected may not emit the close callback
    // promptly; destroying it is safe because nothing is pending anymore.
    if (session.connecting) {
      session.destroy();
      resolve();
      return;
    }
    session.close(() => resolve());
  });
}

function errorCode(err: unknown): string | undefined {
  if (typeof err === "object" && err !== null && "code" in err) {
    const code = (err as { code: unknown }).code;
    return typeof code === "string" ? code : undefined;
  }
  return undefined;
}

// When the session dies while a stream is pending, Node rejects the stream
// with ERR_HTTP2_STREAM_CANCEL whose `cause` is the socket error.
function rootCause(err: unknown): unknown {
  if (errorCode(err) === "ERR_HTTP2_STREAM_CANCEL" && err instanceof Error && err.cause !== undefined) {
    return err.cause;
  }
  return err;
}

// Socket-level failures (ECONNREFUSED, ENOTFOUND, ECONNRESET, ...) and
// HTTP/2 session failures (e.g. a peer that does not speak h2c).
function isConnectFailure(err: unknown): boolean {
  const code = errorCode(err);
  if (code === undefined) return false;
  return /^E[A-Z0-9]+$/.test(code) || code === "ERR_HTTP2_ERROR" || code === "ERR_HTTP2_SESSION_ERROR";
}
