#!/usr/bin/env bash
set -euo pipefail

AGENT=/etc/snmp/snmpd.conf

sudo tee "$AGENT" >/dev/null <<'EOF'
agentAddress udp:127.0.0.1:161
rocommunity Public1 127.0.0.1
rocommunity Public2 127.0.0.1
sysLocation GitHub Actions
sysContact CI
sysName snmp-ci-agent
disk / 100000
EOF

sudo install -d -o Debian-snmp -g Debian-snmp /var/lib/snmp
sudo touch /var/lib/snmp/snmpd.conf
sudo chown Debian-snmp:Debian-snmp /var/lib/snmp/snmpd.conf
sudo chmod 600 /var/lib/snmp/snmpd.conf

sudo systemctl stop snmpd

# Create persistent SNMPv3 USM users while snmpd is stopped.
net-snmp-create-v3-user -ro -A "Auth3a-2026-XYZ!" -a SHA -X "Encrypt3a-2026!!" -x AES256 User3a
net-snmp-create-v3-user -ro -A "Auth3b-2026-XYZ!" -a MD5 -X "Encrypt3b-2026!!" -x DES User3b
net-snmp-create-v3-user -ro -A "Auth3c-2026-XYZ!" -a SHA-256 -X "Encrypt3c-2026!!" -x AES256 User3c
net-snmp-create-v3-user -ro -A "Auth3d-2026-XYZ!" -a SHA-512 -X "Encrypt3d-2026!!" -x AES256 User3d

# Ensure read-only access is present, even if the utility does not add it.
for user in User3a User3b User3c User3d; do
  if ! grep -Eq "^rouser[[:space:]]+$user([[:space:]]|$)" "$AGENT"; then
    echo "rouser $user priv" | sudo tee -a "$AGENT" >/dev/null
  fi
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
