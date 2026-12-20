// i6-example: calls echo-alpha and echo-beta through the i6 proxy with the Kiota-generated
// clients, checks every answer and shows how each typed API error surfaces.
//
// Usage: i6-example [BASE_URL] [--help]
// The base URL is the argument, else $I6_BASE_URL, else https://localhost:8443.
// Trust a private CA the standard way (Linux/macOS: SSL_CERT_FILE=/path/ca.pem); nothing here touches TLS.
// Exit codes: 0 = everything matched, 1 = unexpected result or platform down, 2 = bad command line.
using I6Example.Client.EchoAlpha;
using I6Example.Client.EchoAlpha.Models;
using I6Example.Client.EchoBeta;
using I6Example.Client.EchoBeta.Models;
using Microsoft.Kiota.Abstractions;
using Microsoft.Kiota.Abstractions.Authentication;
using Microsoft.Kiota.Bundle;
using Microsoft.Kiota.Http.HttpClientLibrary.Middleware.Options;

// Both documents define ValidationError and UnknownError, so each API has its own class.
using AlphaUnknownError = I6Example.Client.EchoAlpha.Models.UnknownError;
using AlphaValidationError = I6Example.Client.EchoAlpha.Models.ValidationError;
using BetaValidationError = I6Example.Client.EchoBeta.Models.ValidationError;

const string Usage = """
    Usage: i6-example [BASE_URL]

    Calls echo-alpha and echo-beta through the i6 proxy and verifies the answers.

      BASE_URL     proxy base URL (default: $I6_BASE_URL, else https://localhost:8443)
      -h, --help   show this help
    """;

var defaultBase = Environment.GetEnvironmentVariable("I6_BASE_URL") is { Length: > 0 } env ? env : "https://localhost:8443";
string baseArg;
switch (args)
{
    case ["-h" or "--help"]:
        Console.WriteLine(Usage);
        return 0;
    case []:
        baseArg = defaultBase;
        break;
    case [var url] when !url.StartsWith('-'):
        baseArg = url;
        break;
    default:
        Console.Error.WriteLine(Usage);
        return 2;
}

if (!Uri.TryCreate(baseArg, UriKind.Absolute, out var baseUri) || baseUri.Scheme is not ("https" or "http"))
{
    Console.Error.WriteLine($"error: the base URL must be an absolute https:// or http:// URL, got '{baseArg}'");
    return 2;
}

var root = baseUri.AbsoluteUri.TrimEnd('/');

// The default Kiota adapter with default settings (its own HttpClient from KiotaClientFactory:
// HTTP/1.1 or HTTP/2 via ALPN). The base URL is always set: the generated client only falls
// back to the document's `servers` URL (the proxy address at snapshot time) when it is empty.
using var alphaAdapter = new DefaultRequestAdapter(new AnonymousAuthenticationProvider()) { BaseUrl = $"{root}/echo-alpha" };
using var betaAdapter = new DefaultRequestAdapter(new AnonymousAuthenticationProvider()) { BaseUrl = $"{root}/echo-beta" };
var alpha = new EchoAlphaClient(alphaAdapter);
var beta = new EchoBetaClient(betaAdapter);

