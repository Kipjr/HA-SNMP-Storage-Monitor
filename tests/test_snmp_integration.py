"""Component integration tests with mocked PySNMP commands; no network sockets."""

# Tests deliberately inspect the internal command argument factory.
# pylint: disable=protected-access

from unittest.mock import AsyncMock

import pytest

from custom_components.snmp_storage_monitor.exceptions import SnmpConnectionError, SnmpResponseError
from custom_components.snmp_storage_monitor.snmp import SnmpClient


class FakeValue:
    """Minimal PySNMP value object."""

    # PySNMP exposes this method using its historical camelCase API.
    # pylint: disable=too-few-public-methods

    def __init__(self, value: str) -> None:
        self.value = value

    def prettyPrint(self) -> str:  # pylint: disable=invalid-name
        """Return the value in PySNMP display format."""
        return self.value


@pytest.mark.integration
async def test_get_decodes_component_response(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise SnmpClient GET response handling."""
    client = object.__new__(SnmpClient)
    client.host = "mock-agent"
    client._args = AsyncMock(return_value=())

    async def fake_get(*_args):
        return None, 0, 0, [(None, FakeValue("mock-host"))]

    monkeypatch.setattr("custom_components.snmp_storage_monitor.snmp.get_cmd", fake_get)
    assert (await client.async_get("1.3.6.1.2.1.1.5.0")).prettyPrint() == "mock-host"


@pytest.mark.integration
async def test_get_reports_agent_status_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure an SNMP error status is not treated as an empty successful response."""
    client = object.__new__(SnmpClient)
    client.host = "mock-agent"
    client._args = AsyncMock(return_value=())

    async def fake_get(*_args):
        return None, FakeValue("authorizationError"), 1, []

    monkeypatch.setattr("custom_components.snmp_storage_monitor.snmp.get_cmd", fake_get)
    with pytest.raises(SnmpResponseError, match="authorizationError"):
        await client.async_get("1.3.6.1.2.1.1.5.0")


@pytest.mark.integration
async def test_walk_decodes_component_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise SnmpClient WALK iteration and OID/value conversion."""
    client = object.__new__(SnmpClient)
    client.host = "mock-agent"
    client._args = AsyncMock(return_value=())

    async def fake_walk(*_args, **_kwargs):
        yield None, 0, 0, [
            (FakeValue("1.3.6.1.2.1.25.2.3.1.3.1"), FakeValue("/"))
        ]

    monkeypatch.setattr("custom_components.snmp_storage_monitor.snmp.walk_cmd", fake_walk)
    assert await client.async_walk("1.3.6.1.2.1.25.2.3.1.3") == [
        ("1.3.6.1.2.1.25.2.3.1.3.1", "/")
    ]


@pytest.mark.integration
async def test_walk_reports_agent_status_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure WALK errors identify the failed operation."""
    client = object.__new__(SnmpClient)
    client.host = "mock-agent"
    client._args = AsyncMock(return_value=())

    async def fake_walk(*_args, **_kwargs):
        yield None, FakeValue("authorizationError"), 1, []

    monkeypatch.setattr("custom_components.snmp_storage_monitor.snmp.walk_cmd", fake_walk)
    with pytest.raises(SnmpConnectionError, match="authorizationError"):
        await client.async_walk("1.3.6.1.2.1.25.2.3.1.3")
