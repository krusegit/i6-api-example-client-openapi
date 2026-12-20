#!/usr/bin/env node
// Using the i6 platform from TypeScript: calls echo-alpha `echo` and echo-beta
// `transform` through the i6 proxy, then provokes five typed errors. Every answer
// is printed and checked. Exit 0 = all matched, 1 = failure, 2 = bad arguments.
//
//   node main.ts [BASE_URL]   (default: $I6_BASE_URL or https://localhost:8443)
//
// Copy this file into your project with `generated/` (types made by
// openapi-typescript from each API's OpenAPI document) and add the
// dependency `openapi-fetch`. See README.md.
import createClient from "openapi-fetch";
import type * as echoAlpha from "./generated/echo-alpha.ts";
import type * as echoBeta from "./generated/echo-beta.ts";

const USAGE = "usage: i6-example [BASE_URL] [--help]  (default: $I6_BASE_URL or https://localhost:8443)";

async function main(args: string[]): Promise<number> {
  if (args.includes("--help") || args.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  if (args.length > 1) return usageError(`expected at most one argument, got ${args.length}`);
  const base = (args[0] ?? (process.env["I6_BASE_URL"] || "https://localhost:8443")).replace(/\/+$/, "");
  if (!/^https?:\/\/[^/?#]+(\/[^?#]*)?$/.test(base)) return usageError(`not an http:// or https:// URL: ${base}`);
  console.log(`i6 base URL: ${base}`);

  // openapi-fetch uses Node's global fetch. The base URL is always <base>/<api>;
  // the documents' `servers` URL is not used.
  const alpha = createClient<echoAlpha.paths>({ baseUrl: `${base}/echo-alpha` });
  const beta = createClient<echoBeta.paths>({ baseUrl: `${base}/echo-beta` });

  try {
    section("echo (plain)"); // `style` omitted: the server applies its default, plain
    const plain: echoAlpha.EchoRequest = { message: "hello i6 ", repeat: 3 };
    const echoed = ok(await alpha.POST("/echo", { body: plain }));
    console.log(`message: ${JSON.stringify(echoed.message)}\nrepeated: ${echoed.repeated}\nstyle: ${echoed.style}`);
    expect("message", echoed.message, "hello i6 hello i6 hello i6 ");
    expect("repeated", echoed.repeated, 3);
    expect("style", echoed.style, "plain");

    section("echo (style: shout)"); // EchoStyle is the string union "plain" | "shout" | "whisper"
    const shout: echoAlpha.EchoRequest = { message: "hello i6", repeat: 2, style: "shout" };
    const shouted = ok(await alpha.POST("/echo", { body: shout }));
    console.log(`message: ${JSON.stringify(shouted.message)}\nstyle: ${shouted.style}`);
    expect("message", shouted.message, "HELLO I6HELLO I6");
    expect("style", shouted.style, "shout");

    section("transform"); // each step is one member of the generated `Transform` union
    const steps: echoBeta.Transform[] = [
      { case: { style: "title" } },
      { replace: { from: "World", to: "There" } },
      { reverse: {} },
      { truncate: { max_chars: 5 } },
    ];
    const transformRequest: echoBeta.TransformRequest = { text: "hello world", steps };
    const transformed = ok(await beta.POST("/transform", { body: transformRequest }));
    console.log(`result: ${JSON.stringify(transformed.result)}`);
    for (const applied of transformed.applied) {
      const { step_index, kind, step, output } = applied;
      console.log(`  [${step_index}] ${kind}: ${describe(step)} -> ${JSON.stringify(output)}`);
    }
    console.log(`stats: ${Object.entries(transformed.stats).map(([k, v]) => `${k}=${v}`).join(" ")}`);
    expect("result", transformed.result, "erehT");
    expect("applied steps", transformed.applied.length, 4);
    expect("applied outputs", transformed.applied.map((a) => a.output), ["Hello World", "Hello There", "erehT olleH", "erehT"]);
    expect("applied kinds", transformed.applied.map((a) => a.kind), ["case", "replace", "reverse", "truncate"]);
    expect("applied steps echoed", transformed.applied.map((a) => a.step), steps);
    expect("stats", [transformed.stats["chars_in"], transformed.stats["chars_out"], transformed.stats["steps"]], [11, 5, 4]);

    // openapi-fetch types `error` as the union of every error body of the
    // operation, including the 4XX/5XX fallback `ApiError` whose `code` is a
    // plain `string`. Comparing `code` therefore leaves `X | ApiError`; an `in`
    // check on the variant's own field narrows it to `X`.
    section("error: ForbiddenWord");
    const forbiddenRequest: echoAlpha.EchoRequest = { message: "top secret plan" };
    const forbidden = failed(await alpha.POST("/echo", { body: forbiddenRequest }), 422);
    if (forbidden.code !== "ForbiddenWord" || !("word" in forbidden)) throw unexpected(forbidden);
    console.log(`word: ${forbidden.word}`);
    expect("word", forbidden.word, "secret");

    // `retryable` (x-i6-error) is not in the generated types, and openapi-fetch never retries.
    section("error: QuotaExceeded");
    const quotaRequest: echoAlpha.EchoRequest = { message: "trigger:quota" };
    const quotaResult = await alpha.POST("/echo", { body: quotaRequest });
    const quota = failed(quotaResult, 429);
    if (quota.code !== "QuotaExceeded" || !("retry_after_ms" in quota)) throw unexpected(quota);
    // Declared as `"Retry-After": number` for the 429, but read from the plain `Response` as text.
    const retryAfter = quotaResult.response.headers.get("retry-after");
    console.log(`retry_after_ms: ${quota.retry_after_ms}\nRetry-After: ${retryAfter}`);
    expect("retry_after_ms", quota.retry_after_ms, 1000);
    expect("Retry-After", retryAfter, "1");

    section("error: ValidationError"); // repeat 101 type-checks: `maximum: 100` is not in the types
    const tooManyRepeats: echoAlpha.EchoRequest = { message: "hello i6 ", repeat: 101 };
    const invalid = failed(await alpha.POST("/echo", { body: tooManyRepeats }), 400);
    if (invalid.code !== "ValidationError" || !("field" in invalid)) throw unexpected(invalid);
    console.log(`field: ${invalid.field}\nreason: ${invalid.reason}`);
    expect("field", invalid.field, "repeat");

    section("error: TooManySteps");
    const seventeen: echoBeta.TransformRequest = { text: "x", steps: Array.from({ length: 17 }, () => ({ reverse: {} })) };
    const tooMany = failed(await beta.POST("/transform", { body: seventeen }), 400);
    if (tooMany.code !== "TooManySteps" || !("max" in tooMany)) throw unexpected(tooMany);
    console.log(`max: ${tooMany.max}`);
    expect("max", tooMany.max, 16);

    section("error: EmptyPattern");
    const emptyPattern: echoBeta.TransformRequest = { text: "x", steps: [{ replace: { from: "", to: "y" } }] };
    const empty = failed(await beta.POST("/transform", { body: emptyPattern }), 422);
    if (empty.code !== "EmptyPattern" || !("step_index" in empty)) throw unexpected(empty);
    console.log(`step_index: ${empty.step_index}`);
    expect("step_index", empty.step_index, 0);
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

/** The `data` of a successful call; otherwise throws its HTTP status and error body. */
function ok<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.data === undefined) throw new Error(`HTTP ${result.response.status} ${JSON.stringify(result.error)}`);
  return result.data;
}

/** The `error` of a failed call, after printing it and checking the HTTP status. */
function failed<E extends { code: string; message: string }>(
  result: { data?: unknown; error?: E; response: Response },
  status: number,
): E {
  const { data, error, response } = result;
  if (error === undefined) throw new Error(`expected HTTP ${status}, got ${response.status} ${JSON.stringify(data)}`);
  // The error type is also sent as the `x-amzn-errortype` header. openapi-typescript
  // types it per status (`"ForbiddenWord" | "OutputTooLarge"` in
  // `operations["echo"]["responses"][422]["headers"]`), but openapi-fetch hands
  // back the plain `Response`, so `get` returns `string | null`.
  const errorType = response.headers.get("x-amzn-errortype");
  console.log(`HTTP ${response.status}\nx-amzn-errortype: ${errorType}\ncode: ${error.code}\nmessage: ${error.message}`);
  expect("HTTP status", response.status, status);
  expect("x-amzn-errortype", errorType, error.code);
  return error;
}

function unexpected(error: { code: string }): Error {
  return new Error(`unexpected error body ${JSON.stringify(error)}`);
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
