using System.Text;
using I6Example.Tools;

namespace I6Example.Tests;

public sealed class PrettyJsonTests
{
    private static string Format(string json) => Encoding.UTF8.GetString(PrettyJson.Format(Encoding.UTF8.GetBytes(json)));

    [Fact]
    public void MatchesPythonJsonDumpsIndent2()
    {
        const string compact = """{"b":1,"a":[true,null,{"x":"y"}],"e":[],"o":{},"n":-1.5}""";
        const string expected = "{\n  \"b\": 1,\n  \"a\": [\n    true,\n    null,\n    {\n      \"x\": \"y\"\n    }\n  ],\n"
            + "  \"e\": [],\n  \"o\": {},\n  \"n\": -1.5\n}\n";
        Assert.Equal(expected, Format(compact));
    }

    [Fact]
    public void LeavesNonAsciiUnescapedAndEscapesLikePython()
    {
        const string compact = "{\"t\":\"h\\u00e9llo \\ud83d\\udc4b <&> \\\" \\\\ \\n \\u0001 \\u007f\"}";
        Assert.Equal("{\n  \"t\": \"héllo 👋 <&> \\\" \\\\ \\n \\u0001 \u007f\"\n}\n", Format(compact));
    }

    [Fact]
    public void CommittedSnapshotIsInCanonicalForm()
    {
        var path = Path.Combine(FindRepoRoot(), "openapi", "i6-api.openapi.json");
        Assert.SkipUnless(File.Exists(path), "openapi/i6-api.openapi.json has not been fetched yet");
        var bytes = File.ReadAllBytes(path);
        Assert.Equal(bytes, PrettyJson.Format(bytes));
    }

    private static string FindRepoRoot()
    {
        for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, "I6Example.slnx")))
            {
                return dir.Parent!.FullName;
            }
        }

        throw new DirectoryNotFoundException("I6Example.slnx not found above the test output directory.");
    }
}
