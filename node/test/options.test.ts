import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { DEFAULT_PROXY_URL, normalizeProxyUrl, parseArgs } from "../src/options.ts";

describe("parseArgs", () => {
  it("defaults to the standard proxy URL", () => {
    assert.deepEqual(parseArgs([], {}), { kind: "run", proxyUrl: DEFAULT_PROXY_URL });
  });

  it("uses I6_PROXY_URL when set and non-empty", () => {
    assert.deepEqual(parseArgs([], { I6_PROXY_URL: "http://localhost:9000/" }), {
      kind: "run",
      proxyUrl: "http://localhost:9000",
    });
    assert.deepEqual(parseArgs([], { I6_PROXY_URL: "" }), {
      kind: "run",
      proxyUrl: DEFAULT_PROXY_URL,
    });
  });

  it("prefers --proxy over the environment", () => {
    const env = { I6_PROXY_URL: "http://localhost:9000" };
    assert.deepEqual(parseArgs(["--proxy", "http://127.0.0.1:18080"], env), {
      kind: "run",
      proxyUrl: "http://127.0.0.1:18080",
    });
    assert.deepEqual(parseArgs(["--proxy=http://127.0.0.1:1"], env), {
      kind: "run",
      proxyUrl: "http://127.0.0.1:1",
    });
  });

  it("reports help and errors", () => {
    assert.deepEqual(parseArgs(["--help"], {}), { kind: "help" });
    assert.equal(parseArgs(["--proxy"], {}).kind, "error");
    assert.equal(parseArgs(["--bogus"], {}).kind, "error");
    assert.equal(parseArgs(["--proxy", "https://x"], {}).kind, "error");
  });
});

describe("normalizeProxyUrl", () => {
  it("keeps a path prefix and strips trailing slashes", () => {
    assert.equal(normalizeProxyUrl("http://h:1/base/"), "http://h:1/base");
  });

  it("rejects malformed URLs", () => {
    assert.deepEqual(normalizeProxyUrl("not a url"), { error: "invalid proxy URL: not a url" });
    assert.ok(typeof normalizeProxyUrl("http://h/?q=1") === "object");
  });
});