try
{
    Header("echo (plain)");
    // Kiota's constructor fills the spec defaults (Repeat = 1, Style = EchoStyle.Plain), so they are sent.
    var plain = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6 ", Repeat = 3 });
    Console.WriteLine($"message \"{plain?.Message}\", repeated {plain?.Repeated}, style {plain?.Style}");
    Check(plain is { Message: "hello i6 hello i6 hello i6 ", Repeated: 3, Style: EchoStyle.Plain }, "plain echo does not match");

    Header("echo (style: shout)");
    var shout = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6", Repeat = 2, Style = EchoStyle.Shout });
    Console.WriteLine($"message \"{shout?.Message}\", style {shout?.Style}");
    Check(shout is { Message: "HELLO I6HELLO I6", Style: EchoStyle.Shout }, "shout echo does not match");

    Header("transform");
    // Transform is a oneOf without discriminator; Kiota wraps it in a composed type with one
    // property per member (TransformMember1..4 = reverse, case, replace, truncate). Set exactly one.
    var transformed = await beta.Transform.PostAsync(new TransformRequest
    {
        Text = "hello world",
        Steps =
        [
            new() { TransformMember2 = new() { Case = new() { Style = CaseStyle.Title } } },
            new() { TransformMember3 = new() { Replace = new() { From = "World", To = "There" } } },
            new() { TransformMember1 = new() { Reverse = new() } },
            new() { TransformMember4 = new() { Truncate = new() { MaxChars = 5 } } },
        ],
    });
    Console.WriteLine($"result \"{transformed?.Result}\"");
    foreach (var step in transformed?.Applied ?? [])
    {
        // Kiota cannot decode the echoed `step` (all four members stay null), so the step is
        // printed from the StepKind enum.
        var decoded = step.Step is { TransformMember1: null, TransformMember2: null, TransformMember3: null, TransformMember4: null } ? "not decoded" : "decoded";
        Console.WriteLine($"  step {step.StepIndex}: {step.Kind,-8} (step: {decoded}) -> \"{step.Output}\"");
    }

    // map<string, uint64> becomes an empty class whose entries land in AdditionalData (boxed numbers).
    var stats = (transformed?.Stats?.AdditionalData ?? new Dictionary<string, object>())
        .ToDictionary(kv => kv.Key, kv => Convert.ToInt64(kv.Value, System.Globalization.CultureInfo.InvariantCulture));
    Console.WriteLine($"stats {string.Join(", ", stats.Select(kv => $"{kv.Key}={kv.Value}"))}");
    Check(
        transformed is { Result: "erehT", Applied.Count: 4 }
            && stats.GetValueOrDefault("chars_in") == 11 && stats.GetValueOrDefault("chars_out") == 5 && stats.GetValueOrDefault("steps") == 4,
        "transform does not match");

    // Every declared error status has exactly one schema, and Kiota generates one exception class
    // per status (400 ValidationError, 422 ForbiddenWord/ResultTooLarge, 429 QuotaExceeded, …),
    // each with its own fields and a one-value `code` enum. Undeclared 4xx/5xx map to UnknownError.
    Header("error: ForbiddenWord");
    var forbidden = await Expect<ForbiddenWord>(() => alpha.Echo.PostAsync(new EchoRequest { Message = "top secret plan" }));
    Console.WriteLine($"{Status(forbidden, forbidden.Code?.ToString())}: {forbidden.Message} (word: {forbidden.Word})");
    Check(forbidden is { ResponseStatusCode: 422, Word: "secret" }, "expected 422 ForbiddenWord with word 'secret'");

    Header("error: QuotaExceeded");
    // Kiota's default RetryHandler retries 429, 503 and 504 by itself (3 times, waiting the
    // Retry-After seconds) and then throws an AggregateException of plain ApiExceptions, losing
    // the typed error. This trigger never succeeds, so turn the retries off to get QuotaExceeded.
    var quota = await Expect<QuotaExceeded>(() =>
        alpha.Echo.PostAsync(new EchoRequest { Message = "trigger:quota" }, c => c.Options.Add(new RetryHandlerOption { MaxRetry = 0 })));
    // Retry-After is declared but not modeled: like x-amzn-errortype it is a raw ResponseHeaders string.
    var retryAfter = ResponseHeader(quota, "Retry-After");
    Console.WriteLine($"{Status(quota, quota.Code?.ToString())}: {quota.Message} (retry_after_ms: {quota.RetryAfterMs}, Retry-After: {retryAfter})");
    Check(quota is { ResponseStatusCode: 429, RetryAfterMs: 1000 } && retryAfter == "1", "expected 429 QuotaExceeded, retry_after_ms 1000, Retry-After 1");

    Header("error: ValidationError (repeat)");
    // `repeat` is `int?`: its minimum 1 is not checked client-side, so 0 reaches the server.
    var repeat = await Expect<AlphaValidationError>(() => alpha.Echo.PostAsync(new EchoRequest { Message = "m", Repeat = 0 }));
    Console.WriteLine($"{Status(repeat, repeat.Code?.ToString())}: field {repeat.Field}, reason {repeat.Reason}");
    Check(repeat is { ResponseStatusCode: 400, Field: "repeat", Reason: "must be at least 1, got 0" }, "expected 400 ValidationError on field 'repeat'");

    Header("error: ValidationError (steps)");
    var tooManySteps = Enumerable.Range(0, 17).Select(_ => new Transform { TransformMember1 = new() { Reverse = new() } }).ToList();
    var tooMany = await Expect<BetaValidationError>(() => beta.Transform.PostAsync(new TransformRequest { Text = "x", Steps = tooManySteps }));
    Console.WriteLine($"{Status(tooMany, tooMany.Code?.ToString())}: field {tooMany.Field}, reason {tooMany.Reason}");
    Check(tooMany is { ResponseStatusCode: 400, Field: "steps", Reason: "must have at most 16 items" }, "expected 400 ValidationError on field 'steps'");

    Header("error: ValidationError (empty pattern)");
    // `from` has minLength 1, but Kiota does not check it, so the server refuses the empty pattern.
    var emptyStep = new Transform { TransformMember3 = new() { Replace = new() { From = "", To = "x" } } };
    var empty = await Expect<BetaValidationError>(() => beta.Transform.PostAsync(new TransformRequest { Text = "x", Steps = [emptyStep] }));
    Console.WriteLine($"{Status(empty, empty.Code?.ToString())}: field {empty.Field}, reason {empty.Reason}");
    Check(empty is { ResponseStatusCode: 400, Field: "steps[0].replace.from" }, "expected 400 ValidationError on field 'steps[0].replace.from'");

    Header("error: ResultTooLarge");
    var growing = new TransformRequest
    {
        Text = new string('a', 200),
        Steps =
        [
            new() { TransformMember1 = new() { Reverse = new() } },
            new() { TransformMember3 = new() { Replace = new() { From = "a", To = new string('b', 64) } } },
        ],
    };
    var tooLarge = await Expect<ResultTooLarge>(() => beta.Transform.PostAsync(growing));
    Console.WriteLine($"{Status(tooLarge, tooLarge.Code?.ToString())}: {tooLarge.Message} (step_index: {tooLarge.StepIndex}, max_chars: {tooLarge.MaxChars})");
    Check(tooLarge is { ResponseStatusCode: 422, StepIndex: 1, MaxChars: 10000 }, "expected 422 ResultTooLarge at step_index 1, max_chars 10000");

    Header("error: UnknownError (4XX fallback)");
    // `info` declares no 400. A base URL with an empty path segment (<base>//echo-alpha) makes the
    // proxy refuse the request target with a 400 ValidationError, which the client only knows as
    // the open `4XX` UnknownError: `code` and `message` are typed, the rest is in AdditionalData.
    // (A trailing slash on BaseUrl is trimmed by the adapter, and System.Uri removes `x/..`.)
    using var oddAdapter = new DefaultRequestAdapter(new AnonymousAuthenticationProvider()) { BaseUrl = $"{root}//echo-alpha" };
    var unknown = await Expect<AlphaUnknownError>(() => new EchoAlphaClient(oddAdapter).Info.GetAsync());
    var extra = unknown.AdditionalData.AsReadOnly();
    Console.WriteLine($"{Status(unknown, unknown.Code)}: {unknown.Message} (extra members: {string.Join(", ", extra.Select(kv => $"{kv.Key} \"{kv.Value}\""))})");
    Check(
        unknown is { ResponseStatusCode: 400, Code: "ValidationError" }
            && extra.GetValueOrDefault("field") is "" && extra.GetValueOrDefault("reason") is "empty path segment",
        "expected 400 UnknownError with code ValidationError, field '' and reason 'empty path segment'");

    Console.WriteLine($"\nall checks passed against {root}");
    return 0;
}
catch (HttpRequestException e)
{
    var cause = e.InnerException is { } inner && inner.Message != e.Message ? $": {inner.Message}" : "";
    Console.Error.WriteLine($"error: cannot reach the i6 proxy at {root} ({e.Message}{cause})");
    return 1;
}
catch (TaskCanceledException)
{
    Console.Error.WriteLine($"error: the i6 proxy at {root} did not answer in time");
    return 1;
}
catch (ApiException e)
{
    // Every generated error class promotes the server's `message` to Exception.Message.
    Console.Error.WriteLine($"error: unexpected HTTP {e.ResponseStatusCode} ({e.GetType().Name}) from {root}: {e.Message}");
    return 1;
}
catch (InvalidDataException e)
{
    Console.Error.WriteLine($"error: {e.Message}");
    return 1;
}

