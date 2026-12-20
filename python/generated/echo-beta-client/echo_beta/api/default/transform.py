from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bad_gateway import BadGateway
from ...models.gateway_timeout import GatewayTimeout
from ...models.internal_error import InternalError
from ...models.not_found import NotFound
from ...models.payload_too_large import PayloadTooLarge
from ...models.result_too_large import ResultTooLarge
from ...models.service_unavailable import ServiceUnavailable
from ...models.transform_request import TransformRequest
from ...models.transform_response import TransformResponse
from ...models.unknown_error import UnknownError
from ...models.unsupported_media_type import UnsupportedMediaType
from ...models.validation_error import ValidationError
from ...types import Response


def _get_kwargs(
    *,
    body: TransformRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/transform",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    BadGateway
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ResultTooLarge
    | ServiceUnavailable
    | TransformResponse
    | UnknownError
    | UnsupportedMediaType
    | ValidationError
    | None
):
    if response.status_code == 200:
        response_200 = TransformResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ValidationError.from_dict(response.json())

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
        response_422 = ResultTooLarge.from_dict(response.json())

        return response_422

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
        response_4xx = UnknownError.from_dict(response.json())

        return response_4xx

    if 500 <= response.status_code <= 599:
        response_5xx = UnknownError.from_dict(response.json())

        return response_5xx

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    BadGateway
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ResultTooLarge
    | ServiceUnavailable
    | TransformResponse
    | UnknownError
    | UnsupportedMediaType
    | ValidationError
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
    body: TransformRequest,
) -> Response[
    BadGateway
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ResultTooLarge
    | ServiceUnavailable
    | TransformResponse
    | UnknownError
    | UnsupportedMediaType
    | ValidationError
]:
    """Apply a pipeline of text transformations

     Applies `steps` to `text` in order and returns the result, every step's output and statistics
    (`chars_in`, `chars_out`, `steps`). A step is an object with exactly one key: `reverse` (by Unicode
    scalar value), `case` (`upper`, `lower`, or `title`: first character of each whitespace-separated
    word uppercased, the rest lowercased), `replace` (every occurrence of `from` by `to`) or `truncate`
    (keep the first `max_chars` characters). At most 16 steps; a `replace.from` has 1 to 64 characters.

    Errors:
    - `ValidationError` (400): the request breaks a field rule, e.g. more than 16 steps (`field`
    `steps`) or an empty `replace.from` (`field` `steps[<i>].replace.from`).
    - `ResultTooLarge` (422): a step's result is longer than 10000 characters; `step_index` names it.
    Steps run in order, so the first such step decides.

    Args:
        body (TransformRequest): A text and the pipeline of steps to apply to it, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BadGateway | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ResultTooLarge | ServiceUnavailable | TransformResponse | UnknownError | UnsupportedMediaType | ValidationError]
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
    body: TransformRequest,
) -> (
    BadGateway
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ResultTooLarge
    | ServiceUnavailable
    | TransformResponse
    | UnknownError
    | UnsupportedMediaType
    | ValidationError
    | None
):
    """Apply a pipeline of text transformations

     Applies `steps` to `text` in order and returns the result, every step's output and statistics
    (`chars_in`, `chars_out`, `steps`). A step is an object with exactly one key: `reverse` (by Unicode
    scalar value), `case` (`upper`, `lower`, or `title`: first character of each whitespace-separated
    word uppercased, the rest lowercased), `replace` (every occurrence of `from` by `to`) or `truncate`
    (keep the first `max_chars` characters). At most 16 steps; a `replace.from` has 1 to 64 characters.

    Errors:
    - `ValidationError` (400): the request breaks a field rule, e.g. more than 16 steps (`field`
    `steps`) or an empty `replace.from` (`field` `steps[<i>].replace.from`).
    - `ResultTooLarge` (422): a step's result is longer than 10000 characters; `step_index` names it.
    Steps run in order, so the first such step decides.

    Args:
        body (TransformRequest): A text and the pipeline of steps to apply to it, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BadGateway | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ResultTooLarge | ServiceUnavailable | TransformResponse | UnknownError | UnsupportedMediaType | ValidationError
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TransformRequest,
) -> Response[
    BadGateway
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ResultTooLarge
    | ServiceUnavailable
    | TransformResponse
    | UnknownError
    | UnsupportedMediaType
    | ValidationError
]:
    """Apply a pipeline of text transformations

     Applies `steps` to `text` in order and returns the result, every step's output and statistics
    (`chars_in`, `chars_out`, `steps`). A step is an object with exactly one key: `reverse` (by Unicode
    scalar value), `case` (`upper`, `lower`, or `title`: first character of each whitespace-separated
    word uppercased, the rest lowercased), `replace` (every occurrence of `from` by `to`) or `truncate`
    (keep the first `max_chars` characters). At most 16 steps; a `replace.from` has 1 to 64 characters.

    Errors:
    - `ValidationError` (400): the request breaks a field rule, e.g. more than 16 steps (`field`
    `steps`) or an empty `replace.from` (`field` `steps[<i>].replace.from`).
    - `ResultTooLarge` (422): a step's result is longer than 10000 characters; `step_index` names it.
    Steps run in order, so the first such step decides.

    Args:
        body (TransformRequest): A text and the pipeline of steps to apply to it, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BadGateway | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ResultTooLarge | ServiceUnavailable | TransformResponse | UnknownError | UnsupportedMediaType | ValidationError]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TransformRequest,
) -> (
    BadGateway
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ResultTooLarge
    | ServiceUnavailable
    | TransformResponse
    | UnknownError
    | UnsupportedMediaType
    | ValidationError
    | None
):
    """Apply a pipeline of text transformations

     Applies `steps` to `text` in order and returns the result, every step's output and statistics
    (`chars_in`, `chars_out`, `steps`). A step is an object with exactly one key: `reverse` (by Unicode
    scalar value), `case` (`upper`, `lower`, or `title`: first character of each whitespace-separated
    word uppercased, the rest lowercased), `replace` (every occurrence of `from` by `to`) or `truncate`
    (keep the first `max_chars` characters). At most 16 steps; a `replace.from` has 1 to 64 characters.

    Errors:
    - `ValidationError` (400): the request breaks a field rule, e.g. more than 16 steps (`field`
    `steps`) or an empty `replace.from` (`field` `steps[<i>].replace.from`).
    - `ResultTooLarge` (422): a step's result is longer than 10000 characters; `step_index` names it.
    Steps run in order, so the first such step decides.

    Args:
        body (TransformRequest): A text and the pipeline of steps to apply to it, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BadGateway | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ResultTooLarge | ServiceUnavailable | TransformResponse | UnknownError | UnsupportedMediaType | ValidationError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
