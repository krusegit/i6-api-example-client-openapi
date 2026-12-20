// i6-example: calls echo-alpha and echo-beta through the i6 proxy with the Kiota-generated
// clients, checks every answer and shows a typed API error.
//
// Usage: i6-example [--proxy URL] [--help]
// The proxy URL is --proxy, else $I6_PROXY_URL, else http://127.0.0.1:8080.
// Exit codes: 0 = everything matched, 1 = unexpected result or platform down, 2 = bad command line.
using System.Net;
using I6Example.Client.EchoAlpha;
using I6Example.Client.EchoAlpha.Models;
using I6Example.Client.EchoBeta;
using I6Example.Client.EchoBeta.Models;
using Microsoft.Kiota.Abstractions;
using Microsoft.Kiota.Abstractions.Authentication;
using Microsoft.Kiota.Bundle;
using Microsoft.Kiota.Http.HttpClientLibrary;
using AlphaError = I6Example.Client.EchoAlpha.Models.ApiError;

const string Usage = """
    Usage: i6-example [--proxy URL]

    Calls echo-alpha and echo-beta through the i6 proxy and verifies the answers.

      --proxy URL   proxy base URL (default: $I6_PROXY_URL, else http://127.0.0.1:8080)
      -h, --help    show this help
    """;

var proxyArg = Environment.GetEnvironmentVariable("I6_PROXY_URL") is { Length: > 0 } env ? env : "http://127.0.0.1:8080";
for (var i = 0; i < args.Length; i++)
{
    if (args[i] is "-h" or "--help")
    {
        Console.WriteLine(Usage);
        return 0;
    }
    else if (args[i] == "--proxy" && i + 1 < args.Length)
    {
        proxyArg = args[++i];
    }
    else if (args[i].StartsWith("--proxy=", StringComparison.Ordinal))
    {
        proxyArg = args[i]["--proxy=".Length..];
    }
    else
    {
        Console.Error.WriteLine($"error: unexpected argument '{args[i]}' (see --help)");
        return 2;
    }
}

if (!Uri.TryCreate(proxyArg, UriKind.Absolute, out var proxyUri) || proxyUri.Scheme != Uri.UriSchemeHttp)
{
    Console.Error.WriteLine($"error: the proxy URL must be an absolute http:// URL, got '{proxyArg}'");
    return 2;
}

// A trailing slash makes new Uri(proxy, "echo-alpha") append to any path prefix.
var proxy = new Uri(proxyUri.AbsoluteUri.TrimEnd('/') + "/");

// The proxy speaks only HTTP/2 with prior knowledge over cleartext (h2c) and answers HTTP/1.1
// with 505. Kiota copies the HttpClient's default version and policy onto every request.
using var http = KiotaClientFactory.Create();
http.DefaultRequestVersion = HttpVersion.Version20;
http.DefaultVersionPolicy = HttpVersionPolicy.RequestVersionExact;

// One adapter per API. The base URL is always set explicitly to <proxy>/<api>: the generated
// client only falls back to the spec's server URL (the proxy address at snapshot time) when it is empty.
IRequestAdapter H2cAdapter(string api) =>
    new DefaultRequestAdapter(new AnonymousAuthenticationProvider(), httpClient: http)
    {
        BaseUrl = new Uri(proxy, api).AbsoluteUri,
    };

try
{
    var alpha = new EchoAlphaClient(H2cAdapter("echo-alpha"));

    var alphaInfo = await alpha.Info.GetAsync();
    if (alphaInfo is not { Name: "echo-alpha" })
    {
        throw new InvalidDataException($"echo-alpha info: name is '{alphaInfo?.Name}'");
    }

    Console.WriteLine($"echo-alpha info:    {alphaInfo.Name} {alphaInfo.Version}, instance {alphaInfo.Instance}, up {alphaInfo.UptimeMs} ms");

    var request = new EchoRequest { Message = "hello i6 ", Repeat = 3 };
    var reply = await alpha.Echo.PostAsync(request);
    if (reply is not { Repeated: 3, ServedBy: "echo-alpha" } || reply.Message != string.Concat(Enumerable.Repeat(request.Message, 3)))
    {
        throw new InvalidDataException($"echo-alpha echo: got \"{reply?.Message}\" (repeated {reply?.Repeated}, served by {reply?.ServedBy})");
    }

    Console.WriteLine($"echo-alpha echo:    \"{reply.Message}\" (repeated {reply.Repeated}, served by {reply.ServedBy})");

    var beta = new EchoBetaClient(H2cAdapter("echo-beta"));

    var betaInfo = await beta.Info.GetAsync();
    if (betaInfo is not { Name: "echo-beta" })
    {
        throw new InvalidDataException($"echo-beta info: name is '{betaInfo?.Name}'");
    }

    Console.WriteLine($"echo-beta info:     {betaInfo.Name} {betaInfo.Version}, instance {betaInfo.Instance}, up {betaInfo.UptimeMs} ms");

    const string Text = "hello from i6";
    var reverse = new ReverseRequest { Text = Text, Tags = ["example", "http2"], Uppercase = true };
    var reversed = await beta.Reverse.PostAsync(reverse);
    // The server reverses Unicode scalar values (Runes), then uppercases.
    var runes = Text.EnumerateRunes().ToList();
    var expected = string.Concat(runes.AsEnumerable().Reverse()).ToUpperInvariant();
    if (reversed is not { Tags: ["example", "http2"], ServedBy: "echo-beta" } || reversed.Reversed != expected || reversed.CharCount != runes.Count)
    {
        throw new InvalidDataException($"echo-beta reverse: got \"{reversed?.Reversed}\" ({reversed?.CharCount} chars, served by {reversed?.ServedBy}), expected \"{expected}\"");
    }

    Console.WriteLine($"echo-beta reverse:  \"{reversed.Reversed}\" ({reversed.CharCount} chars, tags [{string.Join(", ", reversed.Tags)}], served by {reversed.ServedBy})");

    // Typed error: repeat 0 breaks `minimum: 1`. Kiota does not validate, so the server answers
    // 400 and the client throws the generated ApiError (Kiota maps 4XX and 5XX to it).
    try
    {
        _ = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6 ", Repeat = 0 });
        throw new InvalidDataException("echo-alpha echo with repeat 0 succeeded, expected HTTP 400");
    }
    catch (AlphaError error)
    {
        if (error is not { ResponseStatusCode: 400, Code: "bad_request" })
        {
            throw new InvalidDataException($"echo-alpha echo with repeat 0: got HTTP {error.ResponseStatusCode} {error.Code}, expected 400 bad_request");
        }

        Console.WriteLine($"echo-alpha echo with repeat 0: HTTP {error.ResponseStatusCode} {error.Code}: {error.MessageEscaped}");
    }

    Console.WriteLine($"\nall checks passed against {proxy}");
    return 0;
}
catch (HttpRequestException e)
{
    Console.Error.WriteLine($"error: cannot reach the i6 proxy at {proxy} ({e.Message})");
    return 1;
}
catch (TaskCanceledException)
{
    Console.Error.WriteLine($"error: the i6 proxy at {proxy} did not answer in time");
    return 1;
}
catch (ApiException e)
{
    // Kiota promotes the server's `message` to Exception.Message for the generated ApiError.
    Console.Error.WriteLine($"error: unexpected HTTP {e.ResponseStatusCode} from {proxy}: {e.Message}");
    return 1;
}
catch (InvalidDataException e)
{
    Console.Error.WriteLine($"error: {e.Message}");
    return 1;
}
