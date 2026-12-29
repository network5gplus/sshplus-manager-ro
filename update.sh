#!/usr/bin/env bash
set -u

REPO="network5gplus/sshplus-manager-ro"
BRANCH="main"
RAW_HOST="raw"".""githubusercontent"".""com"
API_HOST="api"".""github"".""com"
GH_HOST="github"".""com"
API_FALLBACK_IP="140.82.121.6"
MODE="${1:-}"
ROUTE_CACHE=""

show_bar() {
  local pct="$1"
  local filled=$(( pct * 28 / 100 ))
  local empty=$(( 28 - filled ))
  local b1 b2
  printf -v b1 '%*s' "$filled" ''
  printf -v b2 '%*s' "$empty" ''
  printf '\r\033[1;32m[%s%s]\033[0m \033[1;37m%3d%%\033[0m\033[K' "${b1// /█}" "${b2// /░}" "$pct"
}

pkg_hash() {
  sha256sum \
    /usr/bin/updatescript \
    /etc/SSHPlus/menu.classic \
    /etc/SSHPlus/menu.emerald \
    /etc/SSHPlus/theme.sh \
    /etc/SSHPlus/count_stats.sh \
    /usr/bin/menu \
    /usr/bin/connections \
    /usr/bin/v2raymanager \
    2>/dev/null | sha256sum | awk '{print $1}'
}

try_route() {
  local route="$1" remote="$2" dest="$3" ts="$4"
  case "$route" in
    raw)
      curl -fsSL --connect-timeout 3 --max-time 20 \
        "https://${RAW_HOST}/${REPO}/${BRANCH}/${remote}?v=${ts}" \
        -o "$dest" 2>/dev/null && [ -s "$dest" ]
      ;;
    api)
      curl -fsSL --connect-timeout 3 --max-time 20 \
        -H "Accept: application/vnd.github.raw" \
        "https://${API_HOST}/repos/${REPO}/contents/${remote}?ref=${BRANCH}&v=${ts}" \
        -o "$dest" 2>/dev/null && [ -s "$dest" ]
      ;;
    ip)
      curl -fsSL --connect-timeout 3 --max-time 20 \
        --resolve "${API_HOST}:443:${API_FALLBACK_IP}" \
        -H "Accept: application/vnd.github.raw" \
        "https://${API_HOST}/repos/${REPO}/contents/${remote}?ref=${BRANCH}&v=${ts}" \
        -o "$dest" 2>/dev/null && [ -s "$dest" ]
      ;;
  esac
}

gh_get() {
  local remote="$1" dest="$2" ts r
  ts="$(date +%s)"
  rm -f "$dest"

  if [ -n "$ROUTE_CACHE" ]; then
    try_route "$ROUTE_CACHE" "$remote" "$dest" "$ts" && return 0
  fi

  for r in ip raw api; do
    [ "$r" = "$ROUTE_CACHE" ] && continue
    if try_route "$r" "$remote" "$dest" "$ts"; then
      ROUTE_CACHE="$r"
      return 0
    fi
  done

  rm -f "$dest"
  return 1
}

install_bin() {
  local src="$1" dst="$2"
  sed -i 's/\r$//' "$src" 2>/dev/null || true
  install -m 755 "$src" "$dst"
}

