"""Live integration tests against the SNMP agent configured by CI."""

# The socket fixture is intentionally requested only for this live-test module.
# pylint: disable=unused-argument

import pytest
from homeassistant.core import HomeAssistant

from custom_components.snmp_storage_monitor.const import (
    CONF_AUTH_KEY,
    CONF_AUTH_PROTOCOL,
    CONF_COMMUNITY,
    CONF_HOST,
    CONF_PORT,
    CONF_PRIV_KEY,
    CONF_PRIV_PROTOCOL,
    CONF_USERNAME,
    CONF_VERSION,
)
from custom_components.snmp_storage_monitor.exceptions import SnmpMonitorError
from custom_components.snmp_storage_monitor.snmp import SnmpClient


@pytest.mark.parametrize(
    ("version", "credentials"),
    [
        ("1", {CONF_COMMUNITY: "Public1"}),
        ("2c", {CONF_COMMUNITY: "Public2"}),
        (
            "3",
            {
                CONF_USERNAME: "User3a",
                CONF_AUTH_PROTOCOL: "hmac-sha",
                CONF_AUTH_KEY: "Auth3a-2026-XYZ!",
                CONF_PRIV_PROTOCOL: "aes-cfb-128",
                CONF_PRIV_KEY: "Encrypt3a-2026!!",
            },
        ),
        (
            "3",
            {
                CONF_USERNAME: "User3b",
                CONF_AUTH_PROTOCOL: "hmac-md5",
                CONF_AUTH_KEY: "Auth3b-2026-XYZ!",
                CONF_PRIV_PROTOCOL: "des",
                CONF_PRIV_KEY: "Encrypt3b-2026!!",
            },
        ),
        (
            "3",
            {
                CONF_USERNAME: "User3c",
                CONF_AUTH_PROTOCOL: "hmac192-sha256",
                CONF_AUTH_KEY: "Auth3c-2026-XYZ!",
                CONF_PRIV_PROTOCOL: "aes-cfb-128",
                CONF_PRIV_KEY: "Encrypt3c-2026!!",
            },
        ),
        (
            "3",
            {
                CONF_USERNAME: "User3d",
                CONF_AUTH_PROTOCOL: "hmac384-sha512",
                CONF_AUTH_KEY: "Auth3d-2026-XYZ!",
                CONF_PRIV_PROTOCOL: "aes-cfb-128",
                CONF_PRIV_KEY: "Encrypt3d-2026!!",
            },
        ),
    ],
    ids=(
        "snmp-v1",
        "snmp-v2c",
        "snmpv3-sha-aes",
        "snmpv3-md5-des",
        "snmpv3-sha256-aes",
        "snmpv3-sha512-aes",
    ),
)
@pytest.mark.live
@pytest.mark.enable_socket
async def test_component_reads_live_snmp_storage(
    hass: HomeAssistant,
    socket_enabled: None,
    version: str,
    credentials: dict[str, str],
) -> None:
    """Verify the integration client against the live CI SNMP agent."""
    client = SnmpClient(
        hass,
        {
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 161,
            CONF_VERSION: version,
            **credentials,
        },
    )

    try:
        sysname = await client.async_get("1.3.6.1.2.1.1.5.0")
    except SnmpMonitorError as err:
        pytest.fail(
            f"SNMP GET sysName failed for version {version}: "
            f"{type(err).__name__}: {err}"
        )
    assert sysname.prettyPrint() == "snmp-ci-agent", (
        f"SNMP GET sysName returned unexpected value: {sysname.prettyPrint()}"
    )

    try:
        descriptions = await client.async_walk("1.3.6.1.2.1.25.2.3.1.3")
    except SnmpMonitorError as err:
        pytest.fail(
            f"SNMP WALK hrStorageDescr failed for version {version}: "
            f"{type(err).__name__}: {err}"
        )
    assert descriptions, (
        "SNMP agent responded, but hrStorageDescr returned no rows. "
        "Check the agent view and rouser permissions."
    )

    try:
        rows = await client.async_get_storage_table()
    except SnmpMonitorError as err:
        pytest.fail(
            f"SNMP storage table read failed for version {version}: "
            f"{type(err).__name__}: {err}"
        )

    assert rows
    assert all(row.index.isdigit() for row in rows)
    assert all(row.name and row.unit > 0 and row.size > 0 for row in rows)
    assert all(row.size_bytes == row.unit * row.size for row in rows)
