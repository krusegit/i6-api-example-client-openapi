using System.Text.Json;

namespace I6Example.Cli;

/// <summary>
/// Reads the platform's error envelope <c>{"error":{"code":..,"message":..}}</c> from raw bytes.
/// The OpenAPI document does not describe this shape, so there is no generated type for it.
/// </summary>
internal static class ErrorBody
{
    /// <summary>Extracts <c>error.code</c> and <c>error.message</c>.</summary>
    /// <param name="utf8Json">Raw response body.</param>
    /// <param name="code">The error code, when found.</param>
    /// <param name="message">The error message, when found.</param>
    /// <returns>Whether the body is a well-formed error envelope.</returns>
    public static bool TryParse(ReadOnlyMemory<byte> utf8Json, out string code, out string message)
    {
        code = message = string.Empty;
        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(utf8Json);
        }
        catch (JsonException)
        {
            return false;
        }

        using (document)
        {
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object
                || !root.TryGetProperty("error", out var error)
                || error.ValueKind != JsonValueKind.Object
                || !error.TryGetProperty("code", out var codeElement)
                || codeElement.ValueKind != JsonValueKind.String
                || !error.TryGetProperty("message", out var messageElement)
                || messageElement.ValueKind != JsonValueKind.String)
            {
                return false;
            }

            code = codeElement.GetString()!;
            message = messageElement.GetString()!;
            return true;
        }
    }
}
