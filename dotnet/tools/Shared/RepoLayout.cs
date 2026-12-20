namespace I6Example.Tools;

/// <summary>Locates the repository folders so the tools work from any current directory.</summary>
internal static class RepoLayout
{
    /// <summary>The <c>dotnet/</c> folder (the one containing <c>I6Example.slnx</c>).</summary>
    /// <returns>Absolute path.</returns>
    /// <exception cref="DirectoryNotFoundException">Not run from inside the repository.</exception>
    public static string DotnetDirectory()
    {
        foreach (var start in new[] { Environment.CurrentDirectory, AppContext.BaseDirectory })
        {
            for (var dir = new DirectoryInfo(start); dir is not null; dir = dir.Parent)
            {
                if (File.Exists(Path.Combine(dir.FullName, "I6Example.slnx")))
                {
                    return dir.FullName;
                }
            }
        }

        throw new DirectoryNotFoundException("Run this tool from inside the repository (I6Example.slnx not found).");
    }

    /// <summary>The committed OpenAPI snapshot, <c>openapi/i6-api.openapi.json</c> at the repository root.</summary>
    /// <returns>Absolute path.</returns>
    public static string SpecSnapshotPath() =>
        Path.GetFullPath(Path.Combine(DotnetDirectory(), "..", "openapi", "i6-api.openapi.json"));
}
