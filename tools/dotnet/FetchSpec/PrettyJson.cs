using System.Globalization;
using System.Text;
using System.Text.Json;

namespace I6Example.Tools;

/// <summary>
/// Re-serialises JSON in the repository's canonical snapshot layout, byte-compatible with
/// Python's <c>json.dumps(obj, indent=2, ensure_ascii=False) + "\n"</c>, so every language in
/// the repository writes the identical file.
/// </summary>
/// <remarks>
/// Rules: 2-space indent, <c>"key": value</c>, member order as received, empty containers as
/// <c>{}</c>/<c>[]</c>, LF line endings on every OS, one trailing newline, non-ASCII written as-is;
/// only <c>"</c>, <c>\</c> and control characters are escaped (lower-case <c>\u00xx</c>).
/// Numbers are copied verbatim (Python would rewrite e.g. <c>1e5</c> as <c>100000.0</c>; the i6
/// document has no such numbers).
/// </remarks>
internal static class PrettyJson
{
    /// <summary>Formats a UTF-8 JSON document.</summary>
    /// <param name="utf8Json">The JSON as received.</param>
    /// <returns>The canonical UTF-8 bytes (no BOM).</returns>
    public static byte[] Format(ReadOnlyMemory<byte> utf8Json)
    {
        using var document = JsonDocument.Parse(utf8Json);
        var builder = new StringBuilder();
        Write(builder, document.RootElement, 0);
        _ = builder.Append('\n');
        return new UTF8Encoding(encoderShouldEmitUTF8Identifier: false).GetBytes(builder.ToString());
    }

    private static void Write(StringBuilder sb, JsonElement element, int depth)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Object:
                WriteContainer(sb, '{', '}', element.EnumerateObject().ToList(), depth, (s, p) =>
                {
                    WriteString(s, p.Name);
                    _ = s.Append(": ");
                    Write(s, p.Value, depth + 1);
                });
                break;
            case JsonValueKind.Array:
                WriteContainer(sb, '[', ']', element.EnumerateArray().ToList(), depth, (s, e) => Write(s, e, depth + 1));
                break;
            case JsonValueKind.String:
                WriteString(sb, element.GetString()!);
                break;
            case JsonValueKind.Number:
                _ = sb.Append(element.GetRawText());
                break;
            case JsonValueKind.True:
                _ = sb.Append("true");
                break;
            case JsonValueKind.False:
                _ = sb.Append("false");
                break;
            case JsonValueKind.Null:
                _ = sb.Append("null");
                break;
            case JsonValueKind.Undefined:
            default:
                throw new InvalidOperationException($"Unexpected JSON value kind {element.ValueKind}.");
        }
    }

    private static void WriteContainer<T>(
        StringBuilder sb, char open, char close, List<T> items, int depth, Action<StringBuilder, T> writeItem)
    {
        _ = sb.Append(open);
        if (items.Count == 0)
        {
            _ = sb.Append(close);
            return;
        }

        for (var i = 0; i < items.Count; i++)
        {
            _ = sb.Append(i == 0 ? "\n" : ",\n").Append(' ', (depth + 1) * 2);
            writeItem(sb, items[i]);
        }

        _ = sb.Append('\n').Append(' ', depth * 2).Append(close);
    }

    private static void WriteString(StringBuilder sb, string value)
    {
        _ = sb.Append('"');
        foreach (var c in value)
        {
            _ = c switch
            {
                '"' => sb.Append("\\\""),
                '\\' => sb.Append("\\\\"),
                '\n' => sb.Append("\\n"),
                '\r' => sb.Append("\\r"),
                '\t' => sb.Append("\\t"),
                '\b' => sb.Append("\\b"),
                '\f' => sb.Append("\\f"),
                < ' ' => sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture)),
                _ => sb.Append(c),
            };
        }

        _ = sb.Append('"');
    }
}
