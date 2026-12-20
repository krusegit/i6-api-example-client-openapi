using I6Example.Cli;

namespace I6Example.Tests;

public sealed class ExpectationsTests
{
    [Theory]
    [InlineData("hi", 3, "hihihi")]
    [InlineData("héllo 👋", 2, "héllo 👋héllo 👋")]
    [InlineData("x", 1, "x")]
    [InlineData("x", 0, "")]
    public void RepeatedConcatenatesCopies(string message, int repeat, string expected) =>
        Assert.Equal(expected, Expectations.Repeated(message, repeat));

    [Fact]
    public void RepeatedRejectsNegativeCounts() =>
        Assert.Throws<ArgumentOutOfRangeException>(() => Expectations.Repeated("x", -1));

    [Theory]
    [InlineData("abc", false, "cba")]
    [InlineData("abc", true, "CBA")]
    [InlineData("héllo 👋", false, "👋 olléh")]
    [InlineData("héllo 👋", true, "👋 OLLÉH")]
    [InlineData("", true, "")]
    public void ReversedWorksOnUnicodeScalarValues(string text, bool uppercase, string expected) =>
        Assert.Equal(expected, Expectations.Reversed(text, uppercase));

    [Fact]
    public void ReversedKeepsSurrogatePairsTogether()
    {
        var reversed = Expectations.Reversed("a😀b", uppercase: false);
        Assert.Equal("b😀a", reversed);
        Assert.Equal(3, reversed.EnumerateRunes().Count());
    }

    [Fact]
    public void ReversedSplitsCombiningMarksBecauseTheyAreSeparateScalars()
    {
        // "e" + U+0301 COMBINING ACUTE ACCENT is one grapheme but two scalar values.
        Assert.Equal("\u0301e", Expectations.Reversed("e\u0301", uppercase: false));
    }

    [Theory]
    [InlineData("", 0)]
    [InlineData("abc", 3)]
    [InlineData("héllo 👋", 7)]
    [InlineData("e\u0301", 2)]
    public void ScalarCountCountsRunesNotUtf16Units(string text, int expected) =>
        Assert.Equal(expected, Expectations.ScalarCount(text));

    [Theory]
    [InlineData("echo-alpha", "echo-alpha", true)]
    [InlineData("echo-beta", "echo-alpha", false)]
    [InlineData("Echo-Alpha", "echo-alpha", false)]
    [InlineData(null, "echo-alpha", false)]
    public void IsServedByIsAnExactMatch(string? servedBy, string api, bool expected) =>
        Assert.Equal(expected, Expectations.IsServedBy(servedBy, api));
}
