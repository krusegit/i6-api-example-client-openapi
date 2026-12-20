from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.api_error import ApiError
from ...models.bad_gateway import BadGateway
from ...models.bad_request import BadRequest
from ...models.echo_request import EchoRequest
from ...models.echo_response import EchoResponse
from ...models.forbidden_word import ForbiddenWord
from ...models.gateway_timeout import GatewayTimeout
from ...models.internal_error import InternalError
from ...models.not_found import NotFound
from ...models.output_too_large import OutputTooLarge
from ...models.payload_too_large import PayloadTooLarge
from ...models.quota_exceeded import QuotaExceeded
from ...models.service_unavailable import ServiceUnavailable
from ...models.unsupported_media_type import UnsupportedMediaType
from ...models.validation_error import ValidationError
from ...types import Response


def _get_kwargs(
    *,
    body: EchoRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/echo",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | EchoResponse
    | ForbiddenWord
    | OutputTooLarge
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | QuotaExceeded
    | ServiceUnavailable
    | UnsupportedMediaType
    | None
):
    if response.status_code == 200:
        response_200 = EchoResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:

        def _parse_response_400(data: object) -> BadRequest | ValidationError:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_0 = BadRequest.from_dict(data)

                return response_400_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_400_type_1 = ValidationError.from_dict(data)

            return response_400_type_1

        response_400 = _parse_response_400(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 413:
        response_413 = PayloadTooLarge.from_dict(response.json())

        return response_413

    if response.status_code == 415:
        response_415 = UnsupportedMediaType.from_dict(response.json())

        return response_415

    if response.status_code == 422:

        def _parse_response_422(data: object) -> ForbiddenWord | OutputTooLarge:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_422_type_0 = ForbiddenWord.from_dict(data)

                return response_422_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_422_type_1 = OutputTooLarge.from_dict(data)

            return response_422_type_1

        response_422 = _parse_response_422(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = QuotaExceeded.from_dict(response.json())

        return response_429

    if response.status_code == 500:
        response_500 = InternalError.from_dict(response.json())

        return response_500

    if response.status_code == 502:
        response_502 = BadGateway.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = ServiceUnavailable.from_dict(response.json())

        return response_503

    if response.status_code == 504:
        response_504 = GatewayTimeout.from_dict(response.json())

        return response_504

    if 400 <= response.status_code <= 499:
        response_4xx = ApiError.from_dict(response.json())

        return response_4xx

    if 500 <= response.status_code <= 599:
        response_5xx = ApiError.from_dict(response.json())

        return response_5xx

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | EchoResponse
    | ForbiddenWord
    | OutputTooLarge
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | QuotaExceeded
    | ServiceUnavailable
    | UnsupportedMediaType
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EchoRequest,
) -> Response[
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | EchoResponse
    | ForbiddenWord
    | OutputTooLarge
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | QuotaExceeded
    | ServiceUnavailable
    | UnsupportedMediaType
]:
    """Echo a message

     Returns `message` transformed by `style` (`plain`: unchanged, `shout`: uppercase, `whisper`:
    lowercase) and then concatenated `repeat` times (no separator).

    Errors, checked in this order:
    - `QuotaExceeded` (429, retryable): `message` is exactly `trigger:quota`; `retry_after_ms` is 1000,
    also sent as the header `Retry-After: 1` (seconds).
    - `ForbiddenWord` (422): a word of `message` (split on non-alphanumeric characters, compared case-
    insensitively) is `forbidden`, `secret` or `classified`; `word` is that entry.
    - `OutputTooLarge` (422): the output would be longer than 100000 characters (`requested_chars` =
    characters of the styled message times `repeat`).

    Args:
        body (EchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | BadGateway | BadRequest | ValidationError | EchoResponse | ForbiddenWord | OutputTooLarge | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | QuotaExceeded | ServiceUnavailable | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EchoRequest,
) -> (
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | EchoResponse
    | ForbiddenWord
    | OutputTooLarge
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | QuotaExceeded
    | ServiceUnavailable
    | UnsupportedMediaType
    | None
):
    """Echo a message

     Returns `message` transformed by `style` (`plain`: unchanged, `shout`: uppercase, `whisper`:
    lowercase) and then concatenated `repeat` times (no separator).

    Errors, checked in this order:
    - `QuotaExceeded` (429, retryable): `message` is exactly `trigger:quota`; `retry_after_ms` is 1000,
    also sent as the header `Retry-After: 1` (seconds).
    - `ForbiddenWord` (422): a word of `message` (split on non-alphanumeric characters, compared case-
    insensitively) is `forbidden`, `secret` or `classified`; `word` is that entry.
    - `OutputTooLarge` (422): the output would be longer than 100000 characters (`requested_chars` =
    characters of the styled message times `repeat`).

    Args:
        body (EchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | BadGateway | BadRequest | ValidationError | EchoResponse | ForbiddenWord | OutputTooLarge | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | QuotaExceeded | ServiceUnavailable | UnsupportedMediaType
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EchoRequest,
) -> Response[
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | EchoResponse
    | ForbiddenWord
    | OutputTooLarge
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | QuotaExceeded
    | ServiceUnavailable
    | UnsupportedMediaType
]:
    """Echo a message

     Returns `message` transformed by `style` (`plain`: unchanged, `shout`: uppercase, `whisper`:
    lowercase) and then concatenated `repeat` times (no separator).

    Errors, checked in this order:
    - `QuotaExceeded` (429, retryable): `message` is exactly `trigger:quota`; `retry_after_ms` is 1000,
    also sent as the header `Retry-After: 1` (seconds).
    - `ForbiddenWord` (422): a word of `message` (split on non-alphanumeric characters, compared case-
    insensitively) is `forbidden`, `secret` or `classified`; `word` is that entry.
    - `OutputTooLarge` (422): the output would be longer than 100000 characters (`requested_chars` =
    characters of the styled message times `repeat`).

    Args:
        body (EchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | BadGateway | BadRequest | ValidationError | EchoResponse | ForbiddenWord | OutputTooLarge | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | QuotaExceeded | ServiceUnavailable | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EchoRequest,
) -> (
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | EchoResponse
    | ForbiddenWord
    | OutputTooLarge
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | QuotaExceeded
    | ServiceUnavailable
    | UnsupportedMediaType
    | None
):
    """Echo a message

     Returns `message` transformed by `style` (`plain`: unchanged, `shout`: uppercase, `whisper`:
    lowercase) and then concatenated `repeat` times (no separator).

    Errors, checked in this order:
    - `QuotaExceeded` (429, retryable): `message` is exactly `trigger:quota`; `retry_after_ms` is 1000,
    also sent as the header `Retry-After: 1` (seconds).
    - `ForbiddenWord` (422): a word of `message` (split on non-alphanumeric characters, compared case-
    insensitively) is `forbidden`, `secret` or `classified`; `word` is that entry.
    - `OutputTooLarge` (422): the output would be longer than 100000 characters (`requested_chars` =
    characters of the styled message times `repeat`).

    Args:
        body (EchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | BadGateway | BadRequest | ValidationError | EchoResponse | ForbiddenWord | OutputTooLarge | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | QuotaExceeded | ServiceUnavailable | UnsupportedMediaType
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
