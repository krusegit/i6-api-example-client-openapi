// Command-line option handling shared by the CLI and the fetch-spec script.

export const DEFAULT_PROXY_URL = "http://127.0.0.1:8080";
export const PROXY_ENV_VAR = "I6_PROXY_URL";

export type ParsedArgs =
  | { readonly kind: "run"; readonly proxyUrl: string }
  | { readonly kind: "help" }
  | { readonly kind: "error"; readonly message: string };

/**
 * Parses `[--proxy URL | --proxy=URL] [--help]`.
 * The proxy defaults to `$I6_PROXY_URL`, else `http://127.0.0.1:8080`.
 */
export function parseArgs(
  argv: readonly string[],
  env: Readonly<Record<string, string | undefined>>,
): ParsedArgs {
  let proxy: string | undefined;
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--help" || arg === "-h") return { kind: "help" };
    if (arg === "--proxy") {
      const value = argv[i + 1];
      if (value === undefined || value.startsWith("--")) {
        return { kind: "error", message: "--proxy requires a URL argument" };
      }
      proxy = value;
      i++;
    } else if (arg !== undefined && arg.startsWith("--proxy=")) {
      proxy = arg.slice("--proxy=".length);
    } else {
      return { kind: "error", message: `unknown argument: ${String(arg)}` };
    }
  }
  const envValue = env[PROXY_ENV_VAR];
  const raw = proxy ?? (envValue !== undefined && envValue !== "" ? envValue : DEFAULT_PROXY_URL);
  const checked = normalizeProxyUrl(raw);
  return typeof checked === "string"
    ? { kind: "run", proxyUrl: checked }
    : { kind: "error", message: checked.error };
}

/** Validates an `http://host:port` origin and strips any trailing slash. */
export function normalizeProxyUrl(raw: string): string | { error: string } {
  let url: URL;
  try {
    url = new URL(raw);
  } catch {
    return { error: `invalid proxy URL: ${raw}` };
  }
  if (url.protocol !== "http:") {
    return { error: `proxy URL must use http:// (the platform speaks HTTP/2 cleartext): ${raw}` };
  }
  if (url.search !== "" || url.hash !== "") {
    return { error: `proxy URL must not contain a query or fragment: ${raw}` };
  }
  return `${url.origin}${url.pathname}`.replace(/\/+$/, "");
}
