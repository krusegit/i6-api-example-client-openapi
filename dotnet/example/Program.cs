// Calls the echo-alpha and echo-beta APIs of the i6 platform.
using I6Example.Client.EchoAlpha;
using I6Example.Client.EchoAlpha.Models;
using I6Example.Client.EchoBeta;
using I6Example.Client.EchoBeta.Models;
using Microsoft.Kiota.Abstractions.Authentication;
using Microsoft.Kiota.Bundle;
using ValidationError = I6Example.Client.EchoAlpha.Models.ValidationError;

var baseUrl = Environment.GetEnvironmentVariable("I6_BASE_URL") ?? "https://localhost:8443";
var anonymous = new AnonymousAuthenticationProvider();
var alpha = new EchoAlphaClient(new DefaultRequestAdapter(anonymous) { BaseUrl = $"{baseUrl}/echo-alpha" });
var beta = new EchoBetaClient(new DefaultRequestAdapter(anonymous) { BaseUrl = $"{baseUrl}/echo-beta" });

// Repeat a message three times.
var repeated = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello ", Repeat = 3 });
Console.WriteLine(repeated?.Message);

// Shout it.
var shouted = await alpha.Echo.PostAsync(new EchoRequest { Message = "hello i6", Style = EchoStyle.Shout });
Console.WriteLine(shouted?.Message);

// Run a text through a list of steps, applied in order.
var transformed = await beta.Transform.PostAsync(new TransformRequest
{
    Text = "hello platform",
    Steps =
    [
        new() { TransformMember3 = new() { Replace = new() { From = "platform", To = "i6 world" } } },
        new() { TransformMember2 = new() { Case = new() { Style = CaseStyle.Upper } } },
        new() { TransformMember1 = new() { Reverse = new() } },
        new() { TransformMember4 = new() { Truncate = new() { MaxChars = 5 } } },
    ],
});
Console.WriteLine(transformed?.Result);

// Every operation has its own typed errors.
try
{
    var reply = await alpha.Echo.PostAsync(new EchoRequest { Message = "top secret plans" });
    Console.WriteLine(reply?.Message);
}
catch (ForbiddenWord e)
{
    Console.WriteLine($"\"{e.Word}\" is not allowed");
}
catch (ValidationError e)
{
    Console.WriteLine($"{e.Field}: {e.Reason}");
}
