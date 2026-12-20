from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.api_error import ApiError
from ...models.bad_gateway import BadGateway
from ...models.bad_request import BadRequest
from ...models.gateway_timeout import GatewayTimeout
from ...models.internal_error import InternalError
from ...models.not_found import NotFound
from ...models.payload_too_large import PayloadTooLarge
from ...models.reverse_request import ReverseRequest
from ...models.reverse_response import ReverseResponse
from ...models.service_unavailable import ServiceUnavailable
from ...models.unsupported_media_type import UnsupportedMediaType
from ...models.validation_error import ValidationError
from ...types import Response


def _get_kwargs(
    *,
    body: ReverseRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/reverse",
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
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ReverseResponse
    | ServiceUnavailable
    | UnsupportedMediaType
    | None
):
    if response.status_code == 200:
        response_200 = ReverseResponse.from_dict(response.json())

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
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ReverseResponse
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
    body: ReverseRequest,
) -> Response[
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ReverseResponse
    | ServiceUnavailable
    | UnsupportedMediaType
]:
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (ReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | BadGateway | BadRequest | ValidationError | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ReverseResponse | ServiceUnavailable | UnsupportedMediaType]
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
    body: ReverseRequest,
) -> (
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ReverseResponse
    | ServiceUnavailable
    | UnsupportedMediaType
    | None
):
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (ReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | BadGateway | BadRequest | ValidationError | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ReverseResponse | ServiceUnavailable | UnsupportedMediaType
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReverseRequest,
) -> Response[
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ReverseResponse
    | ServiceUnavailable
    | UnsupportedMediaType
]:
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (ReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | BadGateway | BadRequest | ValidationError | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ReverseResponse | ServiceUnavailable | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReverseRequest,
) -> (
    ApiError
    | BadGateway
    | BadRequest
    | ValidationError
    | GatewayTimeout
    | InternalError
    | NotFound
    | PayloadTooLarge
    | ReverseResponse
    | ServiceUnavailable
    | UnsupportedMediaType
    | None
):
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (ReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | BadGateway | BadRequest | ValidationError | GatewayTimeout | InternalError | NotFound | PayloadTooLarge | ReverseResponse | ServiceUnavailable | UnsupportedMediaType
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
