#!/usr/bin/env bash
set -uo pipefail

versions=(v1 v2c v3-a v3-b v3-c v3-d)
failed=0
results=()

for version in "${versions[@]}"; do
  echo "::group::SNMP test matrix: ${version}"
  if SNMP_TEST_VERSION="$version" bash tests/test_snmp_agent.sh; then
    results+=("| ${version} | PASS |")
  else
    status=$?
    results+=("| ${version} | FAIL (exit ${status}) |")
    failed=1
  fi
  echo "::endgroup::"
done

{
  echo "## SNMP authentication test matrix"
  echo "| Authentication | Result |"
  echo "|---|---|"
  printf '%s\n' "${results[@]}"
} >> "${GITHUB_STEP_SUMMARY:-/dev/null}"

if (( failed != 0 )); then
  echo "One or more SNMP authentication tests failed." >&2
  exit 1
fi

echo "All SNMP authentication tests passed."
