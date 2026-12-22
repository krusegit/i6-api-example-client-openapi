//! Calls the echo-alpha and echo-beta APIs of the i6 platform.

use echo_alpha::Error;
use echo_alpha::types::{EchoError, EchoRequest, EchoStyle};
use echo_beta::types::{Case, CaseStyle, Replace, Reverse, Transform, TransformRequest, Truncate};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let base = std::env::var("I6_BASE_URL").unwrap_or_else(|_| "https://localhost:8443".into());
    let alpha = echo_alpha::Client::new(&format!("{base}/echo-alpha"))?;
    let beta = echo_beta::Client::new(&format!("{base}/echo-beta"))?;

    // Repeat a message three times.
    let request = EchoRequest::builder().message("hello ").repeat(3);
    let reply = alpha.echo().body(request).send().await?;
    println!("{}", reply.message);

    // Shout it.
    let request = EchoRequest::builder()
        .message("hello i6")
        .style(EchoStyle::Shout);
    let reply = alpha.echo().body(request).send().await?;
    println!("{}", reply.message);

    // Run a text through a list of steps, applied in order.
    let request = TransformRequest::builder().text("hello platform").steps([
        Transform::Replace(Replace {
            from: "platform".parse()?,
            to: "i6 world".parse()?,
        }),
        Transform::Case(Case {
            style: CaseStyle::Upper,
        }),
        Transform::Reverse(Reverse {}),
        Transform::Truncate(Truncate { max_chars: 5 }),
    ]);
    let reply = beta.transform().body(request).send().await?;
    println!("{}", reply.result);

    // Every operation has its own typed errors.
    let request = EchoRequest::builder().message("top secret plans");
    match alpha.echo().body(request).send().await {
        Ok(reply) => println!("{}", reply.message),
        Err(Error::ErrorResponse(response)) => match response.into_inner() {
            EchoError::ForbiddenWord(e) => println!("{:?} is not allowed", e.word),
            EchoError::ValidationError(e) => println!("{}: {}", e.field, e.reason),
            other => return Err(format!("{other:?}").into()),
        },
        Err(other) => return Err(other.into()),
    }

    Ok(())
}
