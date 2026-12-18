#!/usr/bin/env bash
set -e
apt-get update && apt-get install -y python3 caddy
mkdir -p /opt/cognitive_momentum /etc/consilium
cp -r mvp landing gen_invite.py verify_e2e.py /opt/cognitive_momentum/
if [ ! -f /etc/consilium/cm_secrets.json ]; then
  cp secrets.example.json /etc/consilium/cm_secrets.json
  chmod 600 /etc/consilium/cm_secrets.json
fi
chown -R www-data:www-data /opt/cognitive_momentum
cp deploy/cm.service /etc/systemd/system/
cp deploy/Caddyfile /etc/caddy/Caddyfile
systemctl daemon-reload
systemctl enable --now cm
systemctl restart caddy
echo "VPS_DEPLOY_OK"
