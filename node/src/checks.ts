// Response verification against the generated schema types (pure, no I/O).
// `instance` is only checked for presence: several instances of an API may
// sit behind the proxy, so it need not match the one reported by `info`.
import type {
  EchoAlphaEchoRequest,
  EchoAlphaEchoResponse,
  EchoAlphaInfoResponse,
  EchoBetaInfoResponse,
  EchoBetaReverseRequest,
  EchoBetaReverseResponse,
} from "./generated/i6-api.ts";
import { Checks, codePointCount, expectedRepeated, expectedReversed } from "./verify.ts";

export const ECHO_ALPHA = "echo-alpha";
export const ECHO_BETA = "echo-beta";

// The spec declares `default: 1` / `default: false`, but openapi-typescript
// emits defaults only as JSDoc `@default` tags, not as runtime values, so
// they are repeated here for verification.
const DEFAULT_REPEAT = 1;
const DEFAULT_UPPERCASE = false;

type InfoResponse = EchoAlphaInfoResponse | EchoBetaInfoResponse;

export function checkInfo(api: string, info: InfoResponse): Checks {
  const checks = new Checks();
  checks.equal(`${api} info.name`, info.name, api);
  checks.ok(`${api} info.version`, info.version !== "", "is empty");
  checks.ok(`${api} info.instance`, info.instance !== "", "is empty");
  checks.ok(
    `${api} info.uptime_ms`,
    Number.isSafeInteger(info.uptime_ms) && info.uptime_ms >= 0,
    `not a non-negative safe integer: ${info.uptime_ms}`,
  );
  return checks;
}

export function checkEcho(
  request: EchoAlphaEchoRequest,
  response: EchoAlphaEchoResponse,
): Checks {
  const repeat = request.repeat ?? DEFAULT_REPEAT;
  const checks = new Checks();
  checks.equal("echo.message", response.message, expectedRepeated(request.message, repeat));
  checks.equal("echo.repeated", response.repeated, repeat);
  checks.equal("echo.served_by", response.served_by, ECHO_ALPHA);
  checks.ok("echo.instance", response.instance !== "", "is empty");
  return checks;
}

export function checkReverse(
  request: EchoBetaReverseRequest,
  response: EchoBetaReverseResponse,
): Checks {
  const checks = new Checks();
  const uppercase = request.uppercase ?? DEFAULT_UPPERCASE;
  checks.equal("reverse.reversed", response.reversed, expectedReversed(request.text, uppercase));
  checks.deepEqual("reverse.tags", response.tags, request.tags);
  checks.equal("reverse.char_count", response.char_count, codePointCount(request.text));
  checks.equal("reverse.served_by", response.served_by, ECHO_BETA);
  checks.ok("reverse.instance", response.instance !== "", "is empty");
  return checks;
}
