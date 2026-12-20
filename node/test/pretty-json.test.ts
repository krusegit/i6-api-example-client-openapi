import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { describe, it } from "node:test";
import { prettyJson } from "../src/pretty-json.ts";

describe("prettyJson", () => {
  it("indents with two spaces and a trailing newline", () => {
    assert.equal(
      prettyJson('{"a":[1,{"b":null}],"c":{},"d":[]}'),
      '{\n  "a": [\n    1,\n    {\n      "b": null\n    }\n  ],\n  "c": {},\n  "d": []\n}\n',
    );
  });

  it("keeps integer-like keys in served order", () => {
    // JSON.parse + JSON.stringify would move "200" before "default".
    const text = '{"default":1,"200":2,"10":3}';
    assert.equal(
      JSON.stringify(JSON.parse(text)),
      '{"10":3,"200":2,"default":1}',
    );
    assert.equal(prettyJson(text), '{\n  "default": 1,\n  "200": 2,\n  "10": 3\n}\n');
  });

  it("keeps number literals verbatim", () => {
    assert.equal(
      prettyJson("[1.0,18446744073709551615,-2e5,0]"),
      "[\n  1.0,\n  18446744073709551615,\n  -2e5,\n  0\n]\n",
    );
  });

  it("leaves non-ASCII unescaped and normalizes escapes", () => {
    assert.equal(
      prettyJson('{"t":"h\\u00e9llo 👋 \\/ \\"q\\" \\n \\u0001"}'),
      '{\n  "t": "héllo 👋 / \\"q\\" \\n \\u0001"\n}\n',
    );
  });

  it("is idempotent on the committed snapshot", async () => {
    const path = new URL("../../openapi/i6-api.openapi.json", import.meta.url);
    const snapshot = await readFile(path, "utf8");
    assert.equal(prettyJson(snapshot), snapshot);
    assert.equal(prettyJson(JSON.stringify(JSON.parse(snapshot))), snapshot);
  });

  it("rejects invalid JSON", () => {
    for (const bad of ["", "{", '{"a" 1}', "[1,]", "tru", '{"a":1} x', "01"]) {
      assert.throws(() => prettyJson(bad), SyntaxError, bad);
    }
  });
});
