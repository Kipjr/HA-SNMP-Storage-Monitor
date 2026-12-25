#!/usr/bin/env bash
set -euo pipefail
HOST=127.0.0.1
PORT=161
STORAGE_TYPE=1.3.6.1.2.1.25.2.3.1.2
STORAGE_DESCR=1.3.6.1.2.1.25.2.3.1.3
STORAGE_SIZE=1.3.6.1.2.1.25.2.3.1.5
STORAGE_USED=1.3.6.1.2.1.25.2.3.1.6
MEMORY_TYPE=1.3.6.1.2.1.25.2.1.2
DISK_TYPE=1.3.6.1.2.1.25.2.1.4
case "${SNMP_TEST_VERSION:?SNMP_TEST_VERSION is required}" in
  v1) AUTH=(-v1 -c Public1) ;;
  v2c) AUTH=(-v2c -c Public2) ;;
  v3-a) AUTH=(-v3 -l authPriv -u User3a -a SHA -A Auth3a-2026-XYZ! -x AES256 -X Encrypt3a-2026!!) ;;
  v3-b) AUTH=(-v3 -l authPriv -u User3b -a MD5 -A Auth3b-2026-XYZ! -x DES -X Encrypt3b-2026!!) ;;
  v3-c) AUTH=(-v3 -l authPriv -u User3c -a SHA-256 -A Auth3c-2026-XYZ! -x AES256 -X Encrypt3c-2026!!) ;;
  v3-d) AUTH=(-v3 -l authPriv -u User3d -a SHA-512 -A Auth3d-2026-XYZ! -x AES256 -X Encrypt3d-2026!!) ;;
  *) echo "Unsupported SNMP_TEST_VERSION: $SNMP_TEST_VERSION" >&2; exit 2 ;;
esac
snmp_walk() { snmpwalk -On -Oe -t 3 -r 1 -m '' -M '' "${AUTH[@]}" "$HOST:$PORT" "$1"; }
echo "Checking SNMP agent identity for $SNMP_TEST_VERSION"
snmpget -On -t 3 -r 1 -m '' -M '' "${AUTH[@]}" "$HOST:$PORT" 1.3.6.1.2.1.1.5.0
types="$(snmp_walk "$STORAGE_TYPE")"
find_index() {
  local wanted="$1"
  awk -v wanted="$wanted" '
    $0 ~ / = OID: / {
      value=$0
      sub(/^.* = OID: /, "", value)
      sub(/^\./, "", value)
      if (value == wanted) {
        row_id=$1
        sub(/^.*\./, "", row_id)
        print row_id
        exit
      }
    }
  ' <<<"$types"
}
read_row() {
  local label="$1" row_index="$2"
  if [[ -z "$row_index" ]]; then
    echo "No $label row found in hrStorageTable" >&2
    echo "$types" >&2
    exit 1
  fi
  echo "$label index=$row_index"
  snmpget -On -t 3 -r 1 -m '' -M '' "${AUTH[@]}" "$HOST:$PORT" "$STORAGE_DESCR.$row_index"
  snmpget -On -t 3 -r 1 -m '' -M '' "${AUTH[@]}" "$HOST:$PORT" "$STORAGE_SIZE.$row_index"
  snmpget -On -t 3 -r 1 -m '' -M '' "${AUTH[@]}" "$HOST:$PORT" "$STORAGE_USED.$row_index"
}
memory_index="$(find_index "$MEMORY_TYPE")"
disk_index="$(find_index "$DISK_TYPE")"
read_row memory "$memory_index"
read_row disk "$disk_index"
echo "PASS: $SNMP_TEST_VERSION can read the first memory and disk rows"