static void Header(string title) => Console.WriteLine($"\n== {title}");

static void Check(bool ok, string what)
{
    if (!ok)
    {
        throw new InvalidDataException(what);
    }
}

// Runs a call that must fail with the generated exception type T and returns that exception.
static async Task<T> Expect<T>(Func<Task> call)
    where T : ApiException
{
    try
    {
        await call();
    }
    catch (T e)
    {
        return e;
    }

    throw new InvalidDataException($"the call succeeded, expected {typeof(T).Name}");
}

// One response header of an API error (Kiota keeps them all, matched case-insensitively), or null.
static string? ResponseHeader(ApiException e, string name) =>
    e.ResponseHeaders.TryGetValue(name, out var values) ? values.FirstOrDefault() : null;

// "HTTP <status> <code> (x-amzn-errortype <header>)", after checking that the header equals the
// body's `code`. The header is declared per status (a one-value enum), but Kiota does not model
// response headers, so it is the raw string from ResponseHeaders.
static string Status(ApiException e, string? code)
{
    var errorType = ResponseHeader(e, "x-amzn-errortype");
    Check(code is not null && errorType == code, $"x-amzn-errortype '{errorType}' does not match code '{code}'");
    return $"HTTP {e.ResponseStatusCode} {code} (x-amzn-errortype {errorType})";
}
