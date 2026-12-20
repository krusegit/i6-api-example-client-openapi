import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  Checks,
  codePointCount,
  expectedRepeated,
  expectedReversed,
  reverseCodePoints,
} from "../src/verify.ts";

describe("code point helpers", () => {
  it("counts code points, not UTF-16 units", () => {
    assert.equal("héllo 👋".length, 8);
    assert.equal(codePointCount("héllo 👋"), 7);
    assert.equal(codePointCount(""), 0);
  });

  it("reverses without splitting surrogate pairs", () => {
    assert.equal(reverseCodePoints("héllo 👋"), "👋 olléh");
    assert.equal(reverseCodePoints("abc"), "cba");
    assert.equal(reverseCodePoints(""), "");
  });
});

describe("expected values", () => {
  it("repeats the message by concatenation", () => {
    assert.equal(expectedRepeated("hi", 3), "hihihi");
    assert.equal(expectedRepeated("héllo 👋", 2), "héllo 👋héllo 👋");
    assert.equal(expectedRepeated("x", 0), "");
  });

  it("reverses and optionally uppercases", () => {
    assert.equal(expectedReversed("héllo 👋", true), "👋 OLLÉH");
    assert.equal(expectedReversed("héllo 👋", false), "👋 olléh");
    assert.equal(expectedReversed("straße", true), "ESSARTS");
  });
});

describe("Checks", () => {
  it("collects mismatches", () => {
    const checks = new Checks();
    checks.equal("same", 1, 1);
    checks.equal("differs", "a", "b");
    checks.deepEqual("arrays", ["x", "y"], ["x", "y"]);
    checks.deepEqual("arrays differ", ["x"], ["x", "y"]);
    checks.ok("condition", false, "was false");
    assert.equal(checks.passed, false);
    assert.deepEqual(checks.failures, [
      'differs: expected "b", got "a"',
      'arrays differ: expected ["x","y"], got ["x"]',
      "condition: was false",
    ]);
  });

  it("passes when nothing failed", () => {
    const checks = new Checks();
    checks.equal("n", 2, 2);
    assert.equal(checks.passed, true);
  });
});
