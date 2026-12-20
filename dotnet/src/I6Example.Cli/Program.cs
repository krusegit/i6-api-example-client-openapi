using I6Example.Cli;
using I6Example.Client.Generated.Models;
using Microsoft.Kiota.Abstractions;

// Exit codes: 0 = all checks passed, 1 = a check failed or the platform answered unexpectedly,
// 2 = bad command line, 3 = the proxy could not be reached.
CliOptions options;
try
{
    options = CliOptions.Parse(args, Environment.GetEnvironmentVariable(CliOptions.ProxyEnvironmentVariable));
}
catch (ArgumentException e)
{
    await Console.Error.WriteLineAsync($"i6-example: {e.Message}\n\n{CliOptions.Usage}");
    return 2;
}

if (options.ShowHelp)
{
    Console.WriteLine(CliOptions.Usage);
    return 0;
}

try
{
    return await Demo.RunAsync(options.ProxyUrl, Console.Out);
}
catch (HttpRequestException e)
{
    await Console.Error.WriteLineAsync(
        $"i6-example: cannot reach the i6 proxy at {options.ProxyUrl} ({e.Message}). "
        + $"Is the platform running? Set --proxy or {CliOptions.ProxyEnvironmentVariable}.");
    return 3;
}
catch (ApiError e)
{
    await Console.Error.WriteLineAsync(
        $"i6-example: HTTP {e.ResponseStatusCode} from {options.ProxyUrl}: {e.Error?.Code}: {e.Error?.Message}");
    return 1;
}
catch (ApiException e)
{
    await Console.Error.WriteLineAsync($"i6-example: unexpected HTTP {e.ResponseStatusCode} from {options.ProxyUrl}: {e.Message}");
    return 1;
}
catch (TaskCanceledException)
{
    await Console.Error.WriteLineAsync($"i6-example: the i6 proxy at {options.ProxyUrl} did not answer in time.");
    return 3;
}
