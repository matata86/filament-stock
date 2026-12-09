#!/bin/bash
# Build check for every device in manifest.xml + Store export (.iq, no token inside).
# Usage: ./build-all.sh [iq-output-dir]   (default ~/.cache/printhub)
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd); SDK=$(cat ~/.Garmin/ConnectIQ/current-sdk.cfg)
key="${GARMIN_KEY:-$HOME/.Garmin/developer_key.der}"; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
bad=0; n=0
for d in $(grep -o 'product id="[a-z0-9]*"' "$here/manifest.xml" | cut -d'"' -f2); do
  n=$((n+1)); o=$("$SDK/bin/monkeyc" -f "$here/monkey.jungle" -d "$d" -y "$key" -o "$tmp/$d.prg" -w -l 2 2>&1)
  if echo "$o" | grep -qiE "error|warning" || [ ! -s "$tmp/$d.prg" ]; then bad=$((bad+1)); echo "FAIL $d"; echo "$o" | head -5; fi
done
echo "devices: $n, failed: $bad"
out="${1:-$HOME/.cache/printhub}"; mkdir -p "$out"
"$SDK/bin/monkeyc" -e -r -f "$here/monkey.jungle" -y "$key" -o "$out/PrintHub.iq" -w -l 2 | tail -2
tok="${GARMIN_HA_TOKEN:-}"   # optional: if set, checks that the token is not inside the .iq
[ -n "$tok" ] && echo "token occurrences in .iq (must be 0): $(unzip -p "$out/PrintHub.iq" 2>/dev/null | grep -ac -- "$tok")"
exit $((bad > 0))
