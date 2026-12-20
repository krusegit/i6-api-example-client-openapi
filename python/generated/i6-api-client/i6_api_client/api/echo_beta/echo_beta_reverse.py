from http import HTTPStatus
from typing import Any

import httpx2

from ...client import AuthenticatedClient, Client
from ...models.api_error import ApiError
from ...models.echo_beta_reverse_request import EchoBetaReverseRequest
from ...models.echo_beta_reverse_response import EchoBetaReverseResponse
from ...types import Response


def _get_kwargs(
    *,
    body: EchoBetaReverseRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/echo-beta/reverse",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ApiError | EchoBetaReverseResponse:
    if response.status_code == 200:
        response_200 = EchoBetaReverseResponse.from_dict(response.json())

        return response_200

    response_default = ApiError.from_dict(response.json())

    return response_default


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ApiError | EchoBetaReverseResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EchoBetaReverseRequest,
) -> Response[ApiError | EchoBetaReverseResponse]:
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (EchoBetaReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | EchoBetaReverseResponse]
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
    body: EchoBetaReverseRequest,
) -> ApiError | EchoBetaReverseResponse | None:
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (EchoBetaReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | EchoBetaReverseResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EchoBetaReverseRequest,
) -> Response[ApiError | EchoBetaReverseResponse]:
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (EchoBetaReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiError | EchoBetaReverseResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EchoBetaReverseRequest,
) -> ApiError | EchoBetaReverseResponse | None:
    """Reverse a text

     Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are
    echoed unchanged.

    Args:
        body (EchoBetaReverseRequest): Text to reverse.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiError | EchoBetaReverseResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
