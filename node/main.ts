#!/usr/bin/env node
// Using the i6 platform from TypeScript: calls echo-alpha `echo` and echo-beta
// `transform` through the i6 proxy, then provokes seven typed errors. Every answer
// is printed and checked. Exit 0 = all matched, 1 = failure, 2 = bad arguments.
//
//   node main.ts [BASE_URL]   (default: $I6_BASE_URL or https://localhost:8443)
//
// Copy this file into your project with `generated/` (one fetch client per API,
// made by orval from each API's OpenAPI document). No runtime dependencies: the
// generated code calls Node's global fetch. See README.md.
import * as echoAlpha from "./generated/echo-alpha.ts";
import * as echoBeta from "./generated/echo-beta.ts";

const USAGE = "usage: i6-example [BASE_URL] [--help]  (default: $I6_BASE_URL or https://localhost:8443)";

/**
 * orval's fetch clients call `fetch` with the operation's path (`/echo`). Each
 * client factory takes the `fetch` to use; this one puts `root` in front.
 */
const fetchAt = (root: string): typeof fetch => (path, init) => fetch(`${root}${String(path)}`, init);

async function main(args: string[]): Promise<number> {
  if (args.includes("--help") || args.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  if (args.length > 1) return usageError(`expected at most one argument, got ${args.length}`);
  const base = (args[0] ?? (process.env["I6_BASE_URL"] || "https://localhost:8443")).replace(/\/+$/, "");
  if (!/^https?:\/\/[^/?#]+(\/[^?#]*)?$/.test(base)) return usageError(`not an http:// or https:// URL: ${base}`);
  console.log(`i6 base URL: ${base}`);

  // The base URL is always <base>/<api>; the documents' `servers` URL is not used.
  const alpha = echoAlpha.getEchoAlpha(fetchAt(`${base}/echo-alpha`));
  const beta = echoBeta.getEchoBeta(fetchAt(`${base}/echo-beta`));

  // Every call returns `{ data, status, headers }`, a union with one member per
  // declared status: checking `status` narrows `data` to that status's schema.
  try {
    section("echo (plain)"); // `style` omitted: the server applies its default, plain
    const plain = await alpha.echo({ message: "hello i6 ", repeat: 3 });
    if (plain.status !== 200) throw unexpected(plain, 200);
    const echoed = plain.data;
    console.log(`message: ${JSON.stringify(echoed.message)}\nrepeated: ${echoed.repeated}\nstyle: ${echoed.style}`);
    expect("message", echoed.message, "hello i6 hello i6 hello i6 ");
    expect("repeated", echoed.repeated, 3);
    expect("style", echoed.style, echoAlpha.EchoStyle.plain);

    section("echo (style: shout)"); // EchoStyle: a const object plus the union "plain" | "shout" | "whisper"
    const shout = await alpha.echo({ message: "hello i6", repeat: 2, style: echoAlpha.EchoStyle.shout });
    if (shout.status !== 200) throw unexpected(shout, 200);
    console.log(`message: ${JSON.stringify(shout.data.message)}\nstyle: ${shout.data.style}`);
    expect("message", shout.data.message, "HELLO I6HELLO I6");
    expect("style", shout.data.style, "shout");

    section("transform"); // each step is one member of the generated `Transform` union
    const steps: echoBeta.Transform[] = [
      { case: { style: echoBeta.CaseStyle.title } },
      { replace: { from: "World", to: "There" } },
      { reverse: {} },
      { truncate: { max_chars: 5 } },
    ];
    const transform = await beta.transform({ text: "hello world", steps });
    if (transform.status !== 200) throw unexpected(transform, 200);
    const { result, applied, stats } = transform.data;
    console.log(`result: ${JSON.stringify(result)}`);
    for (const { step_index, kind, step, output } of applied) {
      console.log(`  [${step_index}] ${kind}: ${describe(step)} -> ${JSON.stringify(output)}`);
    }
    console.log(`stats: ${Object.entries(stats).map(([k, v]) => `${k}=${v}`).join(" ")}`);
    expect("result", result, "erehT");
    expect("applied outputs", applied.map((a) => a.output), ["Hello World", "Hello There", "erehT olleH", "erehT"]);
    expect("applied kinds", applied.map((a) => a.kind), ["case", "replace", "reverse", "truncate"]);
    expect("applied steps echoed", applied.map((a) => a.step), steps);
    expect("stats", [stats["chars_in"], stats["chars_out"], stats["steps"]], [11, 5, 4]);

    section("error: ForbiddenWord"); // 422 -> `data: ForbiddenWord`, no `in` check or cast
    const forbidden = await alpha.echo({ message: "top secret plan" });
    if (forbidden.status !== 422) throw unexpected(forbidden, 422);
    printError(forbidden);
    console.log(`word: ${forbidden.data.word}`);
    expect("word", forbidden.data.word, "secret");

    // `retryable` (x-i6-error) is not in the generated code, and nothing retries.
    section("error: QuotaExceeded");
    const quota = await alpha.echo({ message: "trigger:quota" });
    if (quota.status !== 429) throw unexpected(quota, 429);
    printError(quota);
    // Declared as a required integer header, but `headers` is a plain `Headers`: text or null.
    const retryAfter = quota.headers.get("retry-after");
    console.log(`retry_after_ms: ${quota.data.retry_after_ms}\nRetry-After: ${retryAfter}`);
    expect("retry_after_ms", quota.data.retry_after_ms, 1000);
    expect("Retry-After", retryAfter, "1");

    section("error: ValidationError (repeat)"); // repeat 0 type-checks: `minimum: 1` is only JSDoc
    const zero = await alpha.echo({ message: "m", repeat: 0 });
    if (zero.status !== 400) throw unexpected(zero, 400);
    printError(zero);
    console.log(`field: ${zero.data.field}\nreason: ${zero.data.reason}`);
    expect("field", zero.data.field, "repeat");
    expect("reason", zero.data.reason, "must be at least 1, got 0");

    section("error: ValidationError (steps)"); // `maxItems: 16` is only JSDoc
    const seventeen = await beta.transform({ text: "x", steps: Array.from({ length: 17 }, () => ({ reverse: {} })) });
    if (seventeen.status !== 400) throw unexpected(seventeen, 400);
    printError(seventeen);
    console.log(`field: ${seventeen.data.field}\nreason: ${seventeen.data.reason}`);
    expect("field", seventeen.data.field, "steps");
    expect("reason", seventeen.data.reason, "must have at most 16 items");

    section("error: ValidationError (empty pattern)"); // `from: ""` is sent; nothing checks it locally
    const empty = await beta.transform({ text: "x", steps: [{ replace: { from: "", to: "x" } }] });
    if (empty.status !== 400) throw unexpected(empty, 400);
    printError(empty);
    console.log(`field: ${empty.data.field}\nreason: ${empty.data.reason}`);
    expect("field", empty.data.field, "steps[0].replace.from");

    section("error: ResultTooLarge");
    const huge = await beta.transform({
      text: "a".repeat(200),
      steps: [{ reverse: {} }, { replace: { from: "a", to: "b".repeat(64) } }],
    });
    if (huge.status !== 422) throw unexpected(huge, 422);
    printError(huge);
    console.log(`step_index: ${huge.data.step_index}\nmax_chars: ${huge.data.max_chars}`);
    expect("step_index", huge.data.step_index, 1);
    expect("max_chars", huge.data.max_chars, 10000);

    // `info` declares no 400, so the proxy's answer to `/echo-alpha//info`
    // (empty path segment) is the `4XX` fallback: `data: UnknownError`, an open
    // object whose extra members are `unknown` and read by index.
    section("error: UnknownError (undeclared 400)");
    const slash = await echoAlpha.getEchoAlpha(fetchAt(`${base}/echo-alpha/`)).info();
    if (slash.status !== 400) throw unexpected(slash, 400);
    printError(slash);
    console.log(`field: ${JSON.stringify(slash.data["field"])}\nreason: ${String(slash.data["reason"])}`);
    expect("code", slash.data.code, "ValidationError");
    expect("field", slash.data["field"], "");
    expect("reason", slash.data["reason"], "empty path segment");
  } catch (err) {
    console.error(`error: ${describeError(err, base)}`);
    return 1;
  }
  console.log(`\nall checks passed against ${base}`);
  return 0;
}

/** One `Transform` step as text; `in` narrows the union to the one key it has. */
function describe(step: echoBeta.Transform): string {
  if ("reverse" in step) return "reverse";
  if ("case" in step) return `case ${step.case.style}`;
  if ("replace" in step) return `replace ${JSON.stringify(step.replace.from)} with ${JSON.stringify(step.replace.to)}`;
  return `truncate to ${step.truncate.max_chars}`;
}

/**
 * Prints an error response and checks its `x-amzn-errortype` header against
 * `code`. The header is declared per status (`"ForbiddenWord"` on the 422), but
 * orval types every response's `headers` as a plain `Headers`.
 */
function printError(response: { status: number; data: { code: string; message: string }; headers: Headers }): void {
  const { status, data, headers } = response;
  const errorType = headers.get("x-amzn-errortype");
  console.log(`HTTP ${status}\nx-amzn-errortype: ${errorType}\ncode: ${data.code}\nmessage: ${data.message}`);
  expect("x-amzn-errortype", errorType, data.code);
}

function unexpected(response: { status: number; data: unknown }, expected: number): Error {
  return new Error(`expected HTTP ${expected}, got ${response.status} ${JSON.stringify(response.data)}`);
}

function section(title: string): void {
  console.log(`\n== ${title}`);
}

function expect(what: string, actual: unknown, expected: unknown): void {
  const [a, e] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (a !== e) throw new Error(`${what} is ${a}, expected ${e}`);
}

/**
 * The message of a failed check, or why fetch failed: its TypeError("fetch
 * failed") carries the reason as `cause` ("bad port", a TLS error, or an
 * AggregateError with an empty message and code ECONNREFUSED).
 */
function describeError(err: unknown, base: string): string {
  if (!(err instanceof Error)) return String(err);
  const cause = err.cause;
  if (!(cause instanceof Error)) return err.message;
  const code = "code" in cause ? String(cause.code) : "";
  return `cannot reach ${base}: ${cause.message || code}`;
}

function usageError(message: string): number {
  console.error(`error: ${message}\n${USAGE}`);
  return 2;
}

process.exitCode = await main(process.argv.slice(2));
