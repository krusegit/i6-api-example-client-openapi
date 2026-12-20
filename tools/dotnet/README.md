# .NET tooling: fetch-spec and generate

This is the repository tooling for the [.NET example](../../dotnet/README.md). It is kept out of
`dotnet/`, which holds only what a user's own repository would have. The tooling needs the .NET
SDK 10 and works the same on Windows, macOS and Linux. Run the commands from this folder:

```sh
dotnet tool restore                                              # pinned Kiota 1.40.0 (.config/dotnet-tools.json)
SSL_CERT_FILE=/tmp/i6-live-tls/ca.pem dotnet run --project FetchSpec -- --proxy https://localhost:38444
dotnet run --project Generate
```

- **FetchSpec** sends `GET <proxy>/<name>/openapi.json` for `echo-alpha` and `echo-beta` with a
  plain default `HttpClient` (no HTTP-version or TLS settings) and `Host: localhost:8443`
  (`--authority HOST:PORT` to change it; `HttpRequestMessage.Headers.Host`, also the HTTP/2
  `:authority`).
  It writes `../../openapi/<name>.openapi.json` in the repository's canonical layout: 2-space
  indent, member order as served, non-ASCII unescaped, LF line endings and one trailing newline.
  This is `json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`, byte-identical to what the other
  languages write.
  - `--proxy` defaults to `$I6_BASE_URL`, or `https://localhost:8443`.
  - A private CA is trusted the standard way: `SSL_CERT_FILE=/path/ca.pem` (Linux, macOS).
  - The proxy builds each document's `servers` URL from that `Host`, so the snapshots say
    `https://localhost:8443/<name>` from any local port (scheme from the connection: fetch over
    `https://`). Refetching gives no diff (checked against the platform at `348403c`: same
    sha256 as the snapshots in `openapi/`).
  - Kiota can also fetch by URL itself: `dotnet tool run kiota generate -d https://localhost:38444/echo-alpha/openapi.json …`
    works over https with `SSL_CERT_FILE` and produces the same code (only `kiota-lock.json`'s
    `descriptionLocation` differs). Without the CA it fails with
    `Could not download the file at https://localhost:38444/echo-alpha/openapi.json, reason: HTTP request failed: SecureConnectionError.`
    `Generate` uses the committed snapshots instead, so generation needs no running platform.
- **Generate** runs `dotnet tool restore`, deletes `../../dotnet/client/Generated` and then runs
  Kiota once per API:

  ```sh
  dotnet tool run kiota generate --language CSharp --openapi ../../openapi/echo-alpha.openapi.json \
    --output ../../dotnet/client/Generated/EchoAlpha --class-name EchoAlphaClient \
    --namespace-name I6Example.Client.EchoAlpha --exclude-backward-compatible --clean-output \
    --log-level Warning
  # and the same for echo-beta: Generated/EchoBeta, EchoBetaClient, I6Example.Client.EchoBeta
  ```

  Running it twice gives no diff. Kiota writes its warnings to `Generated/<Api>/.kiota.log`;
  that file is ignored by git (`.gitignore`). With the current snapshots the only warning is
  echo-beta's discriminator-less `Transform` union; since every error status has a single
  schema, the former `Could not create error type for 400/422 …` warnings are gone and
  echo-alpha gets no log file at all.
  - Paths are passed relative and with forward slashes, so `kiota-lock.json` records the same
    paths on every OS.
  - Kiota's update check, tutorial hints and telemetry are turned off
    (`KIOTA_CLI_TELEMETRY_OPTOUT=true`).

Layout: `.config/dotnet-tools.json` (the Kiota pin), `Tools.slnx`, `FetchSpec/` (with
`PrettyJson.cs`), `Generate/` and `Shared/RepoLayout.cs`. `RepoLayout.cs` finds the repository
root from any current directory.
