using System.Globalization;

namespace I6Example.Cli;

/// <summary>Prints one line per verification and counts the failures.</summary>
/// <param name="output">Where the lines go.</param>
internal sealed class CheckLog(TextWriter output)
{
    /// <summary>Number of failed checks so far.</summary>
    public int Failures { get; private set; }

    /// <summary>Records a check that <paramref name="actual"/> equals <paramref name="expected"/>.</summary>
    /// <typeparam name="T">Compared value type.</typeparam>
    /// <param name="what">Human-readable name of the check.</param>
    /// <param name="expected">Expected value.</param>
    /// <param name="actual">Value returned by the platform.</param>
    /// <returns>Whether the check passed.</returns>
    public bool Equal<T>(string what, T expected, T actual)
    {
        var ok = EqualityComparer<T>.Default.Equals(expected, actual);
        var detail = ok
            ? Show(actual)
            : string.Create(CultureInfo.InvariantCulture, $"expected {Show(expected)}, got {Show(actual)}");
        return Record(what, ok, detail);
    }

    /// <summary>Records a check with an arbitrary outcome.</summary>
    /// <param name="what">Human-readable name of the check.</param>
    /// <param name="ok">Whether it passed.</param>
    /// <param name="detail">What was observed.</param>
    /// <returns><paramref name="ok"/>.</returns>
    public bool Record(string what, bool ok, string detail)
    {
        if (!ok)
        {
            Failures++;
        }

        output.WriteLine($"  [{(ok ? "ok" : "FAIL")}] {what}: {detail}");
        return ok;
    }

    private static string Show<T>(T value) => value switch
    {
        null => "null",
        string s => $"\"{s}\"",
        IFormattable f => f.ToString(null, CultureInfo.InvariantCulture),
        _ => value.ToString() ?? string.Empty,
    };
}
