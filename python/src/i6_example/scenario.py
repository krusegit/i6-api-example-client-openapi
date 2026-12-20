"""The calls the example makes, using only the generated ``i6_api_client``.

Every request body, response type and HTTP path below comes from code that
``openapi-python-client`` generated from ``openapi/i6-api.openapi.json``.
"""

from __future__ import annotations

from http import HTTPStatus

from i6_api_client import Client
from i6_api_client.api.echo_alpha import echo_alpha_echo, echo_alpha_info
from i6_api_client.api.echo_beta import echo_beta_info, echo_beta_reverse
from i6_api_client.models import (
    ApiError,
    EchoAlphaEchoRequest,
    EchoAlphaInfoResponse,
    EchoBetaInfoResponse,
    EchoBetaReverseRequest,
)
from i6_api_client.types import Response

from i6_example.verify import ECHO_ALPHA, ECHO_BETA, check_echo, check_reverse, check_served_by

ECHO_MESSAGE = "héllo 👋"
ECHO_REPEAT = 3
REVERSE_TEXT = "héllo 👋"
REVERSE_TAGS = ("demo", "ünïcode")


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


def _ok_payload[T](response: Response[ApiError | T]) -> tuple[T | None, list[str]]:
    """Return the parsed body of a 200 response, or the problems found.

    ``parsed`` is a union of the success model and ``ApiError`` (plus ``None``
    from the generic ``Response`` type), so it is narrowed with ``isinstance``.
    """
    parsed = response.parsed
    status = int(response.status_code)
    if isinstance(parsed, ApiError):
        error = parsed.error
        return None, [f"HTTP {status}: error.code={error.code!r}, error.message={error.message!r}"]
    if status != HTTPStatus.OK or parsed is None:
        return None, [f"expected HTTP 200 with a parsed body, got HTTP {status}"]
    return parsed, []


def check_info[Info: (EchoAlphaInfoResponse, EchoBetaInfoResponse)](
    report: Report, api: str, response: Response[ApiError | Info]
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


def _check_api_error(
    step: str, request: str, status: int | None, parsed: object, expected_message: str
) -> tuple[str, list[str]]:
    """Verify that ``parsed`` is the generated ``ApiError`` (for HTTP 400 if known)."""
    problems = []
    if status is not None and status != HTTPStatus.BAD_REQUEST:
        problems.append(f"expected HTTP 400, got {status}")
    shown = "status not exposed by sync()" if status is None else f"HTTP {status}"
    if not isinstance(parsed, ApiError):
        return f"{request} -> {shown}", [*problems, f"expected ApiError, got {parsed!r}"]
    error = parsed.error
    if error.code != "bad_request":
        problems.append(f"error.code: expected 'bad_request', got {error.code!r}")
    if expected_message not in error.message:
        problems.append(f"error.message: expected to mention {expected_message!r}")
    detail = f"{request} -> {shown}, {step}, code={error.code!r}, message={error.message!r}"
    return detail, problems


def check_error_detailed(report: Report, client: Client) -> None:
    """Send ``repeat=0`` and read the 400 through ``sync_detailed``.

    Every operation declares a ``default`` response with the shared ``ApiError``
    schema, so ``Response.parsed`` is typed ``ApiError | EchoAlphaEchoResponse | None``.
    """
    body = EchoAlphaEchoRequest(message=ECHO_MESSAGE, repeat=0)
    response = echo_alpha_echo.sync_detailed(client=client, body=body)
    detail, problems = _check_api_error(
        "parsed=ApiError", "repeat=0", int(response.status_code), response.parsed, "at least 1"
    )
    report.record("error via sync_detailed", detail, problems)


def check_error_sync(report: Report, client: Client) -> None:
    """Send ``repeat=101`` through ``sync``, which returns the ``ApiError`` itself.

    ``sync`` drops the status code, so the error is told apart from the success
    model with ``isinstance`` only. No exception is raised for a declared error.
    """
    body = EchoAlphaEchoRequest(message=ECHO_MESSAGE, repeat=101)
    result = echo_alpha_echo.sync(client=client, body=body)
    detail, problems = _check_api_error(
        "returned ApiError", "repeat=101", None, result, "at most 100"
    )
    report.record("error via sync", detail, problems)


def run(report: Report, client: Client) -> None:
    """Run every check in order."""
    check_info(report, ECHO_ALPHA, echo_alpha_info.sync_detailed(client=client))
    check_echo_call(report, client)
    check_info(report, ECHO_BETA, echo_beta_info.sync_detailed(client=client))
    check_reverse_call(report, client)
    check_error_detailed(report, client)
    check_error_sync(report, client)
