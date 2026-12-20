using System.Diagnostics;
using I6Example.Tools;

// generate: regenerate one C# client per API from the committed OpenAPI snapshots
// (openapi/<name>.openapi.json) with the Kiota version pinned in tools/dotnet/.config/dotnet-tools.json.
// echo-alpha becomes EchoAlphaClient in namespace I6Example.Client.EchoAlpha, written to
// dotnet/client/Generated/EchoAlpha. The Generated folder is deleted first, so running this
// twice gives byte-identical files. Never edit the generated files by hand.
// Usage (from tools/dotnet): dotnet run --project Generate
// Kiota runs in tools/dotnet (where its tool manifest is) with forward-slash relative paths, so
// the paths it records in kiota-lock.json are the same on every OS.
var toolsDir = RepoLayout.ToolsDirectory();
var generatedDir = Path.Combine(RepoLayout.RootDirectory(), "dotnet", "client", "Generated");
string Relative(string path) => Path.GetRelativePath(toolsDir, path).Replace('\\', '/');

List<string[]> steps = [["tool", "restore"]];
foreach (var api in RepoLayout.ApiNames)
{
    var spec = Relative(RepoLayout.SpecSnapshotPath(api));
    if (!File.Exists(RepoLayout.SpecSnapshotPath(api)))
    {
        await Console.Error.WriteLineAsync($"generate: {spec} not found; run fetch-spec first.");
        return 1;
    }

    var name = string.Concat(api.Split('-').Select(part => char.ToUpperInvariant(part[0]) + part[1..]));
    steps.Add(
    [
        "tool", "run", "kiota", "generate",
        "--language", "CSharp",
        "--openapi", spec,
        "--output", Relative(Path.Combine(generatedDir, name)),
        "--class-name", $"{name}Client",
        "--namespace-name", $"I6Example.Client.{name}",
        "--exclude-backward-compatible",
        "--clean-output",
        "--log-level", "Warning",
    ]);
}

if (Directory.Exists(generatedDir))
{
    Directory.Delete(generatedDir, recursive: true);
}

foreach (var step in steps)
{
    var start = new ProcessStartInfo("dotnet") { WorkingDirectory = toolsDir };
    foreach (var arg in step)
    {
        start.ArgumentList.Add(arg);
    }

    // Keep Kiota quiet and local: no update check, no tutorial hints, no usage telemetry.
    start.Environment["KIOTA_OFFLINE_ENABLED"] = "true";
    start.Environment["KIOTA_UPDATE__DISABLED"] = "true";
    start.Environment["KIOTA_TUTORIAL_ENABLED"] = "false";
    start.Environment["KIOTA_CLI_TELEMETRY_OPTOUT"] = "true";
    Console.WriteLine($"> dotnet {string.Join(' ', step)}");
    using var process = Process.Start(start) ?? throw new InvalidOperationException("could not start dotnet");
    await process.WaitForExitAsync();
    if (process.ExitCode != 0)
    {
        await Console.Error.WriteLineAsync($"generate: 'dotnet {step[0]} {step[1]}' failed with exit code {process.ExitCode}");
        return process.ExitCode;
    }
}

Console.WriteLine($"generate: wrote {Relative(generatedDir)}");
return 0;
