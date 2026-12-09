#!/bin/bash
# Build PrintHub for USB sideload with the Home Assistant URL and token baked in as property defaults
# (sideloaded apps get no settings in Garmin Connect).
#
#   GARMIN_HA_URL=https://ha.example.com GARMIN_HA_TOKEN=... ./build-sideload.sh [device]
#
# Optional env: GARMIN_KEY (developer key, default ~/.Garmin/developer_key.der),
#               APP_ID (replace the app id from manifest.xml, e.g. to overwrite an app sideloaded earlier),
#               OUT_DIR (default ~/.cache/printhub).
# The resulting .prg contains the token, so it is written outside the repository.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
url="${GARMIN_HA_URL:-}"; tok="${GARMIN_HA_TOKEN:-}"
[ -n "$url" ] && [ -n "$tok" ] || { echo "Set GARMIN_HA_URL and GARMIN_HA_TOKEN in the environment." >&2; exit 1; }
dev="${1:-fr970}"
key="${GARMIN_KEY:-$HOME/.Garmin/developer_key.der}"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
cp -r "$here/." "$work/"; rm -rf "$work/bin"
if [ -n "${APP_ID:-}" ]; then
  sed -i -E "s/(<iq:application id=\")[0-9a-f]{32}/\1$APP_ID/" "$work/manifest.xml"
fi
URL="$url" TOK="$tok" python3 - "$work/resources/properties/properties.xml" <<'P'
import os, sys
from xml.sax.saxutils import escape
p = sys.argv[1]; s = open(p).read()
for k, v in (("url", os.environ["URL"]), ("token", os.environ["TOK"])):
    old = f'<property id="{k}" type="string"></property>'
    assert old in s, old
    s = s.replace(old, f'<property id="{k}" type="string">{escape(v)}</property>')
open(p, "w").write(s)
P
out="${OUT_DIR:-$HOME/.cache/printhub}"; mkdir -p "$out"; chmod 700 "$out"
SDK=$(cat ~/.Garmin/ConnectIQ/current-sdk.cfg)
"$SDK/bin/monkeyc" -f "$work/monkey.jungle" -d "$dev" -y "$key" -o "$out/PrintHub.prg" -w | tail -1
echo "$out/PrintHub.prg -> copy it to GARMIN/APPS/ on the watch"
