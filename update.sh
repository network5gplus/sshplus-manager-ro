#!/usr/bin/env bash
set -u

REPO="network5gplus/sshplus-manager-ro"
BRANCH="main"
RAW_HOST="raw"".""githubusercontent"".""com"
API_HOST="api"".""github"".""com"
GH_HOST="github"".""com"
API_FALLBACK_IP="140.82.121.6"
MODE="${1:-}"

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

ensure_base_pkgs() {
  local need=""
  command -v curl >/dev/null 2>&1 || need="${need} curl"
  command -v tar >/dev/null 2>&1 || need="${need} tar"
  command -v python3 >/dev/null 2>&1 || need="${need} python3"
  [ -f /etc/ssl/certs/ca-certificates.crt ] || need="${need} ca-certificates"
  if [ -n "$need" ] && command -v apt-get >/dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 || true
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq $need >/dev/null 2>&1 || true
  fi
}

gh_get() {
  local remote="$1" dest="$2" ts
  ts="$(date +%s)"
  rm -f "$dest"

  curl -fsSL --connect-timeout 5 --max-time 25 "https://${RAW_HOST}/${REPO}/${BRANCH}/${remote}?v=${ts}" -o "$dest" 2>/dev/null && [ -s "$dest" ] && return 0
  curl -fsSL --connect-timeout 5 --max-time 25 -H "Accept: application/vnd.github.raw" "https://${API_HOST}/repos/${REPO}/contents/${remote}?ref=${BRANCH}&v=${ts}" -o "$dest" 2>/dev/null && [ -s "$dest" ] && return 0
  curl -fsSL --connect-timeout 5 --max-time 25 --resolve "${API_HOST}:443:${API_FALLBACK_IP}" -H "Accept: application/vnd.github.raw" "https://${API_HOST}/repos/${REPO}/contents/${remote}?ref=${BRANCH}&v=${ts}" -o "$dest" && [ -s "$dest" ] && return 0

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
  ver="$(curl -fsSL --connect-timeout 10 --max-time 25 "https://${API_HOST}/repos/XTLS/Xray-core/releases/latest" 2>/dev/null | grep -m1 '"tag_name"' | cut -d'"' -f4)"
  ver="${ver:-v25.1.30}"
  if curl -fSL --connect-timeout 15 --max-time 120 "https://${GH_HOST}/XTLS/Xray-core/releases/download/${ver}/${xzip}" -o /tmp/xray_dl/xray.zip 2>/dev/null; then
    python3 -m zipfile -e /tmp/xray_dl/xray.zip /tmp/xray_dl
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
    echo ">>> Se compileaza badvpn-udpgw (poate dura 1-2 minute prima data)..."
    rm -rf /tmp/bv_inst && mkdir -p /tmp/bv_inst /usr/local/bin
    if command -v apt-get >/dev/null 2>&1; then
      DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 || true
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq cmake build-essential curl tar >/dev/null 2>&1 || true
    fi
    if curl -fSL --connect-timeout 15 --max-time 120 "https://${GH_HOST}/ambrop72/badvpn/archive/refs/heads/master.tar.gz" -o /tmp/bv_inst/badvpn.tar.gz 2>/dev/null; then
      tar -xzf /tmp/bv_inst/badvpn.tar.gz -C /tmp/bv_inst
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

ensure_base_pkgs
mkdir -p /etc/SSHPlus /etc/SSHPlus/.tmp /etc/SSHPlus/sub_classic /etc/SSHPlus/sub_emerald /usr/lib /usr/bin /usr/local/bin

BEFORE_HASH="$(pkg_hash)"
DL_OK=0
DL_FAIL=0

if [ -s /usr/bin/menu ] && ! grep -q 'count_online_users' /usr/bin/menu 2>/dev/null; then
  [ -s /etc/SSHPlus/menu.classic ] || cp -f /usr/bin/menu /etc/SSHPlus/menu.classic
fi

echo ">>> Se verifica / actualizeaza SSHPlus (${REPO}@${BRANCH})..."

tmp_upd="/tmp/sshplus_updatescript.$$"
if gh_get "updatescript" "$tmp_upd" && bash -n "$tmp_upd" 2>/dev/null; then
  install_bin "$tmp_upd" /usr/bin/updatescript
  DL_OK=$((DL_OK + 1))
else
  DL_FAIL=$((DL_FAIL + 1))
fi
rm -f "$tmp_upd"

tmp_cm="/tmp/sshplus_classic_menu.$$"
if gh_get "themes/classic-menu.sh" "$tmp_cm" && bash -n "$tmp_cm" 2>/dev/null; then
  install_bin "$tmp_cm" /etc/SSHPlus/menu.classic
  DL_OK=$((DL_OK + 1))
else
  DL_FAIL=$((DL_FAIL + 1))
fi
rm -f "$tmp_cm"

tmp_em="/tmp/sshplus_emerald_menu.$$"
if gh_get "themes/emerald-menu.sh" "$tmp_em" && bash -n "$tmp_em" 2>/dev/null; then
  install_bin "$tmp_em" /etc/SSHPlus/menu.emerald
  DL_OK=$((DL_OK + 1))
else
  DL_FAIL=$((DL_FAIL + 1))
fi
rm -f "$tmp_em"

tmp_sc="/tmp/sshplus_sub_classic.$$.tar.gz"
if gh_get "themes/sub-classic.tar.gz" "$tmp_sc" && tar -tzf "$tmp_sc" >/dev/null 2>&1; then
  rm -rf /etc/SSHPlus/sub_classic/*
  tar -xzf "$tmp_sc" -C /etc/SSHPlus
  DL_OK=$((DL_OK + 1))
else
  DL_FAIL=$((DL_FAIL + 1))
fi
rm -f "$tmp_sc"

tmp_se="/tmp/sshplus_sub_emerald.$$.tar.gz"
if gh_get "themes/sub-emerald.tar.gz" "$tmp_se" && tar -tzf "$tmp_se" >/dev/null 2>&1; then
  rm -rf /etc/SSHPlus/sub_emerald/*
  tar -xzf "$tmp_se" -C /etc/SSHPlus
  DL_OK=$((DL_OK + 1))
else
  DL_FAIL=$((DL_FAIL + 1))
fi
rm -f "$tmp_se"

tmp_ea="/tmp/sshplus_emerald_assets.$$.tar.gz"
if gh_get "themes/emerald-assets.tar.gz" "$tmp_ea" && tar -tzf "$tmp_ea" >/dev/null 2>&1; then
  tar -xzf "$tmp_ea" -C /etc/SSHPlus
  chmod +x /etc/SSHPlus/emerald_wrap.sh 2>/dev/null || true
  DL_OK=$((DL_OK + 1))
else
  DL_FAIL=$((DL_FAIL + 1))
fi
rm -f "$tmp_ea"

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

# Aliniaza si eventuale copii de updatescript din sub_classic/sub_emerald (indiferent de limba anterioara)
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

ensure_xray
ensure_badvpn
systemctl daemon-reload 2>/dev/null || true

AFTER_HASH="$(pkg_hash)"
if [ "$DL_OK" -eq 0 ]; then
  echo "EROARE" > /tmp/.sshplus_upd_status
  echo ">>> EROARE: Nu s-a putut contacta GitHub (verificati conexiunea)."
elif [ "$BEFORE_HASH" != "$AFTER_HASH" ]; then
  echo "UPDATED" > /tmp/.sshplus_upd_status
  echo ">>> ACTUALIZARE NOUA INSTALATA (${DL_OK} pachete verificate; userii SSH si config.json neatinse)."
else
  echo "UPTODATE" > /tmp/.sshplus_upd_status
  echo ">>> SCRIPTUL ESTE DEJA LA ZI (${DL_OK} pachete verificate; nicio modificare noua pe GitHub)."
fi

if [ -t 0 ] && [ -x /usr/bin/menu ] && [ "${SSHPLUS_NO_EXEC:-0}" != "1" ]; then
  exec /usr/bin/menu
fi
