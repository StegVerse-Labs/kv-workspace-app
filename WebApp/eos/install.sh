#!/bin/bash
# Install/refresh the EOS app service (port 8828).
set -e
cat > /etc/systemd/system/eos-app.service <<'EOF'
[Unit]
Description=EOS app — the inversion of StegWS (chamber docket, rundown, vault cards, ask door)
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/hatch/workspace/eos-app/run.py
WorkingDirectory=/home/hatch/workspace/eos-app
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now eos-app.service
systemctl is-active eos-app.service
