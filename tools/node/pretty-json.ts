// Re-indents a JSON document while preserving key order and number literals
// exactly as served.
//
// `JSON.stringify(JSON.parse(text), null, 2)` is NOT used: JavaScript objects
// enumerate integer-like keys ("200", "400") first in ascending order, so a
// served `{"default": ..., "200": ...}` would be reordered, and numbers would
// be re-rendered (`1.0` -> `1`, large integers rounded). This small parser keeps
// object members as an ordered list and numbers as their source text.
//
// Output format (same bytes as Python's
// `json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`): 2-space indent,
// `"key": value`, `{}`/`[]` for empty containers, non-ASCII unescaped,
// LF line endings, one trailing newline. One known difference: Python
// re-renders floats (`1E+2` -> `100.0`) while this keeps the literal; the
// two agree on integers and on floats already written like `1.5`.

type JsonNode =
  | { readonly kind: "literal"; readonly text: string } // number, true, false, null
  | { readonly kind: "string"; readonly value: string }
  | { readonly kind: "array"; readonly items: readonly JsonNode[] }
  | { readonly kind: "object"; readonly members: readonly (readonly [string, JsonNode])[] };

const NUMBER = /-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/y;
const STRING = /"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"/y;
const WHITESPACE = /[ \t\n\r]*/y;

class Parser {
  private pos = 0;
  private readonly text: string;

  constructor(text: string) {
    this.text = text;
  }

  parseDocument(): JsonNode {
    const node = this.value();
    this.skipWhitespace();
    if (this.pos !== this.text.length) this.fail("unexpected trailing content");
    return node;
  }

  private value(): JsonNode {
    this.skipWhitespace();
    const ch = this.text[this.pos];
    if (ch === "{") return this.object();
    if (ch === "[") return this.array();
    if (ch === '"') return { kind: "string", value: this.string() };
    for (const word of ["true", "false", "null"]) {
      if (this.text.startsWith(word, this.pos)) {
        this.pos += word.length;
        return { kind: "literal", text: word };
      }
    }
    return { kind: "literal", text: this.match(NUMBER, "expected a JSON value") };
  }

  private object(): JsonNode {
    this.pos++; // {
    const members: (readonly [string, JsonNode])[] = [];
    if (this.peekAfterWhitespace() === "}") {
      this.pos++;
      return { kind: "object", members };
    }
    for (;;) {
      this.skipWhitespace();
      const key = this.string();
      this.expect(":");
      members.push([key, this.value()]);
      if (this.expectOneOf(",}") === "}") return { kind: "object", members };
    }
  }

  private array(): JsonNode {
    this.pos++; // [
    const items: JsonNode[] = [];
    if (this.peekAfterWhitespace() === "]") {
      this.pos++;
      return { kind: "array", items };
    }
    for (;;) {
      items.push(this.value());
      if (this.expectOneOf(",]") === "]") return { kind: "array", items };
    }
  }

  private string(): string {
    return JSON.parse(this.match(STRING, "expected a string")) as string;
  }

  private match(pattern: RegExp, message: string): string {
    pattern.lastIndex = this.pos;
    const m = pattern.exec(this.text);
    if (m === null || m[0] === "") this.fail(message);
    this.pos += m[0].length;
    return m[0];
  }

  private expect(ch: string): void {
    if (this.peekAfterWhitespace() !== ch) this.fail(`expected '${ch}'`);
    this.pos++;
  }

  private expectOneOf(chars: string): string {
    const ch = this.peekAfterWhitespace();
    if (ch === undefined || !chars.includes(ch)) this.fail(`expected one of '${chars}'`);
    this.pos++;
    return ch;
  }

  private peekAfterWhitespace(): string | undefined {
    this.skipWhitespace();
    return this.text[this.pos];
  }

  private skipWhitespace(): void {
    WHITESPACE.lastIndex = this.pos;
    WHITESPACE.exec(this.text);
    this.pos = WHITESPACE.lastIndex;
  }

  private fail(message: string): never {
    throw new SyntaxError(`invalid JSON at offset ${this.pos}: ${message}`);
  }
}

function render(node: JsonNode, indent: string, out: string[]): void {
  const inner = `${indent}  `;
  switch (node.kind) {
    case "literal":
      out.push(node.text);
      return;
    case "string":
      out.push(JSON.stringify(node.value));
      return;
    case "array":
      if (node.items.length === 0) {
        out.push("[]");
        return;
      }
      out.push("[");
      node.items.forEach((item, i) => {
        out.push(i === 0 ? `\n${inner}` : `,\n${inner}`);
        render(item, inner, out);
      });
      out.push(`\n${indent}]`);
      return;
    case "object":
      if (node.members.length === 0) {
        out.push("{}");
        return;
      }
      out.push("{");
      node.members.forEach(([key, value], i) => {
        out.push(i === 0 ? `\n${inner}` : `,\n${inner}`, JSON.stringify(key), ": ");
        render(value, inner, out);
      });
      out.push(`\n${indent}}`);
      return;
  }
}

/** Pretty-prints `text` (a JSON document); throws `SyntaxError` if invalid. */
export function prettyJson(text: string): string {
  const out: string[] = [];
  render(new Parser(text).parseDocument(), "", out);
  out.push("\n");
  return out.join("");
}
