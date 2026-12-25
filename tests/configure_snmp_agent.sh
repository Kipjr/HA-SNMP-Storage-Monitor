#!/usr/bin/env bash
set -euo pipefail

PERSISTENT=/var/lib/snmp/snmpd.conf
AGENT=/etc/snmp/snmpd.conf
sudo install -d -o Debian-snmp -g Debian-snmp /var/lib/snmp
sudo touch "$PERSISTENT"
sudo chown Debian-snmp:Debian-snmp "$PERSISTENT"
sudo chmod 600 "$PERSISTENT"

sudo tee "$PERSISTENT" >/dev/null <<'EOF'
createUser User3a SHA Auth3a-2026-XYZ! AES256 Encrypt3a-2026!!
createUser User3b MD5 Auth3b-2026-XYZ! DES Encrypt3b-2026!!
createUser User3c SHA-256 Auth3c-2026-XYZ! AES256 Encrypt3c-2026!!
createUser User3d SHA-512 Auth3d-2026-XYZ! AES256 Encrypt3d-2026!!
EOF

sudo tee "$AGENT" >/dev/null <<'EOF'
agentAddress udp:127.0.0.1:161
rocommunity Public1 127.0.0.1
rocommunity Public2 127.0.0.1
rouser User3a priv
rouser User3b priv
rouser User3c priv
rouser User3d priv
sysLocation GitHub Actions
sysContact CI
sysName snmp-ci-agent
disk / 100000
EOF

sudo systemctl restart snmpd
for attempt in $(seq 1 20); do
  if snmpget -v2c -c Public2 -On -t 1 -r 0 127.0.0.1 1.3.6.1.2.1.1.5.0 >/dev/null 2>&1; then
    exit 0
  fi
  sleep 1
done
sudo journalctl -u snmpd --no-pager -n 100
exit 1
