// Calls the echo-alpha and echo-beta APIs of the i6 platform.

import { echo, EchoStyle } from "./generated/echo-alpha.ts";
import { CaseStyle, transform } from "./generated/echo-beta.ts";

// Repeat a message three times.
const repeated = await echo({ message: "hello ", repeat: 3 });
if (repeated.status !== 200) throw new Error(repeated.data.message);
console.log(repeated.data.message);

// Shout it.
const shouted = await echo({ message: "hello i6", style: EchoStyle.shout });
if (shouted.status !== 200) throw new Error(shouted.data.message);
console.log(shouted.data.message);

// Run a text through a list of steps, applied in order.
const transformed = await transform({
  text: "hello platform",
  steps: [
    { replace: { from: "platform", to: "i6 world" } },
    { case: { style: CaseStyle.upper } },
    { reverse: {} },
    { truncate: { max_chars: 5 } },
  ],
});
if (transformed.status !== 200) throw new Error(transformed.data.message);
console.log(transformed.data.result);

// Every operation has its own typed errors, one per status.
const reply = await echo({ message: "top secret plans" });
switch (reply.status) {
  case 200:
    console.log(reply.data.message);
    break;
  case 422:
    console.log(`"${reply.data.word}" is not allowed`);
    break;
  case 400:
    console.log(`${reply.data.field}: ${reply.data.reason}`);
    break;
  default:
    throw new Error(reply.data.message);
}
