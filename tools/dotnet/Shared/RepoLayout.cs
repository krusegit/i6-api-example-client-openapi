namespace I6Example.Tools;

/// <summary>Locates the repository folders so the tools work from any current directory.</summary>
internal static class RepoLayout
{
    /// <summary>The APIs behind the proxy; each publishes its own document at <c>&lt;proxy&gt;/&lt;name&gt;/openapi.json</c>.</summary>
    public static readonly IReadOnlyList<string> ApiNames = ["echo-alpha", "echo-beta"];

    /// <summary>This tooling folder, <c>tools/dotnet/</c> (it holds the Kiota tool manifest).</summary>
    /// <returns>Absolute path.</returns>
    /// <exception cref="DirectoryNotFoundException">Not run from inside the repository.</exception>
    public static string ToolsDirectory()
    {
        foreach (var start in new[] { Environment.CurrentDirectory, AppContext.BaseDirectory })
        {
            for (var dir = new DirectoryInfo(start); dir is not null; dir = dir.Parent)
            {
                var tools = Path.Combine(dir.FullName, "tools", "dotnet");
                if (File.Exists(Path.Combine(tools, "Tools.slnx")))
                {
                    return tools;
                }
            }
        }

        throw new DirectoryNotFoundException("Run this tool from inside the repository (tools/dotnet/Tools.slnx not found).");
    }

    /// <summary>The repository root (the folder holding <c>openapi/</c>, <c>dotnet/</c> and <c>tools/</c>).</summary>
    /// <returns>Absolute path.</returns>
    public static string RootDirectory() => Path.GetFullPath(Path.Combine(ToolsDirectory(), "..", ".."));

    /// <summary>The committed snapshot of one API's document, <c>openapi/&lt;name&gt;.openapi.json</c>.</summary>
    /// <param name="apiName">API name, e.g. <c>echo-alpha</c>.</param>
    /// <returns>Absolute path.</returns>
    public static string SpecSnapshotPath(string apiName) =>
        Path.Combine(RootDirectory(), "openapi", $"{apiName}.openapi.json");
}
