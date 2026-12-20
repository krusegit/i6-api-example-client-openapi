// Reading the platform's error body without a generated type.
//
// The OpenAPI document declares only `200` responses, so openapi-typescript
// generates no error type and openapi-fetch types `error` as `undefined`
// (`error?: never`). At runtime openapi-fetch still parses a non-2xx JSON
// body into `error`, so it is consumed here as `unknown` and narrowed
// structurally. The `{"error": {"code", "message"}}` shape is platform
// documentation, NOT something the spec tells a client; no interface is
// declared for it on purpose, so nothing pretends this is generated typing.

/** Formats `{"error":{"code","message"}}` as `code: message`, else undefined. */
export function describeErrorEnvelope(body: unknown): string | undefined {
  if (typeof body !== "object" || body === null || !("error" in body)) return undefined;
  const inner: unknown = body.error;
  if (typeof inner !== "object" || inner === null) return undefined;
  if (!("code" in inner) || !("message" in inner)) return undefined;
  const { code, message } = inner;
  if (typeof code !== "string" || typeof message !== "string") return undefined;
  return `${code}: ${message}`;
}
