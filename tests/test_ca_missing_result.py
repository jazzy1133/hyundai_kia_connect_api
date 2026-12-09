"""CA status calls that answer success without a result.

Hyundai-Kia-Connect/kia_uvo#2149: the Canadian lstvhclsts endpoint can
return responseCode 0 with no ``result`` field at all (a dead session
that still reports Success). The code used to index
``response["result"]["status"]`` and die with ``KeyError: 'result'`` on
every poll, while the token check kept passing, so the integration never
recovered on its own. A missing result is now an expired token, which
the coordinator surfaces as an auth failure instead of an unhandled
error.
"""

from unittest.mock import MagicMock

import pytest

from hyundai_kia_connect_api.KiaUvoApiCA import KiaUvoApiCA
from hyundai_kia_connect_api.Token import Token
from hyundai_kia_connect_api.Vehicle import Vehicle
from hyundai_kia_connect_api.exceptions import AuthenticationTokenExpiredError


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


def _make_api() -> KiaUvoApiCA:
    api = KiaUvoApiCA(region=2, brand=2, language="en")
    api._sessions = MagicMock()
    return api


def _make_token() -> Token:
    return Token(
        username="user@test.com",
        password="pw",
        access_token="AT1",
        refresh_token="RT1",
        device_id="DEV",
    )


def _make_vehicle() -> Vehicle:
    return Vehicle(id="v1", name="test", model="test")


@pytest.mark.parametrize(
    "payload",
    [
        {"responseHeader": {"responseCode": 0}},
        {"responseHeader": {"responseCode": 0}, "result": {}},
        {"responseHeader": {"responseCode": 0}, "result": {"other": 1}},
    ],
)
def test_cached_state_without_result_is_expired_token(payload):
    api = _make_api()
    api._sessions.post.return_value = _FakeResponse(payload)
    with pytest.raises(AuthenticationTokenExpiredError):
        api._get_cached_vehicle_state(_make_token(), _make_vehicle())
    assert api._sessions.post.call_args.args[0].endswith("lstvhclsts")


@pytest.mark.parametrize(
    "payload",
    [
        {"responseHeader": {"responseCode": 0}},
        {"responseHeader": {"responseCode": 0}, "result": {}},
    ],
)
def test_forced_state_without_result_is_expired_token(payload):
    api = _make_api()
    api._sessions.post.return_value = _FakeResponse(payload)
    with pytest.raises(AuthenticationTokenExpiredError):
        api._get_forced_vehicle_state(_make_token(), _make_vehicle())
    assert api._sessions.post.call_args.args[0].endswith("rltmvhclsts")


def test_cached_state_with_result_still_parses():
    api = _make_api()
    api._sessions.post.return_value = _FakeResponse(
        {
            "responseHeader": {"responseCode": 0},
            "result": {"status": {"airCtrlOn": False}},
        }
    )
    state = api._get_cached_vehicle_state(_make_token(), _make_vehicle())
    assert state == {"status": {"airCtrlOn": False}}
