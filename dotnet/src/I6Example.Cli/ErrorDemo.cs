using I6Example.Client.Generated;
using Microsoft.Kiota.Abstractions;
using Microsoft.Kiota.Http.HttpClientLibrary.Middleware.Options;
using EchoAlphaModels = I6Example.Client.Generated.Models.EchoAlpha;

namespace I6Example.Cli;

/// <summary>Shows what a Kiota client generated from the i6 document can do with an API error.</summary>
/// <remarks>
/// The i6 document declares only "200" responses, so Kiota generates no error model and no error
/// mapping: a 400 surfaces as a plain <see cref="ApiException"/> carrying the status code but not
/// the body. Kiota's <see cref="BodyInspectionHandlerOption"/> keeps a copy of the response body,
/// which is then read with <c>System.Text.Json</c> (see <see cref="ErrorBody"/>).
/// </remarks>
internal static class ErrorDemo
{
    /// <summary>Calls echo with <c>repeat: 0</c> and checks that the platform rejects it with 400.</summary>
    /// <param name="client">The generated client.</param>
    /// <param name="log">Check log.</param>
    /// <param name="output">Summary output.</param>
    /// <returns>A task.</returns>
    public static async Task RunAsync(I6ApiClient client, CheckLog log, TextWriter output)
    {
        output.WriteLine();
        output.WriteLine("error handling: echo-alpha echo with repeat 0 (expected HTTP 400)");
        var inspection = new BodyInspectionHandlerOption { InspectResponseBody = true };
        var request = new EchoAlphaModels.EchoRequest { Message = "nothing", Repeat = 0 };
        try
        {
            _ = await client.EchoAlpha.Echo.PostAsync(request, config => config.Options.Add(inspection));
            _ = log.Record("repeat 0 rejected", ok: false, "the request unexpectedly succeeded");
            return;
        }
        catch (ApiException e)
        {
            output.WriteLine($"  caught {e.GetType().FullName}: {e.Message}");
            _ = log.Equal("error status", 400, e.ResponseStatusCode);
        }

        byte[] body;
        using (var stream = inspection.ResponseBody)
        {
            body = stream is null ? [] : await ReadAllAsync(stream);
        }

        if (ErrorBody.TryParse(body, out var code, out var message))
        {
            _ = log.Record("error body", ok: true, $"code \"{code}\", message \"{message}\"");
        }
        else
        {
            _ = log.Record("error body", ok: false, $"not an i6 error envelope: {System.Text.Encoding.UTF8.GetString(body)}");
        }
    }

    private static async Task<byte[]> ReadAllAsync(Stream stream)
    {
        using var copy = new MemoryStream();
        await stream.CopyToAsync(copy);
        return copy.ToArray();
    }
}
