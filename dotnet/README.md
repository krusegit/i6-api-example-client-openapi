# .NET example (Kiota)

[`example/Program.cs`](example/Program.cs) calls the i6 platform with clients that
[Microsoft Kiota](https://learn.microsoft.com/openapi/kiota/) generates from the per-API OpenAPI
documents:

```csharp
var baseUrl = Environment.GetEnvironmentVariable("I6_BASE_URL") ?? "https://localhost:8443";
var anonymous = new AnonymousAuthenticationProvider();
var alpha = new EchoAlphaClient(new DefaultRequestAdapter(anonymous) { BaseUrl = $"{baseUrl}/echo-alpha" });
var beta = new EchoBetaClient(new DefaultRequestAdapter(anonymous) { BaseUrl = $"{baseUrl}/echo-beta" });

// Repeat a message three times.
var repeated = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello ", Repeat = 3 });
Console.WriteLine(repeated?.Message);
```

Declared errors are exceptions, one class per status:

```csharp
try
{
    var reply = await alpha.Echo.PostAsync(new EchoRequest { Message = "top secret plans" });
    Console.WriteLine(reply?.Message);
}
catch (ForbiddenWord e)
{
    Console.WriteLine($"\"{e.Word}\" is not allowed");
}
```

## Run it

From this `dotnet/` folder (.NET SDK 10):

```sh
dotnet run --project example          # $I6_BASE_URL, else https://localhost:8443
dotnet build -warnaserror
```

A private CA is trusted the standard way (Linux: `SSL_CERT_FILE=/path/ca.pem`). The adapter's
default `HttpClient` uses HTTP/2 over `https://` when offered, else HTTP/1.1. An unexpected error is
an unhandled exception, so the exit code is non-zero.

## Use it in your own project

```sh
dotnet new console -n MyApp
cd MyApp
dotnet add reference path/to/dotnet/client/I6Example.Client.csproj   # the generated clients
cp path/to/dotnet/example/Program.cs .
dotnet run
```

The client project brings `Microsoft.Kiota.Bundle` 2.2.0. To keep everything in one project
instead, copy `client/Generated/` into it and run
`dotnet add package Microsoft.Kiota.Bundle --version 2.2.0`.

## Layout

```
I6Example.slnx                  example + client
example/                        Program.cs, Example.csproj
client/I6Example.Client.csproj  Microsoft.Kiota.Bundle 2.2.0
client/Generated/EchoAlpha/     EchoAlphaClient and its Models/ (generated, never edited)
client/Generated/EchoBeta/      EchoBetaClient and its Models/ (generated, never edited)
client/Generated/*/.kiota.log   Kiota's warnings, untracked (only EchoBeta has one; see Findings)
*/packages.lock.json            restore lock files
```

## Regenerating

The tooling (pinned **Kiota 1.40.0**, `FetchSpec`, `Generate`) is in
[`../tools/dotnet/`](../tools/dotnet/README.md). From there:

```sh
dotnet run --project FetchSpec -- --proxy https://localhost:8443
dotnet run --project Generate      # -> ../../dotnet/client/Generated, deterministic
```

## Findings

Against `openapi/echo-alpha.openapi.json` and `openapi/echo-beta.openapi.json` (platform
`348403c`: one error schema per status, `UnknownError` fallback). The example shows only a small
part of this. Kiota writes a single warning, for echo-beta, to `Generated/EchoBeta/.kiota.log` (echo-alpha has no warnings and no log):

```
Warning: KiotaBuilder OpenAPI warning: #/ - The schema Transform is a polymorphic type but does not define a discriminator. This will result in serialization errors.
```

1. **`style` enum: clean.** The `allOf: [$ref EchoStyle]` wrapper does not hurt:
   `public EchoStyle? Style`, `enum EchoStyle { Plain, Shout, Whisper }` with `[EnumMember(Value = "plain")]`.
2. **Defaults are filled in client-side and always sent.** `EchoRequest()` sets `Repeat = 1;
   Style = EchoStyle.Plain;`, so `new EchoRequest { Message = "m" }` serializes as
   `{"message":"m","repeat":1,"style":"plain"}`. Nothing is `required`; every property is nullable.
3. **Every declared error status is a typed exception.** Each status
   maps to its own class: `echo` 400 → `ValidationError` (`Field`, `Reason`), 422 →
   `ForbiddenWord` (`Word`), 429 → `QuotaExceeded` (`long? RetryAfterMs`); `transform` 400 →
   `ValidationError`, 422 → `ResultTooLarge` (`long? StepIndex`, `long? MaxChars`); `reverse`
   400 → `ValidationError`; plus 404, 413, 415, 500, 502, 503, 504. Each is
   `: ApiException, IParsable` with a one-value enum for `code` (`ValidationError_code`). The
   server `message` becomes `MessageEscaped` and overrides `Exception.Message`.
4. **`UnknownError` fallback: typed `Code`/`Message`, extra members kept.** `4XX` and `5XX`
   both map to `{ "XXX", UnknownError.CreateFromDiscriminatorValue }`. The schema is open
   (`additionalProperties: true`), so the class is also `IAdditionalDataHolder`: an
   undeclared `400 ValidationError` on `info` gives `Code == "ValidationError"` (a `string`,
   no enum), `Message`, and `AdditionalData` `{ field: "", reason: "empty path segment" }`
   (strings). Triggering it needs an empty path segment *before* the API name
   (`BaseUrl = "<base>//echo-alpha"`): the adapter trims trailing slashes from `BaseUrl`, so
   `<base>/echo-alpha/` does not give `//info`, and `System.Uri` removes `x/..` (and decodes and
   removes `x/%2e%2e`) before sending, so both still reach `/echo-alpha/info` and succeed.
5. **The 429 typed error is lost under Kiota's default retry.** `KiotaClientFactory`
   installs `RetryHandler`, which retries 429/503/504 three times, waiting `Retry-After` (1 s).
   Measured without the opt-out: the call takes ~3.1 s (4 requests) and throws
   `AggregateException: Too many retries performed. More than 3 retries encountered while sending the request.`
   wrapping four plain `ApiException`s (status 429, body only inside the message), not
   `QuotaExceeded`. Pass
   `new RetryHandlerOption { MaxRetry = 0 }` to a call to get the typed error.
6. **`x-i6-error` (retryable) is ignored.** It appears nowhere in the generated code; the only
   trace is the operation description text.
7. **`x-amzn-errortype` and `Retry-After` are declared but not modeled.** The documents declare
   both response headers (`x-amzn-errortype` as a one-value `enum` per status), but Kiota's C#
   output has no response-header models. Kiota keeps all response headers on the exception
   (case-insensitive): `error.ResponseHeaders.TryGetValue("x-amzn-errortype", out var types)`
   → `ForbiddenWord`, `"Retry-After"` → `1`.
8. **Transform union (oneOf, no discriminator, externally tagged): writes fine, reads empty.**
   `Transform : IComposedTypeWrapper` has `TransformMember1..4` (reverse, case, replace, truncate), each a one-property class. Setting one member serializes correctly:
   `new Transform { TransformMember2 = new() { Case = new() { Style = CaseStyle.Title } } }` →
   `{"case":{"style":"title"}}`; `{"reverse":{}}` works too. Reading does not:
   `Transform.CreateFromDiscriminatorValue` reads `parseNode.GetChildNode("")` and sets no
   member, so every `AppliedStep.Step` comes back with all four members `null`; read the
   `StepKind Kind` enum instead. The member names are
   positional, not `Reverse`/`Case`, and no Kiota option
   renames them.
9. **`stats` map:** `TransformResponse_stats : IAdditionalDataHolder` with no properties; the entries
   are in `AdditionalData` as boxed `decimal` (`chars_in Decimal 11`), not `ulong`.
10. **Ranges and lengths are not enforced.** `int64` + `minimum: 0` (+ `maximum: 4294967295`)
    become `long?` (`RetryAfterMs`, `StepIndex`, `MaxChars`, `Repeated`); `repeat` (`int32`,
    1..100) is `int?`. `minimum`, `maximum`, `minLength` and `x-i6-format` are not checked, so
    `Repeat = 0` and `From = ""` are sent and the server answers 400 `ValidationError`.
11. **Base URL baked in**: each client falls back to its document's `servers` URL
    (`https://localhost:8443/echo-alpha`) when the adapter has no `BaseUrl`, so always set it.
12. **Cosmetics.** Classes are stamped `[GeneratedCode("Kiota", "1.0.0")]` although 1.40.0 made
    them; every file has `#pragma warning disable CS0618` and `#if NETSTANDARD2_1_OR_GREATER ||
    NETCOREAPP3_1_OR_GREATER` nullable blocks. Multi-line descriptions lose their line breaks
    without a space (`ValidationError`'s summary reads `operation's requesttype`). Shared schemas
    are generated once per API, so `ValidationError` and `UnknownError` need an alias when both
    clients are used in one file.
