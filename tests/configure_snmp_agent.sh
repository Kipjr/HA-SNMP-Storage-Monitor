#!/usr/bin/env bash
set -euo pipefail

AGENT=/etc/snmp/snmpd.conf

# Keep the agent configuration separate from the persistent USM key store.
sudo install -d -o Debian-snmp -g Debian-snmp /var/lib/snmp
sudo touch "$AGENT"
sudo chown root:root "$AGENT"
sudo chmod 644 "$AGENT"

sudo systemctl stop snmpd

# Remove any previous test users before provisioning them.
sudo sed -i -E '/^rouser User3[abcd]([[:space:]]|$)/d' "$AGENT"
sudo sed -i -E '/^createUser User3[abcd]([[:space:]]|$)/d' /var/lib/snmp/snmpd.conf 2>/dev/null || true

# net-snmp-create-v3-user writes the localized USM user to the persistent
# snmpd state file. Run it while snmpd is stopped, as required by Net-SNMP.
net-snmp-create-v3-user -ro -A "Auth3a-2026-XYZ!" -a SHA -X "Encrypt3a-2026!!" -x AES256 User3a
net-snmp-create-v3-user -ro -A "Auth3b-2026-XYZ!" -a MD5 -X "Encrypt3b-2026!!" -x DES User3b
net-snmp-create-v3-user -ro -A "Auth3c-2026-XYZ!" -a SHA-256 -X "Encrypt3c-2026!!" -x AES256 User3c
net-snmp-create-v3-user -ro -A "Auth3d-2026-XYZ!" -a SHA-512 -X "Encrypt3d-2026!!" -x AES256 User3d

# Ensure every test account has read-only access in the agent configuration.
for user in User3a User3b User3c User3d; do
  if ! grep -Eq "^rouser[[:space:]]+$user([[:space:]]|$)" "$AGENT"; then
    echo "rouser $user priv" | sudo tee -a "$AGENT" >/dev/null
  fi
done

sudo tee "$AGENT" >/dev/null <<'EOF'
agentAddress udp:127.0.0.1:161
rocommunity Public1 127.0.0.1
rocommunity Public2 127.0.0.1
sysLocation GitHub Actions
sysContact CI
sysName snmp-ci-agent
disk / 100000
EOF

# The base configuration above is written after user creation; restore the
# required read-only SNMPv3 access entries.
for user in User3a User3b User3c User3d; do
  echo "rouser $user priv" | sudo tee -a "$AGENT" >/dev/null
done

sudo systemctl start snmpd
for attempt in $(seq 1 20); do
  if snmpget -v2c -c Public2 -On -t 1 -r 0 127.0.0.1 1.3.6.1.2.1.1.5.0 >/dev/null 2>&1; then
    exit 0
  fi
  sleep 1
done
sudo journalctl -u snmpd --no-pager -n 100
exit 1
