from http import HTTPStatus
from typing import Any

import httpx2

from ...client import AuthenticatedClient, Client
from ...models.api_error import ApiError
from ...models.echo_alpha_echo_request import EchoAlphaEchoRequest
from ...models.echo_alpha_echo_response import EchoAlphaEchoResponse
from ...types import Response


def _get_kwargs(
    *,
    body: EchoAlphaEchoRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/echo-alpha/echo",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ApiError | EchoAlphaEchoResponse:
    if response.status_code == 200:
        response_200 = EchoAlphaEchoResponse.from_dict(response.json())

        return response_200

    response_default = ApiError.from_dict(response.json())

    return response_default


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ApiError | EchoAlphaEchoResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EchoAlphaEchoRequest,
) -> Response[ApiError | EchoAlphaEchoResponse]:
    """Echo a message

     Returns `message` concatenated `repeat` times (no separator).

    Args:
        body (EchoAlphaEchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | EchoAlphaEchoResponse]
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
    body: EchoAlphaEchoRequest,
) -> ApiError | EchoAlphaEchoResponse | None:
    """Echo a message

     Returns `message` concatenated `repeat` times (no separator).

    Args:
        body (EchoAlphaEchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | EchoAlphaEchoResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EchoAlphaEchoRequest,
) -> Response[ApiError | EchoAlphaEchoResponse]:
    """Echo a message

     Returns `message` concatenated `repeat` times (no separator).

    Args:
        body (EchoAlphaEchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | EchoAlphaEchoResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EchoAlphaEchoRequest,
) -> ApiError | EchoAlphaEchoResponse | None:
    """Echo a message

     Returns `message` concatenated `repeat` times (no separator).

    Args:
        body (EchoAlphaEchoRequest): Message to echo back.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | EchoAlphaEchoResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
