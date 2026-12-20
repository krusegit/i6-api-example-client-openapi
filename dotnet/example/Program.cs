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
using Microsoft.Kiota.Abstractions.Serialization;
using Microsoft.Kiota.Bundle;
using Microsoft.Kiota.Http.HttpClientLibrary.Middleware.Options;
using AlphaError = I6Example.Client.EchoAlpha.Models.ApiError;
using BetaError = I6Example.Client.EchoBeta.Models.ApiError;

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
        // Kiota cannot decode the echoed `step` (no discriminator), so read the StepKind enum instead.
        Console.WriteLine($"  step {step.StepIndex}: {step.Kind,-8} -> \"{step.Output}\"");
    }

    // map<string, uint64> becomes an empty class whose entries land in AdditionalData (boxed numbers).
    var stats = (transformed?.Stats?.AdditionalData ?? new Dictionary<string, object>())
        .ToDictionary(kv => kv.Key, kv => Convert.ToInt64(kv.Value, System.Globalization.CultureInfo.InvariantCulture));
    Console.WriteLine($"stats {string.Join(", ", stats.Select(kv => $"{kv.Key}={kv.Value}"))}");
    Check(
        transformed is { Result: "erehT", Applied.Count: 4 }
            && stats.GetValueOrDefault("chars_in") == 11 && stats.GetValueOrDefault("chars_out") == 5 && stats.GetValueOrDefault("steps") == 4,
        "transform does not match");

    // Errors with a single schema per status (404, 413, 415, 429, 500, 502, 503, 504) get their own
    // generated exception class. The 400 and 422 bodies are oneOf + discriminator; Kiota cannot
    // build an error type for them ("Could not create error type for 422 in echo") and falls back
    // to the 4XX/5XX ApiError {Code, Message}. Their extra fields are only in the raw body, which
    // Kiota's BodyInspectionHandler keeps when asked to; Kiota's own JSON parse node reads it.
    Header("error: ForbiddenWord");
    var forbiddenBody = new BodyInspectionHandlerOption { InspectResponseBody = true };
    var forbidden = await Expect<AlphaError>(() =>
        alpha.Echo.PostAsync(new EchoRequest { Message = "top secret plan" }, c => c.Options.Add(forbiddenBody)));
    var word = (await ErrorBody(forbiddenBody)).GetChildNode("word")?.GetStringValue();
    // The document declares x-amzn-errortype (an enum per status), but Kiota does not model
    // response headers: it is a raw string in ResponseHeaders, like every other header.
    var errorType = ResponseHeader(forbidden, "x-amzn-errortype");
    Console.WriteLine($"HTTP {forbidden.ResponseStatusCode} {forbidden.Code} (x-amzn-errortype {errorType}): {forbidden.Message} (word: {word})");
    Check(forbidden is { ResponseStatusCode: 422, Code: "ForbiddenWord" } && word == "secret", "expected 422 ForbiddenWord with word 'secret'");

    Header("error: QuotaExceeded");
    // 429 has its own class with a typed RetryAfterMs. Kiota's default RetryHandler retries 429,
    // 503 and 504 by itself, waiting the Retry-After seconds (3 retries 1 s apart here), and then
    // throws an AggregateException of plain ApiExceptions, losing the typed error. This trigger
    // never succeeds, so turn the retries off to get the QuotaExceeded.
    var quota = await Expect<QuotaExceeded>(() =>
        alpha.Echo.PostAsync(new EchoRequest { Message = "trigger:quota" }, c => c.Options.Add(new RetryHandlerOption { MaxRetry = 0 })));
    var retryAfter = ResponseHeader(quota, "Retry-After");
    Console.WriteLine($"HTTP {quota.ResponseStatusCode} {quota.Code}: {quota.Message} (retry_after_ms: {quota.RetryAfterMs}, Retry-After: {retryAfter})");
    Check(quota is { ResponseStatusCode: 429, RetryAfterMs: 1000 } && retryAfter == "1", "expected 429 QuotaExceeded, retry_after_ms 1000, Retry-After 1");

    Header("error: ValidationError");
    var invalidBody = new BodyInspectionHandlerOption { InspectResponseBody = true };
    var invalid = await Expect<AlphaError>(() =>
        alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6 ", Repeat = 101 }, c => c.Options.Add(invalidBody)));
    var invalidFields = await ErrorBody(invalidBody);
    var field = invalidFields.GetChildNode("field")?.GetStringValue();
    var reason = invalidFields.GetChildNode("reason")?.GetStringValue();
    Console.WriteLine($"HTTP {invalid.ResponseStatusCode} {invalid.Code}: field {field}, reason {reason}");
    Check(invalid is { ResponseStatusCode: 400, Code: "ValidationError" } && field == "repeat", "expected 400 ValidationError on field 'repeat'");

    Header("error: TooManySteps");
    var tooManyBody = new BodyInspectionHandlerOption { InspectResponseBody = true };
    var tooManySteps = Enumerable.Range(0, 17).Select(_ => new Transform { TransformMember1 = new() { Reverse = new() } }).ToList();
    var tooMany = await Expect<BetaError>(() =>
        beta.Transform.PostAsync(new TransformRequest { Text = "x", Steps = tooManySteps }, c => c.Options.Add(tooManyBody)));
    var max = (await ErrorBody(tooManyBody)).GetChildNode("max")?.GetLongValue();
    Console.WriteLine($"HTTP {tooMany.ResponseStatusCode} {tooMany.Code}: {tooMany.Message} (max: {max})");
    Check(tooMany is { ResponseStatusCode: 400, Code: "TooManySteps" } && max == 16, "expected 400 TooManySteps with max 16");

    Header("error: EmptyPattern");
    var emptyBody = new BodyInspectionHandlerOption { InspectResponseBody = true };
    var emptyStep = new Transform { TransformMember3 = new() { Replace = new() { From = "", To = "y" } } };
    var empty = await Expect<BetaError>(() =>
        beta.Transform.PostAsync(new TransformRequest { Text = "x", Steps = [emptyStep] }, c => c.Options.Add(emptyBody)));
    var stepIndex = (await ErrorBody(emptyBody)).GetChildNode("step_index")?.GetLongValue();
    Console.WriteLine($"HTTP {empty.ResponseStatusCode} {empty.Code}: {empty.Message} (step_index: {stepIndex})");
    Check(empty is { ResponseStatusCode: 422, Code: "EmptyPattern" } && stepIndex == 0, "expected 422 EmptyPattern with step_index 0");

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

// Parses the error body that BodyInspectionHandlerOption captured, with Kiota's JSON parse node.
static async Task<IParseNode> ErrorBody(BodyInspectionHandlerOption captured)
{
    await using var stream = captured.ResponseBody;
    return await ParseNodeFactoryRegistry.DefaultInstance.GetRootParseNodeAsync("application/json", stream);
}
