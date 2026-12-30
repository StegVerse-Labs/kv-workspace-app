#!/bin/bash
# Install/refresh the EOS faces from THIS repository checkout
# (Leg 9, F13): the app face (eos-app.service — chamber docket,
# rundown, vault cards, ask door) and the conversational proving
# instance (eos.service + eos.socket, demand-instantiated; see
# conversation/install.sh, invoked below).
#
# The install path is the checkout: no path in any unit points at
# a coordinator workspace. EOS_RECORDS_DIR names the records
# mirror the face derives from; refresh it from the published
# record with:  python3 records.py --sync "$EOS_RECORDS_DIR"
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
RECORDS_DIR="${EOS_RECORDS_DIR:-$HERE/records-mirror}"
mkdir -p "$RECORDS_DIR"

cat > /etc/systemd/system/eos-app.service <<EOF
[Unit]
Description=EOS app — the inversion of StegWS (chamber docket, rundown, vault cards, ask door)
After=network.target

[Service]
ExecStart=/usr/bin/python3 $HERE/run.py
WorkingDirectory=$HERE
Environment=EOS_RECORDS_DIR=$RECORDS_DIR
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now eos-app.service
systemctl is-active eos-app.service

# The conversational instance: demand-instantiated via its socket.
EOS_APP_DIR="$HERE" bash "$HERE/conversation/install.sh"
