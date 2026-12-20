using System.Diagnostics;
using I6Example.Tools;

// generate: regenerate the C# client from the committed OpenAPI snapshot with the Kiota version
// pinned in .config/dotnet-tools.json. The output folder is deleted first, so running this twice
// gives byte-identical files. Never edit the generated files by hand.
// Usage: dotnet run --project tools/Generate
var dotnetDir = RepoLayout.DotnetDirectory();
var spec = Path.GetRelativePath(dotnetDir, RepoLayout.SpecSnapshotPath()).Replace('\\', '/');
const string Output = "src/I6Example.Client/Generated";

if (!File.Exists(Path.Combine(dotnetDir, spec)))
{
    await Console.Error.WriteLineAsync($"generate: {spec} not found; run fetch-spec first.");
    return 1;
}

var outputPath = Path.Combine(dotnetDir, Output);
if (Directory.Exists(outputPath))
{
    Directory.Delete(outputPath, recursive: true);
}

string[][] steps =
[
    ["tool", "restore"],
    [
        "tool", "run", "kiota", "generate",
        "--language", "CSharp",
        "--openapi", spec,
        "--output", Output,
        "--class-name", "I6ApiClient",
        "--namespace-name", "I6Example.Client.Generated",
        "--exclude-backward-compatible",
        "--clean-output",
        "--log-level", "Warning",
    ],
];

foreach (var step in steps)
{
    var start = new ProcessStartInfo("dotnet") { WorkingDirectory = dotnetDir };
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

Console.WriteLine($"generate: wrote {Output}");
return 0;
