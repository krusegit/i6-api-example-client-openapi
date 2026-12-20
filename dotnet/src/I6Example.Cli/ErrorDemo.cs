using I6Example.Client.Generated;
using I6Example.Client.Generated.Models;

namespace I6Example.Cli;

/// <summary>Shows typed error handling with the generated client.</summary>
/// <remarks>
/// Every operation in the i6 document declares a <c>default</c> response with the shared
/// <c>ApiError</c> schema. Kiota turns that schema into <see cref="ApiError"/>, a subclass of
/// <see cref="Microsoft.Kiota.Abstractions.ApiException"/>, and maps it to every 4XX/5XX status,
/// so a rejected request throws <see cref="ApiError"/> with the decoded <c>error.code</c> and
/// <c>error.message</c>.
/// </remarks>
internal static class ErrorDemo
{
    /// <summary>
    /// Calls echo with <c>repeat: 0</c> and checks that the platform rejects it with 400.
    /// The document says <c>minimum: 1</c>, but the generated model is a plain <c>long?</c>
    /// and Kiota does not validate, so the request is sent and the server rejects it.
    /// </summary>
    /// <param name="client">The generated client.</param>
    /// <param name="log">Check log.</param>
    /// <param name="output">Summary output.</param>
    /// <returns>A task.</returns>
    public static async Task RunAsync(I6ApiClient client, CheckLog log, TextWriter output)
    {
        output.WriteLine();
        output.WriteLine("error handling: echo-alpha echo with repeat 0 (expected HTTP 400)");
        var request = new EchoAlphaEchoRequest { Message = "nothing", Repeat = 0 };
        try
        {
            _ = await client.EchoAlpha.Echo.PostAsync(request);
            _ = log.Record("repeat 0 rejected", ok: false, "the request unexpectedly succeeded");
        }
        catch (ApiError e)
        {
            output.WriteLine($"  caught {e.GetType().FullName} (HTTP {e.ResponseStatusCode})");
            _ = log.Equal("error status", 400, e.ResponseStatusCode);
            _ = log.Equal("error.code", "bad_request", e.Error?.Code);
            _ = log.Record("error.message", !string.IsNullOrEmpty(e.Error?.Message), $"\"{e.Error?.Message}\"");
        }
    }
}
