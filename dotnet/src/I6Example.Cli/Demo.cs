using System.Globalization;
using I6Example.Client;
using I6Example.Client.Generated;
using EchoAlphaModels = I6Example.Client.Generated.Models.EchoAlpha;
using EchoBetaModels = I6Example.Client.Generated.Models.EchoBeta;

namespace I6Example.Cli;

/// <summary>
/// The scenario run by the CLI. Every request and every model comes from the Kiota-generated
/// client in <c>I6Example.Client.Generated</c>; nothing here spells out a URL path or a DTO.
/// </summary>
internal static class Demo
{
    private const string EchoMessage = "hello from .NET";
    private const int EchoRepeat = 3;
    private const string ReverseText = "héllo 👋";
    private static readonly string[] ReverseTags = ["dotnet", "kiota"];

    /// <summary>Runs the scenario against the proxy.</summary>
    /// <param name="proxyUrl">Proxy base URL.</param>
    /// <param name="output">Where the summary is printed.</param>
    /// <returns>The process exit code: 0 when every check passed, otherwise 1.</returns>
    public static async Task<int> RunAsync(Uri proxyUrl, TextWriter output)
    {
        using var http = H2cRequestAdapterFactory.CreateHttpClient();
        var client = new I6ApiClient(H2cRequestAdapterFactory.CreateRequestAdapter(proxyUrl, http));
        var log = new CheckLog(output);

        output.WriteLine($"i6 example client (.NET, Kiota-generated) -> {proxyUrl} (HTTP/2 cleartext)");
        await EchoAlphaAsync(client, log, output);
        await EchoBetaAsync(client, log, output);
        await ErrorDemo.RunAsync(client, log, output);

        output.WriteLine();
        output.WriteLine(log.Failures == 0 ? "All checks passed." : $"{log.Failures} check(s) FAILED.");
        return log.Failures == 0 ? 0 : 1;
    }

    private static async Task EchoAlphaAsync(I6ApiClient client, CheckLog log, TextWriter output)
    {
        output.WriteLine();
        output.WriteLine("echo-alpha");
        var info = await client.EchoAlpha.Info.GetAsync() ?? throw EmptyBody("GET echo-alpha info");
        output.WriteLine($"  info: {info.Name} {info.Version}, instance {info.Instance}, up {Uptime(info.UptimeMs)}");
        _ = log.Equal("info.name", "echo-alpha", info.Name);

        var request = new EchoAlphaModels.EchoRequest { Message = EchoMessage, Repeat = EchoRepeat };
        var echo = await client.EchoAlpha.Echo.PostAsync(request) ?? throw EmptyBody("POST echo-alpha echo");
        output.WriteLine($"  echo(\"{EchoMessage}\", repeat {EchoRepeat}) served by {echo.ServedBy}, instance {echo.Instance}");
        _ = log.Equal("echo.message", Expectations.Repeated(EchoMessage, EchoRepeat), echo.Message);
        _ = log.Equal("echo.repeated", EchoRepeat, echo.Repeated);
        _ = log.Record("echo.served_by", Expectations.IsServedBy(echo.ServedBy, "echo-alpha"), $"\"{echo.ServedBy}\"");
    }

    private static async Task EchoBetaAsync(I6ApiClient client, CheckLog log, TextWriter output)
    {
        output.WriteLine();
        output.WriteLine("echo-beta");
        var info = await client.EchoBeta.Info.GetAsync() ?? throw EmptyBody("GET echo-beta info");
        output.WriteLine($"  info: {info.Name} {info.Version}, instance {info.Instance}, up {Uptime(info.UptimeMs)}");
        _ = log.Equal("info.name", "echo-beta", info.Name);

        var request = new EchoBetaModels.ReverseRequest { Text = ReverseText, Tags = [.. ReverseTags], Uppercase = true };
        var reverse = await client.EchoBeta.Reverse.PostAsync(request) ?? throw EmptyBody("POST echo-beta reverse");
        output.WriteLine($"  reverse(\"{ReverseText}\", uppercase) served by {reverse.ServedBy}, instance {reverse.Instance}");
        _ = log.Equal("reverse.reversed", Expectations.Reversed(ReverseText, uppercase: true), reverse.Reversed);
        _ = log.Equal("reverse.char_count", (long)Expectations.ScalarCount(ReverseText), reverse.CharCount);
        var tags = reverse.Tags ?? [];
        _ = log.Record("reverse.tags", tags.SequenceEqual(ReverseTags), $"[{string.Join(", ", tags)}]");
        _ = log.Record("reverse.served_by", Expectations.IsServedBy(reverse.ServedBy, "echo-beta"), $"\"{reverse.ServedBy}\"");
    }

    private static string Uptime(long? milliseconds) =>
        milliseconds is { } ms
            ? TimeSpan.FromMilliseconds(ms).ToString(@"d\.hh\:mm\:ss", CultureInfo.InvariantCulture)
            : "unknown";

    private static InvalidOperationException EmptyBody(string operation) =>
        new($"{operation} returned no body");
}
