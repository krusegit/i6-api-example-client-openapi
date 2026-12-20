# .NET example (Kiota)

This is what using the i6 platform from C# looks like. The whole example is one file,
[`example/Program.cs`](example/Program.cs), built on clients that
[Microsoft Kiota](https://learn.microsoft.com/openapi/kiota/) generates from the per-API OpenAPI
documents. Its core:

```csharp
// The default Kiota adapter with default settings; always set the base URL.
using var alphaAdapter = new DefaultRequestAdapter(new AnonymousAuthenticationProvider()) { BaseUrl = $"{root}/echo-alpha" };
var alpha = new EchoAlphaClient(alphaAdapter);

var shout = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6", Repeat = 2, Style = EchoStyle.Shout });

try
{
    await alpha.Echo.PostAsync(new EchoRequest { Message = "top secret plan" });
}
catch (ForbiddenWord e)   // generated exception class for the 422 response
{
    Console.WriteLine($"HTTP {e.ResponseStatusCode} {e.Code}: word {e.Word}");
}
```

No HTTP or TLS setup at all: the adapter builds its own `HttpClient` with
`KiotaClientFactory.Create()`, which asks for HTTP/2 with `RequestVersionOrLower`. Over
`https://` ALPN picks h2; over `http://` it talks HTTP/1.1. A private CA is trusted the standard
way (on Linux and macOS: `SSL_CERT_FILE=/path/ca.pem`).

Every request, model, enum and error type comes from the generated code in
[`client/Generated/`](client/Generated/), one client per API. Nothing in that folder is edited by
hand.

## What the example does

Each scenario prints under a `== <title>` header and is checked:

1. `== echo (plain)`: `"hello i6 "`, `Repeat = 3`, no style (the constructor's default `Plain`).
2. `== echo (style: shout)`: `Style = EchoStyle.Shout`.
3. `== transform`: four `Transform` union steps (case title, replace, reverse, truncate 5); prints
   the result `erehT`, each applied step (index, `StepKind`, whether the echoed `step` decoded,
   output) and the `stats` map.
4. `== error: ForbiddenWord`: `catch (ForbiddenWord e)`, 422, `e.Word == "secret"`.
5. `== error: QuotaExceeded`: `catch (QuotaExceeded e)`, 429, `e.RetryAfterMs == 1000`, raw
   `Retry-After` header `1` (retries off for this call, see Findings).
6. `== error: ValidationError (repeat)`: `Repeat = 0` (not checked client-side), 400,
   `Field == "repeat"`, `Reason == "must be at least 1, got 0"`.
7. `== error: ValidationError (steps)`: 17 `reverse` steps, 400, `Field == "steps"`,
   `Reason == "must have at most 16 items"`.
8. `== error: ValidationError (empty pattern)`: `replace` with `From = ""` (`minLength: 1` is not
   checked client-side), 400, `Field == "steps[0].replace.from"`.
9. `== error: ResultTooLarge`: 200 × `a`, reverse, replace `a` → 64 × `b`; 422,
   `StepIndex == 1`, `MaxChars == 10000`.
10. `== error: UnknownError (4XX fallback)`: `info` (declares no 400) through a second adapter
    with `BaseUrl = "<base>//echo-alpha"`; the proxy refuses the empty path segment with
    `400 ValidationError`, which this operation only knows as `4XX` →
    `catch (UnknownError e)`: `Code == "ValidationError"`, `field` `""` and `reason`
    `"empty path segment"` in `e.AdditionalData`.

Every error also prints the raw `x-amzn-errortype` header and checks that it equals the body's
`code`. Then `all checks passed against <base>`, exit 0. Any mismatch prints one `error: …` line
and exits 1; a bad command line exits 2.

## Use it in your own project

```sh
dotnet new console -n MyApp
cd MyApp
dotnet add reference path/to/dotnet/client/I6Example.Client.csproj   # the generated clients
cp path/to/dotnet/example/Program.cs .
SSL_CERT_FILE=/path/to/ca.pem dotnet run -- https://localhost:8443
```

`Program.cs` needs nothing beyond the generated clients. The client project brings
`Microsoft.Kiota.Bundle` 2.2.0 (abstractions, HttpClient adapter, JSON/text/form/multipart
serializers). To keep everything in one project instead, copy `client/Generated/` into it and run
`dotnet add package Microsoft.Kiota.Bundle --version 2.2.0`.

**Always set the base URL.** Each document's `servers` entry is absolute
(`https://localhost:8443/echo-alpha`: the fetch tools send `Host: localhost:8443`), and Kiota bakes
it in: `if (string.IsNullOrEmpty(RequestAdapter.BaseUrl)) RequestAdapter.BaseUrl = "https://localhost:8443/echo-alpha";`.
The example sets `BaseUrl` to `<base>/<api>` on each adapter, so that value is never used.

## Commands

Run from this `dotnet/` folder (.NET SDK 10). They work the same on Windows, macOS and Linux:

```sh
dotnet build -warnaserror
SSL_CERT_FILE=/tmp/i6-live-tls/ca.pem dotnet run --project example -- https://localhost:38444
dotnet run --project example -- http://localhost:38444       # cleartext HTTP/1.1, no CA needed
```

`i6-example [BASE_URL] [--help]`: the base URL is the argument, else `$I6_BASE_URL`, else
`https://localhost:8443`. Sample run (tail):

```
== error: ResultTooLarge
HTTP 422 ResultTooLarge (x-amzn-errortype ResultTooLarge): step 1: the result is longer than 10000 characters (step_index: 1, max_chars: 10000)

== error: UnknownError (4XX fallback)
HTTP 400 ValidationError (x-amzn-errortype ValidationError): empty path segment (extra members: field "", reason "empty path segment")

all checks passed against https://localhost:38444
```

Platform down: `error: cannot reach the i6 proxy at https://localhost:38499 (Connection refused (localhost:38499): Connection refused)`, exit 1.
Without `SSL_CERT_FILE`: `error: cannot reach the i6 proxy at https://localhost:38444 (The SSL connection could not be established, see inner exception.: The remote certificate is invalid because of errors in the certificate chain: PartialChain)`.

## Layout

```
I6Example.slnx                  example + client
example/Example.csproj          console app (assembly i6-example), references the client project
example/Program.cs              the whole example
client/I6Example.Client.csproj  Microsoft.Kiota.Bundle 2.2.0
client/Generated/EchoAlpha/     EchoAlphaClient: Echo, Info; Models/ (EchoRequest, EchoStyle, ForbiddenWord, ValidationError, QuotaExceeded, UnknownError, …)
client/Generated/EchoBeta/      EchoBetaClient: Transform, Reverse, Info; Models/ (Transform, TransformMember1..4, AppliedStep, ResultTooLarge, …)
client/Generated/*/.kiota.log   Kiota's warnings for that API, untracked (only EchoBeta has one; see Findings)
*/packages.lock.json            restore lock files
```

## Regenerating

The tooling lives outside this folder, in [`../tools/dotnet/`](../tools/dotnet/README.md): the
pinned **Kiota 1.40.0** tool manifest and the `FetchSpec` and `Generate` console projects. From
`tools/dotnet/`:

```sh
SSL_CERT_FILE=/tmp/i6-live-tls/ca.pem dotnet run --project FetchSpec -- --proxy https://localhost:38444
dotnet run --project Generate      # -> ../../dotnet/client/Generated, deterministic
```

## Findings

Against `openapi/echo-alpha.openapi.json` and `openapi/echo-beta.openapi.json` (platform
`348403c`: one error schema per status, `UnknownError` fallback). Kiota now writes a single
warning, for echo-beta, to `Generated/EchoBeta/.kiota.log` (echo-alpha has no warnings and no log):

```
Warning: KiotaBuilder OpenAPI warning: #/ - The schema Transform is a polymorphic type but does not define a discriminator. This will result in serialization errors.
```

The `Could not create error type for 400/422 in echo/transform` warnings are gone.

1. **`style` enum: clean.** The `allOf: [$ref EchoStyle]` wrapper does not hurt:
   `public EchoStyle? Style`, `enum EchoStyle { Plain, Shout, Whisper }` with `[EnumMember(Value = "plain")]`.
2. **Defaults are filled in client-side and always sent.** `EchoRequest()` sets `Repeat = 1;
   Style = EchoStyle.Plain;`, so `new EchoRequest { Message = "m" }` serializes as
   `{"message":"m","repeat":1,"style":"plain"}`. Nothing is `required`; every property is nullable.
3. **Every declared error status is a typed exception (new: 400 and 422 too).** Each status
   maps to its own class: `echo` 400 → `ValidationError` (`Field`, `Reason`), 422 →
   `ForbiddenWord` (`Word`), 429 → `QuotaExceeded` (`long? RetryAfterMs`); `transform` 400 →
   `ValidationError`, 422 → `ResultTooLarge` (`long? StepIndex`, `long? MaxChars`); `reverse`
   400 → `ValidationError`; plus 404, 413, 415, 500, 502, 503, 504. Each is
   `: ApiException, IParsable` with a one-value enum for `code` (`ValidationError_code`). The
   server `message` becomes `MessageEscaped` and overrides `Exception.Message`. Generated
   classes that disappeared: `ApiError` (both APIs); `BadRequest`, `OutputTooLarge`,
   `TooManySteps` and `EmptyPattern` never had a class (Kiota skipped the oneOf bodies).
   New: `ForbiddenWord`, `ValidationError`, `ResultTooLarge`, `UnknownError` (+ `_code` enums).
   *Removed workaround:* `BodyInspectionHandlerOption { InspectResponseBody = true }` and the
   untyped JSON parse node that read `word`/`field`/`max`/`step_index` from the raw body.
4. **`UnknownError` fallback: typed `Code`/`Message`, extra members kept.** `4XX` and `5XX`
   both map to `{ "XXX", UnknownError.CreateFromDiscriminatorValue }`. The schema is open
   (`additionalProperties: true`), so the class is also `IAdditionalDataHolder`: an
   undeclared `400 ValidationError` on `info` gives `Code == "ValidationError"` (a `string`,
   no enum), `Message`, and `AdditionalData` `{ field: "", reason: "empty path segment" }`
   (strings). Triggering it needs an empty path segment *before* the API name
   (`BaseUrl = "<base>//echo-alpha"`): the adapter trims trailing slashes from `BaseUrl`, so
   `<base>/echo-alpha/` does not give `//info`, and `System.Uri` removes `x/..` (and decodes and
   removes `x/%2e%2e`) before sending, so both still reach `/echo-alpha/info` and succeed.
5. **The 429 typed error is still lost under Kiota's default retry.** `KiotaClientFactory`
   installs `RetryHandler`, which retries 429/503/504 three times, waiting `Retry-After` (1 s).
   Measured without the opt-out: the call takes ~3.1 s (4 requests) and throws
   `AggregateException: Too many retries performed. More than 3 retries encountered while sending the request.`
   wrapping four plain `ApiException`s (status 429, body only inside the message), not
   `QuotaExceeded`. The demo trigger never succeeds, so the example still opts out for that
   call with `new RetryHandlerOption { MaxRetry = 0 }` to get the typed error.
6. **`x-i6-error` (retryable) is ignored.** It appears nowhere in the generated code; the only
   trace is the operation description text.
7. **`x-amzn-errortype` and `Retry-After` are declared but not modeled.** The documents declare
   both response headers (`x-amzn-errortype` as a one-value `enum` per status), but Kiota's C#
   output has no response-header models. Kiota keeps all response headers on the exception
   (case-insensitive): `error.ResponseHeaders.TryGetValue("x-amzn-errortype", out var types)`
   → `ForbiddenWord`, `"Retry-After"` → `1`. The example reads both raw and checks the type
   header against `code` for every error.
8. **Transform union (oneOf, no discriminator, externally tagged): writes fine, reads empty
   (unchanged).** `Transform : IComposedTypeWrapper` has `TransformMember1..4` (reverse, case,
   replace, truncate), each a one-property class. Setting one member serializes correctly:
   `new Transform { TransformMember2 = new() { Case = new() { Style = CaseStyle.Title } } }` →
   `{"case":{"style":"title"}}`; `{"reverse":{}}` works too. Reading does not:
   `Transform.CreateFromDiscriminatorValue` reads `parseNode.GetChildNode("")` and sets no
   member, so every `AppliedStep.Step` comes back with all four members `null` (the example
   prints `step: not decoded`) and reads the `StepKind Kind` enum instead. The member names are
   positional, not `Reverse`/`Case`.
9. **`stats` map:** `TransformResponse_stats : IAdditionalDataHolder` with no properties; the entries
   are in `AdditionalData` as boxed `decimal` (`chars_in Decimal 11`), not `ulong`. The example
   converts with `Convert.ToInt64`.
10. **Ranges and lengths are not enforced.** `int64` + `minimum: 0` (+ `maximum: 4294967295`)
    become `long?` (`RetryAfterMs`, `StepIndex`, `MaxChars`, `Repeated`); `repeat` (`int32`,
    1..100) is `int?`. `minimum`, `maximum`, `minLength` and `x-i6-format` are not checked, so
    `Repeat = 0` and `From = ""` are sent and the server answers 400 `ValidationError`.
11. **Base URL baked in** (see above); the snapshot's `https://localhost:8443` is in the client.
12. **Cosmetics.** Classes are stamped `[GeneratedCode("Kiota", "1.0.0")]` although 1.40.0 made
    them; every file has `#pragma warning disable CS0618` and `#if NETSTANDARD2_1_OR_GREATER ||
    NETCOREAPP3_1_OR_GREATER` nullable blocks. Multi-line descriptions lose their line breaks
    without a space (`ValidationError`'s summary reads `operation's requesttype`). Shared schemas
    are generated once per API, so `ValidationError` and `UnknownError` need aliases when both
    clients are used in one file.
