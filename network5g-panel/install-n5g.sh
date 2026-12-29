#!/usr/bin/env bash
set -e
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DST="/opt/network5g-panel"
mkdir -p "$DST/logos" "$DST/ssl"
[ "$SRC" != "$DST" ] && cp -f "$SRC/panel.py" "$SRC/index.html" "$SRC/menu_n5g.sh" "$DST/"
chmod +x "$DST/menu_n5g.sh"
DOM="$( [ -s "$DST/domain.txt" ] && tr -d "[:space:]" < "$DST/domain.txt" || true )"
for d in ${DOM:+"/etc/letsencrypt/live/$DOM"} /etc/letsencrypt/live/*; do
  if [ -s "$d/fullchain.pem" ] && [ -s "$d/privkey.pem" ]; then
    cp -fL "$d/fullchain.pem" "$DST/ssl/origin.crt"
    cp -fL "$d/privkey.pem" "$DST/ssl/origin.key"
    chmod 600 "$DST/ssl/origin.key"
    break
  fi
done
if [ ! -s "$DST/ssl/origin.crt" ] || [ ! -s "$DST/ssl/origin.key" ]; then
  openssl req -x509 -nodes -newkey rsa:2048 -days 3650 \
    -subj "/CN=network5g-panel" \
    -keyout "$DST/ssl/origin.key" -out "$DST/ssl/origin.crt" >/dev/null 2>&1
  chmod 600 "$DST/ssl/origin.key"
fi
PY="$(command -v python3)"
if [ ! -x "$DST/venv/bin/uvicorn" ]; then python-multipart pillow
  rm -rf "$DST/venv"
  "$PY" -m venv "$DST/venv" || { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv && "$PY" -m venv "$DST/venv"; }
  "$PY" -c 'import sys; exit(0 if sys.version_info >= (3, 8) else 1)' \
    && "$DST/venv/bin/pip" install --prefer-binary fastapi uvicorn httpx \ python-multipart pillow
    || "$DST/venv/bin/pip" install --prefer-binary "fastapi<0.84" "uvicorn<0.17" "httpx<0.23" python-multipart pillow
fi
printf '[Unit]\nDescription=Panou network5G+\nAfter=network.target\n[Service]\nWorkingDirectory=/opt/network5g-panel\nEnvironment=N5G_ADMIN_USER=root\nEnvironment=N5G_ADMIN_PASS=root\nExecStart=/opt/network5g-panel/venv/bin/uvicorn panel:app --host 0.0.0.0 --port 2096 --ssl-keyfile /opt/network5g-panel/ssl/origin.key --ssl-certfile /opt/network5g-panel/ssl/origin.crt\nRestart=always\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/network5g-panel.service python-multipart pillow
systemctl daemon-reload && systemctl enable network5g-panel >/dev/null 2>&1 || true
iptables -C INPUT -p tcp --dport 2096 -j ACCEPT 2>/dev/null || iptables -I INPUT 1 -p tcp --dport 2096 -j ACCEPT
command -v ufw >/dev/null && ufw allow 2096/tcp >/dev/null 2>&1 || true
command -v netfilter-persistent >/dev/null && netfilter-persistent save >/dev/null 2>&1 || true
systemctl reset-failed network5g-panel 2>/dev/null || true
systemctl restart network5g-panel

[ -f /opt/network5g-panel/apply_n5g_patch.py ] && python3 /opt/network5g-panel/apply_n5g_patch.py || true
[ -f /opt/network5g-panel/patch_ip_ssl.py ] && python3 /opt/network5g-panel/patch_ip_ssl.py || true
[ -f /opt/network5g-panel/patch_sshmonitor.py ] && python3 /opt/network5g-panel/patch_sshmonitor.py && [ -f /opt/network5g-panel/patch_emerald_ui.py ] && python3 /opt/network5g-panel/patch_emerald_ui.py && [ -f /opt/network5g-panel/patch_v2ray_ui.py ] && python3 /opt/network5g-panel/patch_v2ray_ui.py patch_v2ray_ui.py patch_emerald_ui.py patch_v2ray_ui.py || true
systemctl restart network5g-panel 2>/dev/null || true
