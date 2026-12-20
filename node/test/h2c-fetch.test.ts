// Exercises the h2c fetch adapter against a local cleartext HTTP/2 server.
import assert from "node:assert/strict";
import http2 from "node:http2";
import type { AddressInfo } from "node:net";
import { after, before, describe, it } from "node:test";
import { createH2cFetch, H2cConnectionError } from "../src/h2c-fetch.ts";

let server: http2.Http2Server;
let origin = "";

before(async () => {
  server = http2.createServer((req, res) => {
    const chunks: Buffer[] = [];
    req.on("data", (c: Buffer) => chunks.push(c));
    req.on("end", () => {
      if (req.url === "/empty") {
        res.writeHead(204);
        res.end();
        return;
      }
      const status = req.url === "/fail" ? 400 : 200;
      res.writeHead(status, { "content-type": "application/json", "x-multi": ["a", "b"] });
      res.end(
        JSON.stringify({
          method: req.method,
          path: req.url,
          contentType: req.headers["content-type"] ?? null,
          custom: req.headers["x-custom"] ?? null,
          body: Buffer.concat(chunks).toString("utf8"),
        }),
      );
    });
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  origin = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
});

after(async () => {
  await new Promise<void>((resolve) => server.close(() => resolve()));
});

describe("createH2cFetch", () => {
  it("forwards method, path, headers and body", async () => {
    const h2c = createH2cFetch();
    try {
      const res = await h2c.fetch(
        new Request(`${origin}/echo?x=1`, {
          method: "POST",
          headers: { "content-type": "application/json", "x-custom": "yes" },
          body: JSON.stringify({ message: "héllo 👋" }),
        }),
      );
      assert.equal(res.status, 200);
      assert.equal(res.headers.get("content-type"), "application/json");
      assert.equal(res.headers.get("x-multi"), "a, b");
      assert.deepEqual(await res.json(), {
        method: "POST",
        path: "/echo?x=1",
        contentType: "application/json",
        custom: "yes",
        body: '{"message":"héllo 👋"}',
      });
    } finally {
      await h2c.close();
    }
  });

  it("maps non-2xx and null-body statuses", async () => {
    const h2c = createH2cFetch();
    try {
      const bad = await h2c.fetch(new Request(`${origin}/fail`));
      assert.equal(bad.status, 400);
      assert.equal(bad.ok, false);
      const empty = await h2c.fetch(new Request(`${origin}/empty`, { method: "DELETE" }));
      assert.equal(empty.status, 204);
      assert.equal(empty.body, null);
    } finally {
      await h2c.close();
    }
  });

  it("multiplexes concurrent requests on one session", async () => {
    const h2c = createH2cFetch();
    let sessions = 0;
    const onSession = (): void => {
      sessions++;
    };
    server.on("session", onSession);
    try {
      const responses = await Promise.all(
        [1, 2, 3].map((n) => h2c.fetch(new Request(`${origin}/n${n}`))),
      );
      assert.deepEqual(
        responses.map((r) => r.status),
        [200, 200, 200],
      );
      assert.equal(sessions, 1);
    } finally {
      server.off("session", onSession);
      await h2c.close();
    }
  });

  it("reports a refused connection as H2cConnectionError", async () => {
    const closed = http2.createServer();
    await new Promise<void>((resolve) => closed.listen(0, "127.0.0.1", resolve));
    const port = (closed.address() as AddressInfo).port;
    await new Promise<void>((resolve) => closed.close(() => resolve()));

    const h2c = createH2cFetch();
    try {
      await assert.rejects(h2c.fetch(new Request(`http://127.0.0.1:${port}/x`)), (err) => {
        assert.ok(err instanceof H2cConnectionError);
        assert.equal(err.code, "ECONNREFUSED");
        return true;
      });
    } finally {
      await h2c.close();
    }
  });

  it("rejects https URLs", async () => {
    const h2c = createH2cFetch();
    await assert.rejects(h2c.fetch(new Request("https://127.0.0.1/x")), TypeError);
    await h2c.close();
  });
});