sync_subdir() {
  local dir="$1" f base
  [ -d "$dir" ] || return 0
  for f in "$dir"/*; do
    [ -f "$f" ] || continue
    base="$(basename "$f")"
    case "$base" in
      *.bak*|*";") continue ;;
    esac
    install_bin "$f" "/usr/bin/${base}"
  done
}

ensure_xray() {
  [ -x /usr/local/bin/xray ] && return 0
  local arch xzip ver
  arch="$(uname -m)"
  case "$arch" in
    x86_64|amd64) xzip="Xray-linux-64.zip" ;;
    aarch64|arm64) xzip="Xray-linux-arm64-v8a.zip" ;;
    *) return 0 ;;
  esac
  rm -rf /tmp/xray_dl && mkdir -p /tmp/xray_dl /usr/local/bin /usr/local/share/xray
  ver="$(curl -fsSL --connect-timeout 5 --max-time 15 "https://${API_HOST}/repos/XTLS/Xray-core/releases/latest" 2>/dev/null | grep -m1 '"tag_name"' | cut -d'"' -f4)"
  ver="${ver:-v25.1.30}"
  if curl -fsSL --connect-timeout 10 --max-time 90 "https://${GH_HOST}/XTLS/Xray-core/releases/download/${ver}/${xzip}" -o /tmp/xray_dl/xray.zip 2>/dev/null; then
    python3 -m zipfile -e /tmp/xray_dl/xray.zip /tmp/xray_dl >/dev/null 2>&1 || true
    [ -f /tmp/xray_dl/xray ] && install -m 755 /tmp/xray_dl/xray /usr/local/bin/xray
    [ -f /tmp/xray_dl/geoip.dat ] && [ ! -f /usr/local/share/xray/geoip.dat ] && install -m 644 /tmp/xray_dl/geoip.dat /usr/local/share/xray/geoip.dat
    [ -f /tmp/xray_dl/geosite.dat ] && [ ! -f /usr/local/share/xray/geosite.dat ] && install -m 644 /tmp/xray_dl/geosite.dat /usr/local/share/xray/geosite.dat
  fi
  rm -rf /tmp/xray_dl
}

ensure_badvpn() {
  if [ ! -x /usr/local/bin/badvpn-udpgw ] && [ -x /usr/bin/badvpn-udpgw ]; then
    ln -sf /usr/bin/badvpn-udpgw /usr/local/bin/badvpn-udpgw
  fi
  if [ ! -x /usr/local/bin/badvpn-udpgw ]; then
    rm -rf /tmp/bv_inst && mkdir -p /tmp/bv_inst /usr/local/bin
    if command -v apt-get >/dev/null 2>&1; then
      DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 || true
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq cmake build-essential curl tar >/dev/null 2>&1 || true
    fi
    if curl -fsSL --connect-timeout 10 --max-time 90 "https://${GH_HOST}/ambrop72/badvpn/archive/refs/heads/master.tar.gz" -o /tmp/bv_inst/badvpn.tar.gz 2>/dev/null; then
      tar -xzf /tmp/bv_inst/badvpn.tar.gz -C /tmp/bv_inst >/dev/null 2>&1
      mkdir -p /tmp/bv_inst/build
      cmake -S /tmp/bv_inst/badvpn-master -B /tmp/bv_inst/build -DBUILD_NOTHING_BY_DEFAULT=1 -DBUILD_UDPGW=1 >/dev/null 2>&1
      cmake --build /tmp/bv_inst/build -j"$(nproc)" >/dev/null 2>&1
      [ -f /tmp/bv_inst/build/udpgw/badvpn-udpgw ] && install -m 755 /tmp/bv_inst/build/udpgw/badvpn-udpgw /usr/local/bin/badvpn-udpgw
    fi
    rm -rf /tmp/bv_inst
  fi

  if [ ! -f /etc/systemd/system/badvpn-udpgw.service ] && [ -x /usr/local/bin/badvpn-udpgw ]; then
    cat <<'UNIT' > /etc/systemd/system/badvpn-udpgw.service
[Unit]
Description=BadVPN 7300
After=network.target
[Service]
ExecStart=/usr/local/bin/badvpn-udpgw --listen-addr 127.0.0.1:7300 --max-clients 500
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
  fi
}

mkdir -p /etc/SSHPlus /etc/SSHPlus/.tmp /etc/SSHPlus/sub_classic /etc/SSHPlus/sub_emerald /usr/lib /usr/bin /usr/local/bin

BEFORE_HASH="$(pkg_hash)"
DL_OK=0

if [ -s /usr/bin/menu ] && ! grep -q 'count_online_users' /usr/bin/menu 2>/dev/null; then
  [ -s /etc/SSHPlus/menu.classic ] || cp -f /usr/bin/menu /etc/SSHPlus/menu.classic
fi

show_bar 5

tmp_upd="/tmp/sshplus_updatescript.$$"
if gh_get "updatescript" "$tmp_upd" && bash -n "$tmp_upd" 2>/dev/null; then
  install_bin "$tmp_upd" /usr/bin/updatescript
  DL_OK=$((DL_OK + 1))
fi
rm -f "$tmp_upd"
show_bar 20

tmp_cm="/tmp/sshplus_classic_menu.$$"
if gh_get "themes/classic-menu.sh" "$tmp_cm" && bash -n "$tmp_cm" 2>/dev/null; then
  install_bin "$tmp_cm" /etc/SSHPlus/menu.classic
  DL_OK=$((DL_OK + 1))
fi
rm -f "$tmp_cm"
show_bar 35

tmp_em="/tmp/sshplus_emerald_menu.$$"
if gh_get "themes/emerald-menu.sh" "$tmp_em" && bash -n "$tmp_em" 2>/dev/null; then
  install_bin "$tmp_em" /etc/SSHPlus/menu.emerald
  DL_OK=$((DL_OK + 1))
fi
rm -f "$tmp_em"
show_bar 50

tmp_sc="/tmp/sshplus_sub_classic.$$.tar.gz"
if gh_get "themes/sub-classic.tar.gz" "$tmp_sc" && tar -tzf "$tmp_sc" >/dev/null 2>&1; then
  rm -rf /etc/SSHPlus/sub_classic/*
  tar -xzf "$tmp_sc" -C /etc/SSHPlus >/dev/null 2>&1
  DL_OK=$((DL_OK + 1))
fi
rm -f "$tmp_sc"
show_bar 65

tmp_se="/tmp/sshplus_sub_emerald.$$.tar.gz"
if gh_get "themes/sub-emerald.tar.gz" "$tmp_se" && tar -tzf "$tmp_se" >/dev/null 2>&1; then
  rm -rf /etc/SSHPlus/sub_emerald/*
  tar -xzf "$tmp_se" -C /etc/SSHPlus >/dev/null 2>&1
  DL_OK=$((DL_OK + 1))
fi
rm -f "$tmp_se"
show_bar 80

tmp_ea="/tmp/sshplus_emerald_assets.$$.tar.gz"
if gh_get "themes/emerald-assets.tar.gz" "$tmp_ea" && tar -tzf "$tmp_ea" >/dev/null 2>&1; then
  tar -xzf "$tmp_ea" -C /etc/SSHPlus >/dev/null 2>&1
  chmod +x /etc/SSHPlus/emerald_wrap.sh 2>/dev/null || true
  DL_OK=$((DL_OK + 1))
fi
rm -f "$tmp_ea"
show_bar 92

ACTIVE_THEME="emerald"
if [ "$MODE" = "classic" ] || [ "$MODE" = "emerald" ]; then
  ACTIVE_THEME="$MODE"
elif [ -f /etc/SSHPlus/.active_theme ]; then
  ACTIVE_THEME="$(cat /etc/SSHPlus/.active_theme 2>/dev/null || echo emerald)"
fi

if [ "$ACTIVE_THEME" = "classic" ] && [ -s /etc/SSHPlus/menu.classic ]; then
  echo "classic" > /etc/SSHPlus/.active_theme
  install_bin /etc/SSHPlus/menu.classic /usr/bin/menu
  sync_subdir /etc/SSHPlus/sub_classic
elif [ -s /etc/SSHPlus/menu.emerald ]; then
  echo "emerald" > /etc/SSHPlus/.active_theme
  install_bin /etc/SSHPlus/menu.emerald /usr/bin/menu
  sync_subdir /etc/SSHPlus/sub_emerald
fi

cp -f /usr/bin/updatescript /etc/SSHPlus/sub_classic/updatescript 2>/dev/null || true
cp -f /usr/bin/updatescript /etc/SSHPlus/sub_emerald/updatescript 2>/dev/null || true

[ -f /usr/bin/connections ] && sed -i 's/@CRAZY_VPN/network5G+/g' /usr/bin/connections
if [ -f /usr/lib/licence ]; then
  sed -i 's/@CRAZY_VPN/network5G+/g' /usr/lib/licence
else
  printf 'by: network5G+\n' > /usr/lib/licence
fi
ln -sf /usr/bin/menu /usr/bin/h
chmod +x /usr/bin/menu /usr/bin/updatescript 2>/dev/null || true

ensure_xray >/dev/null 2>&1
ensure_badvpn >/dev/null 2>&1
systemctl daemon-reload >/dev/null 2>&1 || true

show_bar 100
printf '\n'

SYS_CHANGED=0
GUARD_PATH="/usr/local/sbin/dns-safety-guard.sh"
GUARD_TMP="$(mktemp)"
cat << 'EOF_GUARD' > "$GUARD_TMP"
#!/usr/bin/env bash
while iptables -t nat -D OUTPUT -p udp --dport 53 -j REDIRECT --to-ports 5353 2>/dev/null; do :; done
while iptables -t nat -D OUTPUT -p tcp --dport 53 -j REDIRECT --to-ports 5353 2>/dev/null; do :; done
EOF_GUARD
if [ ! -f "$GUARD_PATH" ] || ! cmp -s "$GUARD_TMP" "$GUARD_PATH"; then
  install -m 755 "$GUARD_TMP" "$GUARD_PATH"
  SYS_CHANGED=1
fi
rm -f "$GUARD_TMP"
"$GUARD_PATH"
(crontab -l 2>/dev/null | grep -v "dns-safety-guard.sh"; echo "@reboot /usr/local/sbin/dns-safety-guard.sh") | crontab -

if [ -f /usr/local/etc/xray/config.json ]; then
  if python3 - << 'EOF_XRAY'
import json, sys

p = "/usr/local/etc/xray/config.json"
with open(p, "r", encoding="utf-8") as f:
    cfg = json.load(f)
before = json.dumps(cfg, sort_keys=True)

cfg.setdefault("log", {})["loglevel"] = "warning"
for ob in cfg.get("outbounds", []):
    if ob.get("protocol") == "freedom":
        ob.setdefault("settings", {})["domainStrategy"] = "UseIPv4"
for ib in cfg.get("inbounds", []):
    ss = ib.get("streamSettings")
    if not isinstance(ss, dict):
        continue
    if ss.get("network") == "ws":
        ws = ss.setdefault("wsSettings", {})
        ws["maxEarlyData"] = 2048
        ws["earlyDataHeaderName"] = "Sec-WebSocket-Protocol"
    sockopt = ss.setdefault("sockopt", {})
    sockopt["tcpKeepAliveInterval"] = 15
    sockopt.pop("tcpFastOpen", None)

after = json.dumps(cfg, sort_keys=True)
if before != after:
    with open(p, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    sys.exit(10)
sys.exit(0)
EOF_XRAY
  then
    :
  elif [ "$?" -eq 10 ]; then
    SYS_CHANGED=1
    if xray run -test -config /usr/local/etc/xray/config.json >/dev/null 2>&1; then
      systemctl restart xray
    fi
  fi
fi


# --- SSHPLUS_SPEED_TUNING ---
if python3 - << 'EOF_SPEED'
import os, sys

changed = False

ws_path = "/etc/SSHPlus/wsproxy.py"
if os.path.isfile(ws_path):
    s = open(ws_path, "r", encoding="utf-8", errors="ignore").read()
    orig = s
    s = s.replace("BUFLEN, TIMEOUT = '0.0.0.0', 80, 16384, 1800", "BUFLEN, TIMEOUT = '0.0.0.0', 80, 131072, 1800")
    s = s.replace("s.listen(100)", "s.listen(4096)")
    if "TCP_NODELAY" not in s and "self.c.settimeout(None)" in s:
        s = s.replace(
            "self.c.settimeout(None)",
            "self.c.settimeout(None)\n            for _s in (self.c,):\n                try:\n                    _s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)\n                    _s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)\n                    _s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)\n                except Exception: pass",
            1
        )
    if s != orig:
        open(ws_path, "w", encoding="utf-8").write(s)
        changed = True

disp_path = "/etc/SSHPlus/dispatcher.py"
if os.path.isfile(disp_path):
    s = open(disp_path, "r", encoding="utf-8", errors="ignore").read()
    orig = s
    s = s.replace("d = s.recv(65536)", "d = s.recv(131072)")
    s = s.replace("s.listen(200)", "s.listen(4096)")
    if "TCP_NODELAY" not in s and "b.settimeout(None); c.settimeout(None)" in s:
        s = s.replace(
            "b.settimeout(None); c.settimeout(None)",
            "b.settimeout(None); c.settimeout(None)\n        for _s in (c, b):\n            try:\n                _s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)\n                _s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)\n                _s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)\n            except Exception: pass",
            1
        )
    if s != orig:
        open(disp_path, "w", encoding="utf-8").write(s)
        changed = True

st_path = "/etc/stunnel/stunnel.conf"
if os.path.isfile(st_path):
    s = open(st_path, "r", encoding="utf-8", errors="ignore").read()
    if "TCP_NODELAY" not in s and "client = no" in s:
        s = s.replace("client = no", "client = no\nsocket = l:TCP_NODELAY=1\nsocket = r:TCP_NODELAY=1", 1)
        open(st_path, "w", encoding="utf-8").write(s)
        changed = True

sys.exit(10 if changed else 0)
EOF_SPEED
then
  :
elif [ "$?" -eq 10 ]; then
  SYS_CHANGED=1
  nohup bash -c '
    sleep 1
    systemctl restart ws-proxy-80 2>/dev/null || { pkill -f "/etc/SSHPlus/wsproxy.py" 2>/dev/null || true; nohup /usr/bin/python3 /etc/SSHPlus/wsproxy.py -b 0.0.0.0 -p 80 >/dev/null 2>&1 & }
    systemctl restart ws-dispatcher 2>/dev/null || { pkill -f "/etc/SSHPlus/dispatcher.py" 2>/dev/null || true; nohup /usr/bin/python3 /etc/SSHPlus/dispatcher.py >/dev/null 2>&1 & }
    systemctl restart stunnel4 2>/dev/null || service stunnel4 restart 2>/dev/null || true
  ' >/dev/null 2>&1 &
fi
# --- END_SSHPLUS_SPEED_TUNING ---

AFTER_HASH="$(pkg_hash)"
if [ "$DL_OK" -eq 0 ]; then
  echo "EROARE" > /tmp/.sshplus_upd_status
elif [ "$BEFORE_HASH" != "$AFTER_HASH" ] || [ "$SYS_CHANGED" -eq 1 ]; then
  echo "UPDATED" > /tmp/.sshplus_upd_status
else
  echo "UPTODATE" > /tmp/.sshplus_upd_status
fi

if [ "${SSHPLUS_NO_EXEC:-0}" != "1" ]; then
  case "$(cat /tmp/.sshplus_upd_status 2>/dev/null)" in
    UPDATED)  printf '\033[1;32m● Actualizare noua instalata!\033[0m\n' ;;
    UPTODATE) printf '\033[1;36m● Scriptul este deja la zi.\033[0m\n' ;;
    *)        printf '\033[1;31m● Eroare la conectarea cu GitHub.\033[0m\n' ;;
  esac
  if [ -t 0 ] && [ -x /usr/bin/menu ]; then
    sleep 1
    exec /usr/bin/menu
  fi
fi

# --- SSHPLUS_DNS_SAFETY ---
while iptables -t nat -C OUTPUT -p udp -m udp --dport 53 -m owner ! --uid-owner 65534 -j REDIRECT --to-ports 5353 2>/dev/null; do
  iptables -t nat -D OUTPUT -p udp -m udp --dport 53 -m owner ! --uid-owner 65534 -j REDIRECT --to-ports 5353 || true
done
while iptables -t nat -C OUTPUT -p tcp -m tcp --dport 53 -m owner ! --uid-owner 65534 -j REDIRECT --to-ports 5353 2>/dev/null; do
  iptables -t nat -D OUTPUT -p tcp -m tcp --dport 53 -m owner ! --uid-owner 65534 -j REDIRECT --to-ports 5353 || true
done
for _fw in /etc/iptables/rules.v4 /etc/nftables.conf /etc/SSHPlus/adblock_proxy.py; do
  [ -f "$_fw" ] && sed -i '/to-ports 5353\|redirect to :5353/d' "$_fw" 2>/dev/null || true
done
systemctl reset-failed stunnel4 2>/dev/null || true
if [ -f /etc/systemd/system/sshplus-adblock.service ] && ! grep -q "^User=nobody" /etc/systemd/system/sshplus-adblock.service; then
  sed -i "/^\[Service\]/a User=nobody\nGroup=nogroup" /etc/systemd/system/sshplus-adblock.service
  systemctl daemon-reload 2>/dev/null || true
fi
systemctl unmask sshplus-adblock.service 2>/dev/null || true
systemctl enable --now sshplus-adblock.service 2>/dev/null || true
# --- END_SSHPLUS_DNS_SAFETY ---

# --- Sync network5G+ Universal Panel ---
# --- FIX_CORRUPT_DOMAIN ---
if [ -f /opt/network5g-panel/domain.txt ] && grep -qi "<html|302|found" /opt/network5g-panel/domain.txt; then
  curl -4 -fsSL https://api.ipify.org > /opt/network5g-panel/domain.txt 2>/dev/null || hostname -I | awk "{print $1}" > /opt/network5g-panel/domain.txt
fi
# --- BACKUP_N5G_DATA ---
mkdir -p /root/n5g_backups
cp -a /opt/network5g-panel/*.db /opt/network5g-panel/*.json /opt/network5g-panel/domain.txt /opt/network5g-panel/.admin /root/n5g_backups/ 2>/dev/null || true
N5G_RAW="${N5G_REPO:-https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/network5g-panel}"
apt-get install -y -qq python3-pil >/dev/null 2>&1 || true
mkdir -p /opt/network5g-panel /opt/network5g-panel/static /opt/network5g-panel/logos
if true; then
  for f in panel.py universal_routes.py client_routes.py auto_scan.py profile_schema.py index.html universal.html menu_n5g.sh install-n5g.sh apply_n5g_patch.py patch_ip_ssl.py patch_sshmonitor.py patch_emerald_ui.py patch_v2ray_ui.py; do
    if curl -fsSL "$N5G_RAW/$f" -o "/tmp/n5g_$f"; then
      cmp -s "/tmp/n5g_$f" "/opt/network5g-panel/$f" || { mv "/tmp/n5g_$f" "/opt/network5g-panel/$f" && echo UPDATED > /tmp/.sshplus_upd_status; }
      rm -f "/tmp/n5g_$f"
    fi
  done
  chmod +x /opt/network5g-panel/*.sh
  /opt/network5g-panel/venv/bin/pip install -q python-multipart pillow >/dev/null 2>&1 || true
  [ -x /opt/network5g-panel/venv/bin/uvicorn ] || bash /opt/network5g-panel/install-n5g.sh >/dev/null 2>&1 || true
  for sv in /bin/serversettings /usr/bin/serversettings /etc/SSHPlus/sub_emerald/serversettings /etc/SSHPlus/sub_classic/serversettings; do
    [ -f "$sv" ] || continue
    grep -q "PANOU WEB NETWORK5G" "$sv" || sed -i '/_srv_opt "07"/a\        _srv_opt "08" "PANOU WEB NETWORK5G+"' "$sv"
    grep -q "menu_n5g.sh" "$sv" || sed -i '/07|7)/a\                08|8) /opt/network5g-panel/menu_n5g.sh ;;' "$sv"
  done
  # --- NETWORK5G_FAST_TUNING ---
  mkdir -p /etc/systemd/system/network5g-panel.service.d
  printf "[Service]\nLimitNOFILE=1048576\nLimitNPROC=65535\n" > /etc/systemd/system/network5g-panel.service.d/limits.conf
  if [ -f /etc/systemd/system/badvpn-udpgw.service ]; then
    mkdir -p /etc/systemd/system/badvpn-udpgw.service.d
    printf "[Service]\nExecStart=\nExecStart=/usr/local/bin/badvpn-udpgw --listen-addr 127.0.0.1:7300 --max-clients 1000 --max-connections-for-client 256\n" > /etc/systemd/system/badvpn-udpgw.service.d/override.conf
  fi
  mkdir -p /etc/ssh/sshd_config.d
  printf "MaxStartups 1000:30:2000\nMaxSessions 1000\nTCPKeepAlive yes\nClientAliveInterval 30\nClientAliveCountMax 4\nUseDNS no\n" > /etc/ssh/sshd_config.d/99-network5g-fast.conf
  systemctl daemon-reload 2>/dev/null || true
  systemctl reload sshd 2>/dev/null || systemctl reload ssh 2>/dev/null || true
  systemctl is-active --quiet badvpn-udpgw && systemctl restart badvpn-udpgw 2>/dev/null || true
  # --- END_NETWORK5G_FAST_TUNING ---
  [ -f /opt/network5g-panel/apply_n5g_patch.py ] && python3 /opt/network5g-panel/apply_n5g_patch.py && [ -f /opt/network5g-panel/patch_ip_ssl.py ] && python3 /opt/network5g-panel/patch_ip_ssl.py && [ -f /opt/network5g-panel/patch_sshmonitor.py ] && python3 /opt/network5g-panel/patch_sshmonitor.py && [ -f /opt/network5g-panel/patch_emerald_ui.py ] && python3 /opt/network5g-panel/patch_emerald_ui.py && [ -f /opt/network5g-panel/patch_v2ray_ui.py ] && python3 /opt/network5g-panel/patch_v2ray_ui.py patch_v2ray_ui.py patch_emerald_ui.py patch_v2ray_ui.py patch_sshmonitor.py patch_emerald_ui.py patch_v2ray_ui.py patch_ip_ssl.py patch_sshmonitor.py patch_emerald_ui.py patch_v2ray_ui.py || true
  systemctl restart network5g-panel || true
fi
[ -s /tmp/.sshplus_upd_status ] || echo UPTODATE > /tmp/.sshplus_upd_status
