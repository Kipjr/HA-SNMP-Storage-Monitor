"""Live integration tests against the SNMP agent configured by CI."""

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
@pytest.mark.allow_hosts(["127.0.0.1"])
async def test_component_reads_live_snmp_storage(
    hass: HomeAssistant,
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

    assert await client.async_test_permissions() == (True, True)

    rows = await client.async_get_storage_table()

    assert rows
    assert all(row.index.isdigit() for row in rows)
    assert all(row.name and row.unit > 0 and row.size > 0 for row in rows)
    assert all(row.size_bytes == row.unit * row.size for row in rows)
