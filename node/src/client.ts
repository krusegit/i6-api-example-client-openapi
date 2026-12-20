// Typed i6 API client: openapi-fetch over the generated `paths` type, with
// the h2c adapter plugged into openapi-fetch's supported `fetch` option.
import createClient, { type Client } from "openapi-fetch";
import type { paths } from "./generated/i6-api.ts";
import { createH2cFetch } from "./h2c-fetch.ts";

export interface I6Client {
  readonly api: Client<paths>;
  /** Closes the underlying HTTP/2 session(s). */
  close(): Promise<void>;
}

/**
 * The spec has no `servers` entry, so the base URL always comes from the
 * caller (`--proxy` / `I6_PROXY_URL`).
 */
export function createI6Client(proxyUrl: string): I6Client {
  const h2c = createH2cFetch();
  const api = createClient<paths>({ baseUrl: proxyUrl, fetch: h2c.fetch });
  return { api, close: () => h2c.close() };
}
