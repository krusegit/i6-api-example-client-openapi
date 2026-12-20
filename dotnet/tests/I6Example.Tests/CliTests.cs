using System.Text;
using I6Example.Cli;

namespace I6Example.Tests;

public sealed class CliTests
{
    [Fact]
    public void DefaultsToLocalProxy() =>
        Assert.Equal(new Uri("http://127.0.0.1:8080"), CliOptions.Parse([], null).ProxyUrl);

    [Fact]
    public void EnvironmentOverridesDefault() =>
        Assert.Equal(new Uri("http://10.0.0.1:9000"), CliOptions.Parse([], "http://10.0.0.1:9000").ProxyUrl);

    [Theory]
    [InlineData("--proxy", "http://127.0.0.1:28080")]
    [InlineData("--proxy=http://127.0.0.1:28080", null)]
    public void FlagOverridesEnvironment(string first, string? second)
    {
        string[] args = second is null ? [first] : [first, second];
        Assert.Equal(new Uri("http://127.0.0.1:28080"), CliOptions.Parse(args, "http://10.0.0.1:9000").ProxyUrl);
    }

    [Theory]
    [InlineData("--proxy")]
    [InlineData("--nope")]
    [InlineData("--proxy=https://example.com")]
    [InlineData("--proxy=not a url")]
    public void RejectsBadArguments(string arg) =>
        Assert.Throws<ArgumentException>(() => CliOptions.Parse([arg], null));

    [Fact]
    public void HelpFlagIsRecognised() => Assert.True(CliOptions.Parse(["-h"], null).ShowHelp);

    [Fact]
    public void ErrorBodyReadsTheEnvelope()
    {
        var body = """{"error":{"code":"bad_request","message":"repeat must be between 1 and 100, got 0"}}"""u8.ToArray();
        Assert.True(ErrorBody.TryParse(body, out var code, out var message));
        Assert.Equal("bad_request", code);
        Assert.Equal("repeat must be between 1 and 100, got 0", message);
    }

    [Theory]
    [InlineData("")]
    [InlineData("not json")]
    [InlineData("[]")]
    [InlineData("""{"error":"x"}""")]
    [InlineData("""{"error":{"code":1,"message":"m"}}""")]
    [InlineData("""{"message":"m"}""")]
    public void ErrorBodyRejectsOtherShapes(string body) =>
        Assert.False(ErrorBody.TryParse(Encoding.UTF8.GetBytes(body), out _, out _));

    [Fact]
    public void CheckLogCountsFailures()
    {
        using var output = new StringWriter();
        var log = new CheckLog(output);
        Assert.True(log.Equal("same", 3, 3));
        Assert.False(log.Equal("different", "a", "b"));
        Assert.Equal(1, log.Failures);
        Assert.Contains("[FAIL] different: expected \"a\", got \"b\"", output.ToString(), StringComparison.Ordinal);
    }
}
