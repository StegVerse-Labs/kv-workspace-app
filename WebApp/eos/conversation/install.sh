#!/bin/bash
# Installs/restores the EOS conversational service DEMAND-
# INSTANTIATION units from this repository directory. Idempotent.
#
# Only the SOCKET is enabled. The service is never enabled and
# never started by this script — an arriving act instantiates it
# through the socket, and the instance dismisses itself when idle.
# A healthy at-rest state is: socket active, service inactive, and
# the health surface answering on demand (a probe is itself an act).
#
# EOS_APP_DIR may name the parent WebApp/eos directory when this
# script is invoked from the EOS install; standalone, it installs
# from its own directory.
set -e
BASE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$BASE/logs" "$BASE/segments"
systemctl stop eos.service 2>/dev/null || true

cat > /etc/systemd/system/eos.service <<EOF
[Unit]
Description=EOS — EcOSystem Chat conversational service (proving instance) — per-turn process dispatch over hash-chained segments. DEMAND-INSTANTIATED: started by eos.socket when an act arrives; dismisses itself after EOS_IDLE_EXIT_SECONDS without an act. No [Install] section by design — nothing enables this unit; the socket summons it. Conversation state lives in segment records on disk; the instance holds nothing between acts.
After=network.target

[Service]
Type=simple
WorkingDirectory=$BASE
ExecStart=/usr/bin/python3 $BASE/eos_service.py
Restart=no
MemoryMax=1G
Environment=EOS_PORT=8793
Environment=EOS_IDLE_EXIT_SECONDS=180
StandardOutput=append:$BASE/logs/service.log
StandardError=append:$BASE/logs/service.log
EOF

cat > /etc/systemd/system/eos.socket <<'EOF'
[Unit]
Description=EOS demand socket: the standing invitation on 127.0.0.1:8793. The component itself is NOT resident; an arriving act instantiates eos.service against the segment records, and the instance dismisses itself when the acts stop.

[Socket]
ListenStream=127.0.0.1:8793
Service=eos.service

[Install]
WantedBy=sockets.target
EOF

systemctl daemon-reload
systemctl disable eos.service 2>/dev/null || true
systemctl enable --now eos.socket
systemctl is-active eos.socket
