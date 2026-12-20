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
    await alpha.Echo.PostAsync(new EchoRequest { Message = "trigger:quota" },
        c => c.Options.Add(new RetryHandlerOption { MaxRetry = 0 }));
}
catch (QuotaExceeded e)   // generated, HTTP 429
{
    Console.WriteLine($"retry after {e.RetryAfterMs} ms");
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
   the result `erehT`, each applied step (index, `StepKind`, output) and the `stats` map.
4. `== error: ForbiddenWord`: 422, prints status, code, the `x-amzn-errortype` header (raw),
   message and `word`.
5. `== error: QuotaExceeded`: 429, `catch (QuotaExceeded e)`, `e.RetryAfterMs == 1000`, raw
   `Retry-After` header `1`.
6. `== error: ValidationError`: `Repeat = 101`, 400, `field` and `reason`.
7. `== error: TooManySteps`: 17 steps, 400, `max == 16`.
8. `== error: EmptyPattern`: `replace` with empty `from`, 422, `step_index == 0`.

Then `all checks passed against <base>`, exit 0. Any mismatch prints one `error: …` line and
exits 1; a bad command line exits 2.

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
dotnet run --project example -- http://127.0.0.1:38444      # cleartext HTTP/1.1, no CA needed
```

`i6-example [BASE_URL] [--help]`: the base URL is the argument, else `$I6_BASE_URL`, else
`https://localhost:8443`. Sample run (tail):

```
== error: EmptyPattern
HTTP 422 EmptyPattern: step 0: `replace.from` must not be empty (step_index: 0)

all checks passed against https://localhost:38444
```

Platform down: `error: cannot reach the i6 proxy at https://localhost:38459 (Connection refused (localhost:38459): Connection refused)`, exit 1.
Without `SSL_CERT_FILE`: `error: cannot reach the i6 proxy at https://localhost:38444 (The SSL connection could not be established, see inner exception.: The remote certificate is invalid because of errors in the certificate chain: PartialChain)`.

## Layout

```
I6Example.slnx                  example + client
example/Example.csproj          console app (assembly i6-example), references the client project
example/Program.cs              the whole example
client/I6Example.Client.csproj  Microsoft.Kiota.Bundle 2.2.0
client/Generated/EchoAlpha/     EchoAlphaClient: Echo, Info; Models/ (EchoRequest, EchoStyle, QuotaExceeded, ApiError, …)
client/Generated/EchoBeta/      EchoBetaClient: Transform, Reverse, Info; Models/ (Transform, TransformMember1..4, AppliedStep, …)
client/Generated/*/.kiota.log   Kiota's warnings for that API (see Findings)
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

Against `openapi/echo-alpha.openapi.json` and `openapi/echo-beta.openapi.json`. Kiota writes these
warnings to `Generated/<Api>/.kiota.log`:

```
Warning: KiotaBuilder Could not create error type for 400 in echo
Warning: KiotaBuilder Could not create error type for 422 in echo
Warning: KiotaBuilder OpenAPI warning: #/ - The schema Transform is a polymorphic type but does not define a discriminator. This will result in serialization errors.
Warning: KiotaBuilder Could not create error type for 400 in transform
Warning: KiotaBuilder Could not create error type for 422 in transform
```

1. **`style` enum: clean.** The `allOf: [$ref EchoStyle]` wrapper does not hurt:
   `public EchoStyle? Style`, `enum EchoStyle { Plain, Shout, Whisper }` with `[EnumMember(Value = "plain")]`.
2. **Defaults are filled in client-side and always sent.** `EchoRequest()` sets `Repeat = 1;
   Style = EchoStyle.Plain;`, so `new EchoRequest { Message = "m" }` serializes as
   `{"message":"m","repeat":1,"style":"plain"}`. Nothing is `required`; every property is nullable.
3. **Single-schema errors are typed exceptions.** 404, 413, 415, 429, 500, 502, 503 and 504 each
   map to their own class (`QuotaExceeded : ApiException, IParsable` with `long? RetryAfterMs`),
   `4XX`/`5XX` map to `{ "XXX", ApiError.CreateFromDiscriminatorValue }`. Each class has a
   one-value enum for `code` (`QuotaExceeded_code`). The server `message` becomes
   `MessageEscaped` and overrides `Exception.Message`.
4. **oneOf + discriminator error bodies (400, 422) are not supported.** Kiota logs
   `Could not create error type for 422 in echo` and generates no `ForbiddenWord`,
   `OutputTooLarge`, `BadRequest`, `ValidationError`, `TooManySteps`, `EmptyPattern` or
   `ResultTooLarge` class at all. These statuses fall through to the `XXX` → `ApiError` mapping, so
   `ResponseStatusCode` (422/400) and `Code` (`"ForbiddenWord"`, the discriminator value) are
   right, but the variant's own fields (`word`, `field`, `reason`, `max`, `step_index`) are
   dropped (`ApiError` has `additionalProperties: false`, so no `AdditionalData` either).
   **Workaround:** Kiota's standard `BodyInspectionHandlerOption { InspectResponseBody = true }`
   on that request keeps a copy of the body, and Kiota's JSON parse node reads the one field:
   `(await ParseNodeFactoryRegistry.DefaultInstance.GetRootParseNodeAsync("application/json", option.ResponseBody)).GetChildNode("word")?.GetStringValue()`.
   Untyped, but no hand-written model or request.
5. **The 429 typed error is lost under Kiota's default retry.** `KiotaClientFactory` installs
   `RetryHandler`, which retries 429/503/504 three times. *Changed:* the server now sends
   `Retry-After: 1` and the handler waits exactly that, so the call takes about 3.5 s (4 requests
   1 s apart in the proxy log) instead of about 21 s (3 + 6 + 12 s of exponential back-off).
   *Unchanged:* it then throws `AggregateException: Too many retries performed. More than 3 retries encountered…`
   wrapping plain `ApiException`s, not `QuotaExceeded`. The demo trigger never succeeds, so the
   example still opts out per request with `new RetryHandlerOption { MaxRetry = 0 }` to get the
   typed error.
6. **`x-i6-error` (retryable) is ignored.** It appears nowhere in the generated code; the only
   trace is the operation description text.
7. **`x-amzn-errortype` and `Retry-After` are declared but not modeled.** The documents now declare
   both response headers (`x-amzn-errortype` as a per-status `enum`), but Kiota's C# output has no
   response-header models: regenerating changed only comments, `kiota-lock.json` and the base URL.
   Kiota keeps all response headers on the exception (case-insensitive):
   `error.ResponseHeaders.TryGetValue("x-amzn-errortype", out var types)` → `ForbiddenWord`,
   `"Retry-After"` → `1`.
8. **Transform union (oneOf, no discriminator, externally tagged): writes fine, reads empty.**
   `Transform : IComposedTypeWrapper` has `TransformMember1..4` (reverse, case, replace, truncate),
   each a one-property class. Setting one member serializes correctly:
   `new Transform { TransformMember2 = new() { Case = new() { Style = CaseStyle.Title } } }` →
   `{"case":{"style":"title"}}`; `{"reverse":{}}` works too. Reading does not:
   `Transform.CreateFromDiscriminatorValue` reads `parseNode.GetChildNode("")` and sets no
   member, so every `AppliedStep.Step` comes back with all four members `null`. The example reads
   the `StepKind Kind` enum instead. The member names are positional, not `Reverse`/`Case`.
9. **`stats` map:** `TransformResponse_stats : IAdditionalDataHolder` with no properties; the entries
   are in `AdditionalData` as boxed `decimal` (`chars_in Decimal 11`), not `ulong`. The example
   converts with `Convert.ToInt64`.
10. **Unsigned ranges are not enforced.** `int64` + `minimum: 0` (+ `maximum: 4294967295`) become
    `long?` (`RetryAfterMs`, `StepIndex`, `MaxChars`, `Repeated`); `repeat` (`int32`, 1..100) is
    `int?`. `minimum`, `maximum` and `x-i6-format` are not checked or documented, so
    `Repeat = 101` is sent and the server answers 400.
11. **Base URL baked in** (see above); the snapshot's `https://localhost:8443` is in the client.
12. **Cosmetics.** Classes are stamped `[GeneratedCode("Kiota", "1.0.0")]` although 1.40.0 made
    them; every file has `#pragma warning disable CS0618` and `#if NETSTANDARD2_1_OR_GREATER ||
    NETCOREAPP3_1_OR_GREATER` nullable blocks.
