using System.Net;
using System.Text;
using I6Example.Client;
using I6Example.Client.Generated;
using I6Example.Client.Generated.Models;

namespace I6Example.Tests;

/// <summary>
/// Checks, against a canned HTTP response, that the generated client turns any non-2xx i6 error
/// envelope into the generated <see cref="ApiError"/> type.
/// </summary>
public sealed class ErrorMappingTests
{
    [Theory]
    [InlineData(HttpStatusCode.BadRequest, "bad_request")]
    [InlineData(HttpStatusCode.NotFound, "not_found")]
    [InlineData(HttpStatusCode.BadGateway, "upstream_unavailable")]
    public async Task ErrorEnvelopeBecomesTypedApiError(HttpStatusCode status, string code)
    {
        var body = $$$"""{"error":{"code":"{{{code}}}","message":"something went wrong"}}""";
        using var handler = new CannedResponseHandler(status, body);
        using var http = H2cRequestAdapterFactory.CreateHttpClient(handler);
        var client = new I6ApiClient(H2cRequestAdapterFactory.CreateRequestAdapter(new Uri("http://i6.test"), http));

        var error = await Assert.ThrowsAsync<ApiError>(() =>
            client.EchoAlpha.Echo.PostAsync(new EchoAlphaEchoRequest { Message = "x" }, cancellationToken: TestContext.Current.CancellationToken));

        Assert.Equal((int)status, error.ResponseStatusCode);
        Assert.Equal(code, error.Error?.Code);
        Assert.Equal("something went wrong", error.Error?.Message);
    }

    private sealed class CannedResponseHandler(HttpStatusCode status, string json) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken) =>
            Task.FromResult(new HttpResponseMessage(status)
            {
                Content = new StringContent(json, Encoding.UTF8, "application/json"),
                RequestMessage = request,
                Version = HttpVersion.Version20,
            });
    }
}
