# .NET tooling: fetch-spec and generate

This is the repository tooling for the [.NET example](../../dotnet/README.md). It is kept out of
`dotnet/`, which holds only what a user's own repository would have. The tooling needs the .NET
SDK 10 and works the same on Windows, macOS and Linux. Run the commands from this folder:

```sh
dotnet tool restore                                              # pinned Kiota 1.40.0 (.config/dotnet-tools.json)
dotnet run --project FetchSpec -- --proxy http://127.0.0.1:8080
dotnet run --project Generate
```

- **FetchSpec** sends `GET <proxy>/<name>/openapi.json` over h2c for `echo-alpha` and `echo-beta`.
  It writes `../../openapi/<name>.openapi.json` in the repository's canonical layout: 2-space
  indent, member order as served, non-ASCII unescaped, LF line endings and one trailing newline.
  This is `json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`, byte-identical to what the other
  languages write.
  - `--proxy` defaults to `$I6_PROXY_URL`, or `http://127.0.0.1:8080`.
  - Snapshot against the documented default port 8080: the port ends up in each document's
    `servers` URL.
- **Generate** runs `dotnet tool restore`, deletes `../../dotnet/client/Generated` and then runs
  Kiota once per API:

  ```sh
  dotnet tool run kiota generate --language CSharp --openapi ../../openapi/echo-alpha.openapi.json \
    --output ../../dotnet/client/Generated/EchoAlpha --class-name EchoAlphaClient \
    --namespace-name I6Example.Client.EchoAlpha --exclude-backward-compatible --clean-output \
    --log-level Warning
  # and the same for echo-beta: Generated/EchoBeta, EchoBetaClient, I6Example.Client.EchoBeta
  ```

  Running it twice gives no diff.
  - Paths are passed relative and with forward slashes, so `kiota-lock.json` records the same
    paths on every OS.
  - Kiota's update check, tutorial hints and telemetry are turned off
    (`KIOTA_CLI_TELEMETRY_OPTOUT=true`).

Layout: `.config/dotnet-tools.json` (the Kiota pin), `Tools.slnx`, `FetchSpec/` (with
`PrettyJson.cs`), `Generate/` and `Shared/RepoLayout.cs`. `RepoLayout.cs` finds the repository
root from any current directory.
