import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { it } from "node:test";
import { prettyJson } from "./pretty-json.ts";

it("keeps key order and number literals as served", () => {
  // JSON.parse + JSON.stringify would move "200" first and print 1.0 as 1.
  assert.equal(prettyJson('{"default":1.0,"200":[],"x":{}}'), '{\n  "default": 1.0,\n  "200": [],\n  "x": {}\n}\n');
});

it("is idempotent on the committed snapshots", async () => {
  for (const api of ["echo-alpha", "echo-beta"]) {
    const snapshot = await readFile(new URL(`../../openapi/${api}.openapi.json`, import.meta.url), "utf8");
    assert.equal(prettyJson(JSON.stringify(JSON.parse(snapshot))), snapshot);
  }
});

it("rejects invalid JSON", () => {
  for (const bad of ["", "{", "[1,]", '{"a":1} x', "01"]) assert.throws(() => prettyJson(bad), SyntaxError, bad);
});
