using System.Globalization;
using System.Text;

namespace I6Example.Cli;

/// <summary>
/// What the example expects the echo APIs to return, computed locally from the request.
/// Pure functions so they can be unit tested without the platform.
/// </summary>
/// <remarks>
/// "Characters" are Unicode scalar values (<see cref="Rune"/>s), not UTF-16 code units and not
/// grapheme clusters: "👋" is one character (two UTF-16 units), and "e" + U+0301 is two.
/// </remarks>
internal static class Expectations
{
    /// <summary>The message concatenated <paramref name="repeat"/> times.</summary>
    /// <param name="message">The echoed message.</param>
    /// <param name="repeat">How many copies; must not be negative.</param>
    /// <returns>The expected repeated text.</returns>
    public static string Repeated(string message, int repeat)
    {
        ArgumentNullException.ThrowIfNull(message);
        ArgumentOutOfRangeException.ThrowIfNegative(repeat);
        return string.Concat(Enumerable.Repeat(message, repeat));
    }

    /// <summary>Reverses <paramref name="text"/> by Unicode scalar value, then optionally upper-cases it.</summary>
    /// <param name="text">The input text.</param>
    /// <param name="uppercase">Whether the result is upper-cased (invariant culture).</param>
    /// <returns>The expected reversed text.</returns>
    public static string Reversed(string text, bool uppercase)
    {
        ArgumentNullException.ThrowIfNull(text);
        var runes = text.EnumerateRunes().ToArray();
        Array.Reverse(runes);
        var builder = new StringBuilder(text.Length);
        foreach (var rune in runes)
        {
            _ = builder.Append(rune.ToString());
        }

        var reversed = builder.ToString();
        return uppercase ? reversed.ToUpper(CultureInfo.InvariantCulture) : reversed;
    }

    /// <summary>Number of Unicode scalar values in <paramref name="text"/>.</summary>
    /// <param name="text">The input text.</param>
    /// <returns>The scalar value count.</returns>
    public static int ScalarCount(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        return text.EnumerateRunes().Count();
    }

    /// <summary>Whether a <c>served_by</c> value names the API that was called.</summary>
    /// <param name="servedBy">The value reported by the platform.</param>
    /// <param name="apiName">The API that was called, e.g. <c>echo-alpha</c>.</param>
    /// <returns>True when they match exactly (ordinal).</returns>
    public static bool IsServedBy(string? servedBy, string apiName) =>
        string.Equals(servedBy, apiName, StringComparison.Ordinal);
}
