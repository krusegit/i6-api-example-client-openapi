#!/usr/bin/env node
// i6-example: calls echo-alpha and echo-beta through the i6 proxy using only
// code generated from the platform's OpenAPI document, verifies the results
// and demonstrates error handling.
//
//   i6-example [--proxy URL]      (default: $I6_PROXY_URL or http://127.0.0.1:8080)
import { checkEcho, checkInfo, checkReverse, ECHO_ALPHA, ECHO_BETA } from "./checks.ts";
import { createI6Client } from "./client.ts";
import { describeErrorEnvelope } from "./error-envelope.ts";
import type {
  EchoAlphaEchoRequest,
  EchoBetaReverseRequest,
} from "./generated/i6-api.ts";
import { H2cConnectionError } from "./h2c-fetch.ts";
import { DEFAULT_PROXY_URL, parseArgs, PROXY_ENV_VAR } from "./options.ts";
import type { Checks } from "./verify.ts";

const USAGE = `usage: i6-example [--proxy URL]
  --proxy URL   i6 proxy origin (default: $${PROXY_ENV_VAR} or ${DEFAULT_PROXY_URL})`;

/** A call returned something other than what the example expects. */
class UnexpectedOutcome extends Error {
  override name = "UnexpectedOutcome";
}

interface CallResult<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

/** Returns `data` of a successful call, else throws with status and body. */
function expectData<T>(label: string, result: CallResult<T>): T {
  if (result.data !== undefined) return result.data;
  const detail = describeErrorEnvelope(result.error) ?? JSON.stringify(result.error ?? null);
  throw new UnexpectedOutcome(`${label}: HTTP ${result.response.status} (${detail})`);
}

function report(checks: Checks, failures: string[]): void {
  failures.push(...checks.failures);
  console.log(`  checks: ${checks.passed ? "ok" : `FAILED (${checks.failures.length})`}`);
}

async function run(proxyUrl: string): Promise<number> {
  console.log(`i6 proxy: ${proxyUrl} (HTTP/2 cleartext)`);
  const { api, close } = createI6Client(proxyUrl);
  const failures: string[] = [];
  try {
    console.log(`\n[${ECHO_ALPHA}] GET /echo-alpha/info`);
    const alphaInfo = expectData("echo-alpha.info", await api.GET("/echo-alpha/info"));
    console.log(`  ${alphaInfo.name} ${alphaInfo.version} instance=${alphaInfo.instance} uptime=${alphaInfo.uptime_ms}ms`);
    report(checkInfo(ECHO_ALPHA, alphaInfo), failures);

    const echoRequest: EchoAlphaEchoRequest = { message: "héllo 👋", repeat: 3 };
    console.log(`\n[${ECHO_ALPHA}] POST /echo-alpha/echo ${JSON.stringify(echoRequest)}`);
    const echo = expectData("echo-alpha.echo", await api.POST("/echo-alpha/echo", { body: echoRequest }));
    console.log(`  message=${JSON.stringify(echo.message)} repeated=${echo.repeated}`);
    console.log(`  served_by=${echo.served_by} instance=${echo.instance}`);
    report(checkEcho(echoRequest, echo), failures);

    console.log(`\n[${ECHO_BETA}] GET /echo-beta/info`);
    const betaInfo = expectData("echo-beta.info", await api.GET("/echo-beta/info"));
    console.log(`  ${betaInfo.name} ${betaInfo.version} instance=${betaInfo.instance} uptime=${betaInfo.uptime_ms}ms`);
    report(checkInfo(ECHO_BETA, betaInfo), failures);

    const reverseRequest: EchoBetaReverseRequest = {
      text: "héllo 👋",
      tags: ["demo", "ünïcode"],
      uppercase: true,
    };
    console.log(`\n[${ECHO_BETA}] POST /echo-beta/reverse ${JSON.stringify(reverseRequest)}`);
    const reversed = expectData(
      "echo-beta.reverse",
      await api.POST("/echo-beta/reverse", { body: reverseRequest }),
    );
    console.log(`  reversed=${JSON.stringify(reversed.reversed)} char_count=${reversed.char_count}`);
    console.log(`  tags=${JSON.stringify(reversed.tags)} served_by=${reversed.served_by} instance=${reversed.instance}`);
    report(checkReverse(reverseRequest, reversed), failures);

    await demonstrateError(api, failures);
  } catch (err) {
    if (err instanceof H2cConnectionError) {
      console.error(`\nerror: ${err.message}`);
      console.error(`is the i6 platform running? (pass --proxy URL or set ${PROXY_ENV_VAR})`);
      return 1;
    }
    if (err instanceof UnexpectedOutcome) {
      failures.push(err.message);
    } else {
      throw err;
    }
  } finally {
    await close();
  }

  if (failures.length > 0) {
    console.error(`\nFAILED: ${failures.length} unexpected outcome(s):`);
    for (const f of failures) console.error(`  - ${f}`);
    return 1;
  }
  console.log("\nall checks passed");
  return 0;
}

/** `repeat: 0` satisfies the schema (`minimum: 0`) but the API rejects it. */
async function demonstrateError(
  api: ReturnType<typeof createI6Client>["api"],
  failures: string[],
): Promise<void> {
  const badRequest: EchoAlphaEchoRequest = { message: "héllo", repeat: 0 };
  console.log(`\n[error demo] POST /echo-alpha/echo ${JSON.stringify(badRequest)}`);
  const { data, error, response } = await api.POST("/echo-alpha/echo", { body: badRequest });
  // `error` is typed `undefined` because the spec declares no error
  // responses; widen it to `unknown` to inspect what openapi-fetch parsed.
  const body: unknown = error;
  const described = describeErrorEnvelope(body);
  console.log(`  HTTP ${response.status} ${JSON.stringify(body)}`);
  if (data !== undefined) {
    failures.push(`error demo: expected HTTP 400, got ${response.status} with data`);
  } else if (response.status !== 400) {
    failures.push(`error demo: expected HTTP 400, got ${response.status}`);
  } else if (described === undefined) {
    failures.push(`error demo: body is not {"error":{"code","message"}}: ${JSON.stringify(body)}`);
  } else {
    console.log(`  decoded error -> ${described}`);
    console.log("  checks: ok (expected HTTP 400)");
  }
}

async function main(): Promise<number> {
  const args = parseArgs(process.argv.slice(2), process.env);
  switch (args.kind) {
    case "help":
      console.log(USAGE);
      return 0;
    case "error":
      console.error(`error: ${args.message}\n${USAGE}`);
      return 2;
    case "run":
      return run(args.proxyUrl);
  }
}

process.exitCode = await main();
