using System.Diagnostics.CodeAnalysis;
using System.Net;
using Microsoft.Kiota.Abstractions;
using Microsoft.Kiota.Abstractions.Authentication;
using Microsoft.Kiota.Bundle;
using Microsoft.Kiota.Http.HttpClientLibrary;

namespace I6Example.Client;

/// <summary>
/// Builds the HTTP plumbing for the Kiota-generated client.
/// </summary>
/// <remarks>
/// The i6 proxy speaks HTTP/2 over cleartext with prior knowledge only (h2c, no TLS, no
/// HTTP/1.1 Upgrade). An HTTP/1.1 request is answered with 505. <see cref="HttpClient"/> sends
/// HTTP/1.1 unless told otherwise, so the client is configured to request exactly HTTP/2.
/// </remarks>
public static class H2cRequestAdapterFactory
{
    /// <summary>Creates an <see cref="HttpClient"/> that only ever speaks HTTP/2 (h2c prior knowledge for http:// URLs).</summary>
    /// <param name="finalHandler">Optional transport handler (tests); defaults to a <see cref="SocketsHttpHandler"/>.</param>
    /// <returns>An HttpClient with Kiota's default middleware chain.</returns>
    [SuppressMessage("Reliability", "CA2000:Dispose objects before losing scope", Justification = "The returned HttpClient owns and disposes the handler.")]
    public static HttpClient CreateHttpClient(HttpMessageHandler? finalHandler = null)
    {
        finalHandler ??= new SocketsHttpHandler { ConnectTimeout = TimeSpan.FromSeconds(5) };
        // KiotaClientFactory adds Kiota's standard middleware (retry, redirect, user agent, ...).
        var http = KiotaClientFactory.Create(finalHandler);
        http.DefaultRequestVersion = HttpVersion.Version20;
        http.DefaultVersionPolicy = HttpVersionPolicy.RequestVersionExact;
        http.Timeout = TimeSpan.FromSeconds(30);
        return http;
    }

    /// <summary>Creates a Kiota request adapter that sends every request to <paramref name="proxyBaseUrl"/> over HTTP/2.</summary>
    /// <param name="proxyBaseUrl">Proxy root, e.g. <c>http://127.0.0.1:8080</c>.</param>
    /// <param name="httpClient">The HttpClient to use (see <see cref="CreateHttpClient"/>). The caller owns it.</param>
    /// <returns>The adapter to pass to the generated client's constructor.</returns>
    public static IRequestAdapter CreateRequestAdapter(Uri proxyBaseUrl, HttpClient httpClient)
    {
        ArgumentNullException.ThrowIfNull(proxyBaseUrl);
        return new DefaultRequestAdapter(new AnonymousAuthenticationProvider(), httpClient: httpClient)
        {
            BaseUrl = proxyBaseUrl.GetLeftPart(UriPartial.Path).TrimEnd('/'),
        };
    }
}
