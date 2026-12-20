using I6Example.Tools;

// fetch-spec: for each API, GET <proxy>/<name>/openapi.json and store it as the
// repository's snapshot openapi/<name>.openapi.json, pretty-printed in the canonical layout shared
// by all languages.
// Usage (from tools/dotnet): dotnet run --project FetchSpec -- [--proxy URL]
// A private CA is trusted the standard way (Linux/macOS: SSL_CERT_FILE=/path/ca.pem).
var proxy = Environment.GetEnvironmentVariable("I6_BASE_URL") is { Length: > 0 } env ? env : "https://localhost:8443";
for (var i = 0; i < args.Length; i++)
{
    if (args[i] == "--proxy" && i + 1 < args.Length)
    {
        proxy = args[++i];
    }
    else if (args[i].StartsWith("--proxy=", StringComparison.Ordinal))
    {
        proxy = args[i]["--proxy=".Length..];
    }
    else
    {
        await Console.Error.WriteLineAsync("usage: fetch-spec [--proxy URL]   (default: $I6_BASE_URL, else https://localhost:8443)");
        return 2;
    }
}

using var http = new HttpClient();

foreach (var api in RepoLayout.ApiNames)
{
    var url = new Uri(new Uri(proxy.TrimEnd('/') + "/"), $"{api}/openapi.json");
    byte[] body;
    try
    {
        using var response = await http.GetAsync(url);
        if (!response.IsSuccessStatusCode)
        {
            await Console.Error.WriteLineAsync($"fetch-spec: GET {url} returned {(int)response.StatusCode} {response.ReasonPhrase}");
            return 1;
        }

        body = await response.Content.ReadAsByteArrayAsync();
    }
    catch (HttpRequestException e)
    {
        var cause = e.InnerException is { } inner && inner.Message != e.Message ? $": {inner.Message}" : "";
        await Console.Error.WriteLineAsync($"fetch-spec: cannot reach {url}: {e.Message}{cause}");
        return 1;
    }

    var target = RepoLayout.SpecSnapshotPath(api);
    _ = Directory.CreateDirectory(Path.GetDirectoryName(target)!);
    await File.WriteAllBytesAsync(target, PrettyJson.Format(body));
    Console.WriteLine($"fetch-spec: wrote {target} ({body.Length} bytes received from {url})");
}

return 0;
