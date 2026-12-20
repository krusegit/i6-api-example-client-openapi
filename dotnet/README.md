# .NET example (Kiota)

This is what using the i6 platform from C# looks like. The whole example is one file,
[`example/Program.cs`](example/Program.cs), built on clients that
[Microsoft Kiota](https://learn.microsoft.com/openapi/kiota/) generates from the per-API OpenAPI
documents. Its core:

```csharp
// h2c: the proxy speaks only HTTP/2 with prior knowledge over cleartext.
using var http = KiotaClientFactory.Create();
http.DefaultRequestVersion = HttpVersion.Version20;
http.DefaultVersionPolicy = HttpVersionPolicy.RequestVersionExact;

IRequestAdapter H2cAdapter(string api) =>
    new DefaultRequestAdapter(new AnonymousAuthenticationProvider(), httpClient: http)
    {
        BaseUrl = new Uri(proxy, api).AbsoluteUri,
    };

var alpha = new EchoAlphaClient(H2cAdapter("echo-alpha"));

var request = new EchoRequest { Message = "hello i6 ", Repeat = 3 };
var reply = await alpha.Echo.PostAsync(request);

try
{
    _ = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6 ", Repeat = 0 });
}
catch (AlphaError error)   // using AlphaError = I6Example.Client.EchoAlpha.Models.ApiError;
{
    Console.WriteLine($"HTTP {error.ResponseStatusCode} {error.Code}: {error.MessageEscaped}");
}
```

The full file (about 160 lines, top to bottom) parses `--proxy`, sets up h2c, calls `echo-alpha`
info and echo (repeat 3) and `echo-beta` info and reverse (tags, `uppercase: true`), checks each
answer inline, then sends `repeat: 0` and catches the generated `ApiError` (HTTP 400, code
`bad_request`). Every request, model and error type comes from the generated code in
[`client/Generated/`](client/Generated/), one client per API. Nothing in that folder is edited by
hand.

## Use it in your own project

```sh
dotnet new console -n MyApp
cd MyApp
dotnet add reference path/to/dotnet/client/I6Example.Client.csproj   # the generated clients
cp path/to/dotnet/example/Program.cs .
dotnet run -- --proxy http://127.0.0.1:8080
```

`Program.cs` needs nothing beyond the generated clients. The client project brings
`Microsoft.Kiota.Bundle` 2.2.0 (abstractions, HttpClient adapter, JSON/text/form/multipart
serializers). To keep everything in one project instead, copy `client/Generated/` into it and run
`dotnet add package Microsoft.Kiota.Bundle --version 2.2.0`. The generated code comes from the
documents each API serves at `<proxy>/<name>/openapi.json`. To generate a client yourself, see
[Regenerating](#regenerating).

**Always set the base URL.** Each document's `servers` entry is absolute
(`http://127.0.0.1:8080/echo-alpha`, the proxy address when it was snapshotted), and Kiota bakes
it into the generated client as a fallback. The example sets `BaseUrl` to `<proxy>/<name>` before
it constructs each client, so the spec's server URL is never used.

## Commands

Run from this `dotnet/` folder (.NET SDK 10). They work the same on Windows, macOS and Linux:

```sh
dotnet build                                                  # warning-free; CI-style: dotnet build -warnaserror
dotnet run --project example -- --proxy http://127.0.0.1:8080
```

`i6-example [--proxy URL] [--help]`: the proxy URL is `--proxy`, else `$I6_PROXY_URL`, else
`http://127.0.0.1:8080`. Exit codes: `0` when everything matched, `1` with a one-line `error: …`
on any unexpected result or when the platform is down, `2` for a bad command line.

Sample run (against a platform on port 28471):

```
echo-alpha info:    echo-alpha 0.1.0, instance 9cb8f1e14992f0aa418eb90de410ff0e, up 1646000 ms
echo-alpha echo:    "hello i6 hello i6 hello i6 " (repeated 3, served by echo-alpha)
echo-beta info:     echo-beta 0.1.0, instance 3e980008e6b5b4eb06a113d272509e39, up 1646104 ms
echo-beta reverse:  "6I MORF OLLEH" (13 chars, tags [example, http2], served by echo-beta)
echo-alpha echo with repeat 0: HTTP 400 bad_request: invalid request body at `repeat`: must be at least 1, got 0

all checks passed against http://127.0.0.1:28471/
```

With the platform down: `error: cannot reach the i6 proxy at http://127.0.0.1:9/ (Connection refused (127.0.0.1:9))`, exit code 1.

## Layout

```
I6Example.slnx                  example + client
example/Example.csproj          console app (assembly i6-example), references the client project
example/Program.cs              the whole example
client/I6Example.Client.csproj  Microsoft.Kiota.Bundle 2.2.0
client/Generated/EchoAlpha/     Kiota output: EchoAlphaClient, Models/ (EchoRequest, EchoResponse, InfoResponse, ApiError)
client/Generated/EchoBeta/      Kiota output: EchoBetaClient, Models/ (ReverseRequest, ReverseResponse, InfoResponse, ApiError)
*/packages.lock.json            restore lock files
```

## Regenerating

The tooling lives outside this folder, in [`../tools/dotnet/`](../tools/dotnet/README.md): the
pinned Kiota tool manifest and the `FetchSpec` and `Generate` console projects. From
`tools/dotnet/`:

```sh
dotnet run --project FetchSpec -- --proxy http://127.0.0.1:8080   # -> ../../openapi/<name>.openapi.json
dotnet run --project Generate                                     # -> ../../dotnet/client/Generated
```

`Generate` runs the pinned **Kiota 1.40.0** once per API, e.g.
`dotnet tool run kiota generate --language CSharp --openapi ../../openapi/echo-alpha.openapi.json --output ../../dotnet/client/Generated/EchoAlpha --class-name EchoAlphaClient --namespace-name I6Example.Client.EchoAlpha --exclude-backward-compatible --clean-output --log-level Warning`.
It deletes `client/Generated/` first, so running it twice gives no diff.

## Generator choice

**Kiota 1.40.0** (`Microsoft.OpenApi.Kiota`) with the runtime **Microsoft.Kiota.Bundle 2.2.0**.
Kiota is Microsoft's current OpenAPI client generator and runs as a pinned local `dotnet tool`
(no Java, no global install). NSwag was the alternative, but nothing in these documents needed it.
The generated files are committed. They start with `// <auto-generated/>`, so analyzers and
`dotnet format` skip them.

## Findings

These are against the per-API documents (`openapi/echo-alpha.openapi.json`,
`openapi/echo-beta.openapi.json`: OpenAPI 3.0.3, unprefixed names, operationIds `echo`/`info`/
`reverse`, flat `ApiError {code, message}`, `200` + `4XX` + `5XX`, absolute `servers`).

### Resolved

1. **Kiota is silent.** Both runs print only
   `Generation completed successfully` and `Client base url set to http://127.0.0.1:8080/echo-alpha`
   (resp. `…/echo-beta`); with `--log-level Warning` there is nothing to log, so no `.kiota.log` is
   written. The previous run's `.kiota.log` held the last warning, now gone:
   `Warning: KiotaBuilder OpenAPI warning: #/ - A servers entry (v3) or host + basePath + schemes properties (v2) was not present in the OpenAPI description. The root URL will need to be set manually with the request adapter.`
2. **Unprefixed, natural names.** One client per API: `EchoAlphaClient` / `EchoBetaClient`, calls
   `alpha.Info.GetAsync()`, `alpha.Echo.PostAsync(EchoRequest)`, `beta.Info.GetAsync()`,
   `beta.Reverse.PostAsync(ReverseRequest)`, models `EchoRequest`, `EchoResponse`,
   `ReverseRequest`, `ReverseResponse`, `InfoResponse`, `ApiError`. The old
   `I6ApiClient.EchoAlpha.Echo` / `Models.EchoAlphaEchoRequest` stutter is gone.
3. **Flat error, primary message promoted.** `ApiError : ApiException, IParsable` now has
   `Code` and the server's `message`. Because `message` collides with `Exception.Message`, Kiota
   renames the property to **`MessageEscaped`** and overrides `Message` with it:

   ```csharp
   /// <summary>The primary error message.</summary>
   public override string Message { get => MessageEscaped ?? string.Empty; }
   /// <summary>Human-readable error message.</summary>
   public string? MessageEscaped { get; set; }
   ```

   So `error.Message` is now the server text (``invalid request body at `repeat`: must be at least 1, got 0``)
   instead of `Exception of type '…ApiError' was thrown.`; unexpected errors print usefully without
   reaching into a nested `error.Error?.Message`.
4. **`4XX`/`5XX` work.** Both become one mapping, `{ "XXX", ApiError.CreateFromDiscriminatorValue }`,
   documented as `When receiving a 4XX or 5XX status code`.
5. **`repeat` is `int?`** (`format: int32`), with `Repeat = 1` set by the constructor from
   `default: 1`. `ReverseRequest()` sets `Uppercase = false`.
6. **The JSON 505 decodes too.** A client without the h2c setup now gets a typed error instead of
   an opaque status: `I6Example.Client.EchoAlpha.Models.ApiError: This server only speaks HTTP/2 with prior knowledge (h2c). Retry with HTTP/2, e.g. curl --http2-prior-knowledge.`
   (`ResponseStatusCode` 505, `Code` `http_version_not_supported`).

### Still problematic

7. **The absolute `servers` URL is baked into the client.** Kiota reports
   `Client root URL set to http://127.0.0.1:8080/echo-alpha` and generates
   `if (string.IsNullOrEmpty(RequestAdapter.BaseUrl)) RequestAdapter.BaseUrl = "http://127.0.0.1:8080/echo-alpha";`.
   A caller who forgets to set `BaseUrl` silently talks to whatever runs on port 8080. The
   example always sets it. The baked-in value also changes with the port the proxy ran on when
   the snapshot was taken.
8. **`MessageEscaped` is an awkward name.** The renamed property is the only way to read the
   message without going through `Exception.Message`, and it shows up in the generated
   serializer (`{ "message", n => { MessageEscaped = n.GetStringValue(); } }`).
9. **Identical schemas per API.** Each API has its own `InfoResponse` and `ApiError`, so a program
   using both clients needs `using` aliases (`AlphaError = I6Example.Client.EchoAlpha.Models.ApiError`)
   and a catch per API. Expected, since each API owns its contract.
10. **Lock file path.** `Generated/<Api>/kiota-lock.json` records
    `"descriptionLocation": "../../../../openapi/echo-alpha.openapi.json"`, computed by Kiota.
    `Generate` passes forward-slash relative paths, but whether Kiota keeps them that way on
    Windows has not been tested.

### Generator behaviour (not the platform's fault)

11. **No client-side validation.** `minimum`, `maximum`, `maxLength`, `maxItems` and `x-i6-format`
    appear only in doc comments, if at all, so the error demo can send `repeat: 0`.
12. **Everything nullable.** Every property (`string?`, `int?`, `long?`, `bool?`, `List<string>?`)
    has a public setter, `required` or not.
13. **Cosmetics.** Classes are stamped `[GeneratedCode("Kiota", "1.0.0")]` although 1.40.0 made
    them; doc comments describe paths with backslashes (`operations under \echo`); every file
    carries `#pragma warning disable CS0618` and `#if NETSTANDARD2_1_OR_GREATER ||
    NETCOREAPP3_1_OR_GREATER` nullable blocks. Kiota uses each operation's `description` as the
    method summary and drops `summary`.
