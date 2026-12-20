// The generated client end to end, offline: openapi-fetch + h2c adapter
// against a local h2c server that mimics the platform's responses.
import assert from "node:assert/strict";
import http2 from "node:http2";
import type { AddressInfo } from "node:net";
import { after, before, describe, it } from "node:test";
import { createI6Client } from "../src/client.ts";
import type { ApiError, EchoAlphaEchoResponse } from "../src/generated/i6-api.ts";

let server: http2.Http2Server;
let origin = "";

function reply(res: http2.Http2ServerResponse, status: number, body: unknown): void {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
}

before(async () => {
  server = http2.createServer((req, res) => {
    let raw = "";
    req.setEncoding("utf8");
    req.on("data", (c: string) => (raw += c));
    req.on("end", () => {
      const body = JSON.parse(raw === "" ? "null" : raw) as { message: string; repeat?: number };
      const repeat = body.repeat ?? 1;
      if (req.url !== "/echo-alpha/echo" || req.method !== "POST") {
        const notFound: ApiError = { error: { code: "not_found", message: "no route" } };
        return reply(res, 404, notFound);
      }
      if (repeat < 1) {
        const bad: ApiError = { error: { code: "bad_request", message: "repeat out of range" } };
        return reply(res, 400, bad);
      }
      const ok: EchoAlphaEchoResponse = {
        message: body.message.repeat(repeat),
        repeated: repeat,
        served_by: "echo-alpha",
        instance: "test",
      };
      return reply(res, 200, ok);
    });
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  origin = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
});

after(async () => {
  await new Promise<void>((resolve) => server.close(() => resolve()));
});

describe("createI6Client", () => {
  it("returns typed data on 200", async () => {
    const { api, close } = createI6Client(origin);
    try {
      const { data, error } = await api.POST("/echo-alpha/echo", {
        body: { message: "héllo 👋", repeat: 2 },
      });
      assert.equal(error, undefined);
      assert.equal(data?.message, "héllo 👋héllo 👋");
      assert.equal(data?.repeated, 2);
    } finally {
      await close();
    }
  });

  it("returns the typed ApiError on a non-200 status", async () => {
    const { api, close } = createI6Client(origin);
    try {
      const { data, error, response } = await api.POST("/echo-alpha/echo", {
        body: { message: "x", repeat: 0 },
      });
      assert.equal(data, undefined);
      assert.equal(response.status, 400);
      assert.equal(error?.error.code, "bad_request");
      assert.equal(error?.error.message, "repeat out of range");
    } finally {
      await close();
    }
  });
});
