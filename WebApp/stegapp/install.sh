#!/bin/bash
# Install/refresh the StegApp face from THIS repository checkout
# (Leg 9, F07): stegapp-face.service renders StegApp per request
# from the KV ledgers mounted under the state root.
#
# Required install input: STEGAPP_KV_ASSISTANT_DIR — the parent
# directory of the kv_assistant package (the F01 KV package
# carriage; repo home SV-011/knowledge-chamber). The face fails
# closed at startup, naming this input, when it is absent.
#
# State: no KV content, custody file, or node record is carried in
# this repository. install.sh creates the empty state layout; each
# root is mounted at install from the node's / org's own KV record
# (the org chains' roots under state/org-kv are the orgs' own
# records, mounted by their holders). The founder surface reads
# published exports mounted under state/mounted-record/.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
STATE="${STEGAPP_STATE_ROOT:-$HERE/state}"
: "${STEGAPP_KV_ASSISTANT_DIR:?Set STEGAPP_KV_ASSISTANT_DIR to the parent directory of the kv_assistant package (F01 KV package carriage)}"

mkdir -p "$STATE"/{correspondence-kv/root,contacts-kv/root,kv-nodes,\
org-kv/root,org-kv/steglearnkv/root,org-kv/devkv/root,\
org-kv/founderkv/root,messenger-nodes,demo-nodes,demo-inbox/root,\
packages,anchor-state,mounted-record/endpoint/receipts,\
mounted-record/anchor}

cat > /etc/systemd/system/stegapp-face.service <<EOF
[Unit]
Description=StegApp face origin — rendered per request from the mounted KV ledgers on 127.0.0.1:8836, for binding at stegapp.stegverse.org via tunnel ingress.
After=network.target

[Service]
ExecStart=/usr/bin/python3 $HERE/serve.py
WorkingDirectory=$HERE
Environment=STEGAPP_STATE_ROOT=$STATE
Environment=STEGAPP_KV_ASSISTANT_DIR=$STEGAPP_KV_ASSISTANT_DIR
Environment=STEGAPP_PORT=8836
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now stegapp-face.service
systemctl is-active stegapp-face.service
