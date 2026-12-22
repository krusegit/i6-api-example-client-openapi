"""Calls the echo-alpha and echo-beta APIs of the i6 platform."""

import os
import sys

from echo_alpha import Client as EchoAlphaClient
from echo_alpha.api.default import echo
from echo_alpha.models import (
    EchoRequest,
    EchoResponse,
    EchoStyle,
    ForbiddenWord,
    ValidationError,
)
from echo_beta import Client as EchoBetaClient
from echo_beta.api.default import transform
from echo_beta.models import (
    Case,
    CaseStep,
    CaseStyle,
    Replace,
    ReplaceStep,
    Reverse,
    ReverseStep,
    TransformRequest,
    TransformResponse,
    Truncate,
    TruncateStep,
)

base_url = os.environ.get("I6_BASE_URL", "https://localhost:8443")
alpha = EchoAlphaClient(base_url=f"{base_url}/echo-alpha")
beta = EchoBetaClient(base_url=f"{base_url}/echo-beta")

# Repeat a message three times.
reply = echo.sync(client=alpha, body=EchoRequest(message="hello ", repeat=3))
if not isinstance(reply, EchoResponse):
    sys.exit(f"Unexpected reply: {reply}")
print(reply.message)

# Shout it.
request = EchoRequest(message="hello i6", style=EchoStyle.SHOUT)
reply = echo.sync(client=alpha, body=request)
if not isinstance(reply, EchoResponse):
    sys.exit(f"Unexpected reply: {reply}")
print(reply.message)

# Run a text through a list of steps, applied in order.
pipeline = TransformRequest(
    text="hello platform",
    steps=[
        ReplaceStep(replace=Replace(from_="platform", to="i6 world")),
        CaseStep(case=Case(style=CaseStyle.UPPER)),
        ReverseStep(reverse=Reverse()),
        TruncateStep(truncate=Truncate(max_chars=5)),
    ],
)
transformed = transform.sync(client=beta, body=pipeline)
if not isinstance(transformed, TransformResponse):
    sys.exit(f"Unexpected reply: {transformed}")
print(transformed.result)

# Every operation has its own typed errors.
match echo.sync(client=alpha, body=EchoRequest(message="top secret plans")):
    case EchoResponse(message=message):
        print(message)
    case ForbiddenWord(word=word):
        print(f'"{word}" is not allowed')
    case ValidationError(field=field, reason=reason):
        print(f"{field}: {reason}")
    case other:
        sys.exit(f"Unexpected reply: {other}")
