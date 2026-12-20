"""The calls the example makes, using only the generated ``i6_api_client``.

Every request body, response type and HTTP path below comes from code that
``openapi-python-client`` generated from ``openapi/i6-api.openapi.json``.
"""

from __future__ import annotations

from http import HTTPStatus

from i6_api_client import Client, errors
from i6_api_client.api.echo_alpha import echo_alpha_echo, echo_alpha_info
from i6_api_client.api.echo_beta import echo_beta_info, echo_beta_reverse
from i6_api_client.models import (
    EchoAlphaEchoRequest,
    EchoAlphaInfoResponse,
    EchoBetaInfoResponse,
    EchoBetaReverseRequest,
)
from i6_api_client.types import Response

from i6_example.error_body import read_error_fields
from i6_example.verify import ECHO_ALPHA, ECHO_BETA, check_echo, check_reverse, check_served_by

ECHO_MESSAGE = "héllo 👋"
ECHO_REPEAT = 3
REVERSE_TEXT = "héllo 👋"
REVERSE_TAGS = ("demo", "ünïcode")
INVALID_REPEAT = 0  # the server accepts 1..100; the spec only says "minimum: 0"


class Report:
    """Collects one line per check and remembers whether any check failed."""

    def __init__(self) -> None:
        """Start with no checks run."""
        self.passed = 0
        self.failed = 0

    def record(self, step: str, detail: str, problems: list[str]) -> None:
        """Print the outcome of one check."""
        if problems:
            self.failed += 1
            print(f"[FAIL] {step}: {detail}")
            for problem in problems:
                print(f"         - {problem}")
        else:
            self.passed += 1
            print(f"[ok]   {step}: {detail}")


def _ok_payload[T](response: Response[T]) -> tuple[T | None, list[str]]:
    """Return the parsed body of a 200 response, or the problems found."""
    if response.status_code == HTTPStatus.OK and response.parsed is not None:
        return response.parsed, []
    status = int(response.status_code)
    return None, [f"expected HTTP 200 with a parsed body, got HTTP {status}: {response.content!r}"]


def check_info[Info: (EchoAlphaInfoResponse, EchoBetaInfoResponse)](
    report: Report, api: str, response: Response[Info]
) -> None:
    """Verify an ``<api>.info`` call.

    The two InfoResponse schemas are identical but namespaced per API, so the
    generator emits two unrelated classes; this helper is generic over both.
    """
    info, problems = _ok_payload(response)
    if info is None:
        report.record(f"{api} info", "no payload", problems)
        return
    detail = (
        f"name={info.name} version={info.version} instance={info.instance} "
        f"uptime_ms={info.uptime_ms}"
    )
    report.record(f"{api} info", detail, check_served_by(api, info.name))


def check_echo_call(report: Report, client: Client) -> None:
    """Call ``echo-alpha.echo`` with ``repeat=3`` and verify the result."""
    body = EchoAlphaEchoRequest(message=ECHO_MESSAGE, repeat=ECHO_REPEAT)
    echoed, problems = _ok_payload(echo_alpha_echo.sync_detailed(client=client, body=body))
    if echoed is None:
        report.record("echo-alpha echo", "no payload", problems)
        return
    detail = (
        f"{ECHO_MESSAGE!r} x{ECHO_REPEAT} -> {echoed.message!r} "
        f"(repeated={echoed.repeated}, served_by={echoed.served_by})"
    )
    problems = check_echo(
        message=ECHO_MESSAGE,
        repeat=ECHO_REPEAT,
        echoed_message=echoed.message,
        repeated=echoed.repeated,
        served_by=echoed.served_by,
    )
    report.record("echo-alpha echo", detail, problems)


def check_reverse_call(report: Report, client: Client) -> None:
    """Call ``echo-beta.reverse`` with tags and ``uppercase=True``; verify it."""
    body = EchoBetaReverseRequest(text=REVERSE_TEXT, tags=list(REVERSE_TAGS), uppercase=True)
    result, problems = _ok_payload(echo_beta_reverse.sync_detailed(client=client, body=body))
    if result is None:
        report.record("echo-beta reverse", "no payload", problems)
        return
    detail = (
        f"{REVERSE_TEXT!r} -> {result.reversed_!r} (char_count={result.char_count}, "
        f"tags={result.tags}, served_by={result.served_by})"
    )
    problems = check_reverse(
        text=REVERSE_TEXT,
        tags=REVERSE_TAGS,
        uppercase=True,
        reversed_text=result.reversed_,
        echoed_tags=result.tags,
        char_count=result.char_count,
        served_by=result.served_by,
    )
    report.record("echo-beta reverse", detail, problems)


def _error_detail(status: int, content: bytes) -> tuple[str, list[str]]:
    problems = [] if status == HTTPStatus.BAD_REQUEST else [f"expected HTTP 400, got {status}"]
    fields = read_error_fields(content)
    if fields is None:
        return f"HTTP {status}", [*problems, f"no error envelope in {content!r}"]
    code, message = fields
    return f"HTTP {status}, error.code={code!r}, error.message={message!r}", problems


def check_error_detailed(report: Report, client: Client) -> None:
    """Send ``repeat=0`` and read the 400 through ``sync_detailed``.

    The spec declares no error responses, so ``parsed`` is ``None`` and the
    error envelope is only available as ``Response.content`` bytes.
    """
    body = EchoAlphaEchoRequest(message=ECHO_MESSAGE, repeat=INVALID_REPEAT)
    response = echo_alpha_echo.sync_detailed(client=client, body=body)
    detail, problems = _error_detail(int(response.status_code), response.content)
    if response.parsed is not None:
        problems.append(f"expected parsed=None for an undeclared status, got {response.parsed!r}")
    report.record("error via sync_detailed", f"repeat=0 -> {detail}, parsed=None", problems)


def check_error_raised(report: Report, strict_client: Client) -> None:
    """Send ``repeat=0`` with ``raise_on_unexpected_status=True``.

    The 400 is "unexpected" (undeclared), so the generated code raises
    ``errors.UnexpectedStatus`` carrying the status code and raw bytes.
    """
    body = EchoAlphaEchoRequest(message=ECHO_MESSAGE, repeat=INVALID_REPEAT)
    step = "error via UnexpectedStatus"
    try:
        result = echo_alpha_echo.sync(client=strict_client, body=body)
    except errors.UnexpectedStatus as exc:
        detail, problems = _error_detail(exc.status_code, exc.content)
        report.record(step, f"repeat=0 -> raised, {detail}", problems)
        return
    report.record(step, "no exception", [f"expected UnexpectedStatus, got {result!r}"])


def run(report: Report, client: Client, strict_client: Client) -> None:
    """Run every check in order."""
    check_info(report, ECHO_ALPHA, echo_alpha_info.sync_detailed(client=client))
    check_echo_call(report, client)
    check_info(report, ECHO_BETA, echo_beta_info.sync_detailed(client=client))
    check_reverse_call(report, client)
    check_error_detailed(report, client)
    check_error_raised(report, strict_client)
