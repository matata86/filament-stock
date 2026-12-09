#!/bin/sh
# Entry point: sanity check of options, then hand over to the Python server.
if [ ! -f /data/options.json ]; then
  echo "[printhub] /data/options.json is missing, is the add-on running outside the Supervisor?" >&2
  sleep 30
  exit 1
fi
cd /opt/p2st || exit 1
exec python3 -u -m app
