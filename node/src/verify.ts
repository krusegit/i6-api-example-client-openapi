// Pure verification helpers: no I/O, unit-tested without a network.
//
// Text is handled as Unicode code points (`Array.from`), not UTF-16 code
// units: reversing "👋" by code units would split its surrogate pair and
// produce invalid text, and `"👋".length` is 2 while it is one character.
// Grapheme clusters (e.g. "e" + combining accent, ZWJ emoji sequences) are
// deliberately not used: the spec says "by Unicode scalar value", and for
// well-formed strings code points are exactly the scalar values.

/** Number of Unicode code points in `text`. */
export function codePointCount(text: string): number {
  return Array.from(text).length;
}

/** `text` reversed by Unicode code points. */
export function reverseCodePoints(text: string): string {
  return Array.from(text).reverse().join("");
}

/** What echo-alpha's `repeated` field is expected to contain. */
export function expectedRepeated(message: string, repeat: number): string {
  return message.repeat(repeat);
}

/** What echo-beta's `reversed` field is expected to contain. */
export function expectedReversed(text: string, uppercase: boolean): string {
  const reversed = reverseCodePoints(text);
  return uppercase ? reversed.toUpperCase() : reversed;
}

/** Collects human-readable mismatches; an empty list means success. */
export class Checks {
  readonly failures: string[] = [];

  equal<T>(label: string, actual: T, expected: T): void {
    if (!Object.is(actual, expected)) {
      this.failures.push(`${label}: expected ${show(expected)}, got ${show(actual)}`);
    }
  }

  deepEqual(label: string, actual: readonly unknown[], expected: readonly unknown[]): void {
    const same =
      actual.length === expected.length && actual.every((v, i) => Object.is(v, expected[i]));
    if (!same) {
      this.failures.push(`${label}: expected ${show(expected)}, got ${show(actual)}`);
    }
  }

  ok(label: string, condition: boolean, detail: string): void {
    if (!condition) this.failures.push(`${label}: ${detail}`);
  }

  get passed(): boolean {
    return this.failures.length === 0;
  }
}

function show(value: unknown): string {
  return JSON.stringify(value) ?? String(value);
}
