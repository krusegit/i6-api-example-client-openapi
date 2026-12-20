using System.Net;
using System.Net.Sockets;
using System.Text;
using I6Example.Client;
using Microsoft.Kiota.Abstractions;

namespace I6Example.Tests;

/// <summary>
/// Proves, without the real platform, that requests sent through the Kiota adapter open with the
/// HTTP/2 connection preface (h2c prior knowledge) instead of an HTTP/1.1 request line.
/// </summary>
public sealed class H2cTransportTests
{
    private static readonly byte[] Http2Preface = Encoding.ASCII.GetBytes("PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n");

    [Fact]
    public async Task KiotaAdapterSpeaksHttp2PriorKnowledge()
    {
        var ct = TestContext.Current.CancellationToken;
        using var http = H2cRequestAdapterFactory.CreateHttpClient();

        var received = await CaptureFirstBytesAsync(Http2Preface.Length, baseUrl =>
        {
            var adapter = H2cRequestAdapterFactory.CreateRequestAdapter(baseUrl, http);
            var request = new RequestInformation(Method.GET, "{+baseurl}/probe", new Dictionary<string, object>());
            return adapter.SendNoContentAsync(request, cancellationToken: ct);
        }, ct);

        Assert.Equal(Encoding.ASCII.GetString(Http2Preface), Encoding.ASCII.GetString(received));
    }

    /// <summary>Listens on a free loopback port, runs <paramref name="send"/> against it and returns the first bytes received.</summary>
    private static async Task<byte[]> CaptureFirstBytesAsync(int count, Func<Uri, Task> send, CancellationToken ct)
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        var port = ((IPEndPoint)listener.LocalEndpoint).Port;
        var sending = send(new Uri($"http://127.0.0.1:{port}"));

        var buffer = new byte[count];
        var read = 0;
        using (var socket = await listener.AcceptSocketAsync(ct))
        {
            while (read < count)
            {
                var n = await socket.ReceiveAsync(buffer.AsMemory(read), SocketFlags.None, ct);
                if (n == 0)
                {
                    break;
                }

                read += n;
            }
        }

        // The fake server hangs up without answering, so the request itself must fail.
        _ = await Assert.ThrowsAnyAsync<Exception>(() => sending);
        return buffer[..read];
    }
}
