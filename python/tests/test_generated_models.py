"""Pin down how the generated models behave for this spec (offline).

These tests document generator behaviour the README describes; they fail if a
regeneration changes it.
"""

from __future__ import annotations

from i6_api_client.models import (
    ApiError,
    EchoAlphaEchoRequest,
    EchoBetaReverseRequest,
)
from i6_api_client.types import UNSET, Unset


def test_schema_defaults_are_sent_explicitly() -> None:
    assert EchoAlphaEchoRequest(message="x").to_dict() == {"message": "x", "repeat": 1}
    assert EchoBetaReverseRequest(text="x", tags=[]).to_dict() == {
        "text": "x",
        "tags": [],
        "uppercase": False,
    }


def test_unset_is_still_needed_to_omit_a_defaulted_field() -> None:
    assert EchoAlphaEchoRequest(message="x", repeat=UNSET).to_dict() == {"message": "x"}


def test_from_dict_does_not_apply_defaults() -> None:
    assert isinstance(EchoAlphaEchoRequest.from_dict({"message": "x"}).repeat, Unset)


def test_bounds_are_not_validated_client_side() -> None:
    assert EchoAlphaEchoRequest(message="x", repeat=500).to_dict()["repeat"] == 500


def test_api_error_decodes_platform_envelope() -> None:
    parsed = ApiError.from_dict({"error": {"code": "bad_request", "message": "héllo 👋"}})
    assert (parsed.error.code, parsed.error.message) == ("bad_request", "héllo 👋")
