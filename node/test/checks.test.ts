// Fixtures are typed with the generated schema types, so a spec change that
// renames or retypes a field breaks this file at type-check time.
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { checkEcho, checkInfo, checkReverse } from "../src/checks.ts";
import { describeErrorEnvelope } from "../src/error-envelope.ts";
import type {
  EchoAlphaEchoResponse,
  EchoAlphaInfoResponse,
  EchoBetaReverseResponse,
} from "../src/generated/i6-api.ts";

const info: EchoAlphaInfoResponse = {
  name: "echo-alpha",
  version: "0.1.0",
  instance: "abc",
  uptime_ms: 1234,
};

const echo: EchoAlphaEchoResponse = {
  message: "héllo 👋héllo 👋héllo 👋",
  repeated: 3,
  served_by: "echo-alpha",
  instance: "abc",
};

const reversed: EchoBetaReverseResponse = {
  reversed: "👋 OLLÉH",
  tags: ["a", "b"],
  char_count: 7,
  served_by: "echo-beta",
  instance: "def",
};

describe("checkInfo", () => {
  it("accepts a matching info response", () => {
    assert.deepEqual(checkInfo("echo-alpha", info).failures, []);
  });

  it("flags a wrong name and an unsafe uptime", () => {
    const bad = { ...info, name: "echo-beta", uptime_ms: 2 ** 53 };
    assert.equal(checkInfo("echo-alpha", bad).failures.length, 2);
  });
});

describe("checkEcho", () => {
  it("accepts a correct echo of non-ASCII text", () => {
    assert.deepEqual(checkEcho({ message: "héllo 👋", repeat: 3 }, echo).failures, []);
  });

  it("applies the documented default repeat of 1", () => {
    const once = { ...echo, message: "x", repeated: 1 };
    assert.deepEqual(checkEcho({ message: "x" }, once).failures, []);
  });

  it("flags wrong message, count and served_by", () => {
    const bad = { ...echo, message: "nope", repeated: 2, served_by: "echo-beta" };
    assert.equal(checkEcho({ message: "héllo 👋", repeat: 3 }, bad).failures.length, 3);
  });
});

describe("checkReverse", () => {
  it("accepts a code-point reversal, uppercased", () => {
    const request = { text: "héllo 👋", tags: ["a", "b"], uppercase: true };
    assert.deepEqual(checkReverse(request, reversed).failures, []);
  });

  it("flags a UTF-16 count and changed tags", () => {
    const bad = { ...reversed, char_count: "héllo 👋".length, tags: ["a"] };
    const request = { text: "héllo 👋", tags: ["a", "b"], uppercase: true };
    assert.equal(checkReverse(request, bad).failures.length, 2);
  });

  it("does not uppercase when the flag is omitted", () => {
    const lower = { ...reversed, reversed: "👋 olléh", tags: [] };
    assert.deepEqual(checkReverse({ text: "héllo 👋", tags: [] }, lower).failures, []);
  });
});

describe("describeErrorEnvelope", () => {
  it("decodes the platform error envelope", () => {
    const body: unknown = JSON.parse('{"error":{"code":"bad_request","message":"no"}}');
    assert.equal(describeErrorEnvelope(body), "bad_request: no");
  });

  it("returns undefined for anything else", () => {
    for (const body of [undefined, null, "x", {}, { error: "x" }, { error: { code: 1, message: "m" } }]) {
      assert.equal(describeErrorEnvelope(body), undefined);
    }
  });
});
