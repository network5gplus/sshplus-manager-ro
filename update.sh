#!/usr/bin/env bash
set -u

REPO="network5gplus/sshplus-manager-ro"
BRANCH="main"
RAW_HOST="raw"".""githubusercontent"".""com"
API_HOST="api"".""github"".""com"
API_FALLBACK_IP="140.82.121.6"
MODE="${1:-}"

gh_get() {
  local remote="$1" dest="$2"
  local ts
  ts="$(date +%s)"

  rm -f "$dest"

  curl -fSL --connect-timeout 10 --max-time 60 \
    "https://${RAW_HOST}/${REPO}/${BRANCH}/${remote}?v=${ts}" \
    -o "$dest" 2>/dev/null && [ -s "$dest" ] && return 0

  curl -fSL --connect-timeout 10 --max-time 60 \
    -H "Accept: application/vnd.github.raw" \
    "https://${API_HOST}/repos/${REPO}/contents/${remote}?ref=${BRANCH}&v=${ts}" \
    -o "$dest" 2>/dev/null && [ -s "$dest" ] && return 0

  curl -fSL --connect-timeout 10 --max-time 60 \
    --resolve "${API_HOST}:443:${API_FALLBACK_IP}" \
    -H "Accept: application/vnd.github.raw" \
    "https://${API_HOST}/repos/${REPO}/contents/${remote}?ref=${BRANCH}&v=${ts}" \
    -o "$dest" && [ -s "$dest" ] && return 0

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

mkdir -p /etc/SSHPlus /etc/SSHPlus/.tmp /etc/SSHPlus/sub_classic /etc/SSHPlus/sub_emerald /usr/lib /usr/bin

if [ -s /usr/bin/menu ] && ! grep -q 'count_online_users' /usr/bin/menu 2>/dev/null; then
  [ -s /etc/SSHPlus/menu.classic ] || cp -f /usr/bin/menu /etc/SSHPlus/menu.classic
fi

echo ">>> Se descarca fisierele de pe ${REPO} (${BRANCH})..."

tmp_upd="/tmp/sshplus_updatescript.$$"
if gh_get "updatescript" "$tmp_upd" && bash -n "$tmp_upd" 2>/dev/null; then
  install_bin "$tmp_upd" /usr/bin/updatescript
fi
rm -f "$tmp_upd"

tmp_cm="/tmp/sshplus_classic_menu.$$"
if gh_get "themes/classic-menu.sh" "$tmp_cm" && bash -n "$tmp_cm" 2>/dev/null; then
  install_bin "$tmp_cm" /etc/SSHPlus/menu.classic
fi
rm -f "$tmp_cm"

tmp_em="/tmp/sshplus_emerald_menu.$$"
if gh_get "themes/emerald-menu.sh" "$tmp_em" && bash -n "$tmp_em" 2>/dev/null; then
  install_bin "$tmp_em" /etc/SSHPlus/menu.emerald
fi
rm -f "$tmp_em"

tmp_sc="/tmp/sshplus_sub_classic.$$.tar.gz"
if gh_get "themes/sub-classic.tar.gz" "$tmp_sc" && tar -tzf "$tmp_sc" >/dev/null 2>&1; then
  rm -rf /etc/SSHPlus/sub_classic/*
  tar -xzf "$tmp_sc" -C /etc/SSHPlus
fi
rm -f "$tmp_sc"

tmp_se="/tmp/sshplus_sub_emerald.$$.tar.gz"
if gh_get "themes/sub-emerald.tar.gz" "$tmp_se" && tar -tzf "$tmp_se" >/dev/null 2>&1; then
  rm -rf /etc/SSHPlus/sub_emerald/*
  tar -xzf "$tmp_se" -C /etc/SSHPlus
fi
rm -f "$tmp_se"

ACTIVE_THEME="emerald"
if [ "$MODE" = "classic" ]; then
  ACTIVE_THEME="classic"
elif [ "$MODE" = "emerald" ]; then
  ACTIVE_THEME="emerald"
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

[ -f /usr/bin/connections ] && sed -i 's/@CRAZY_VPN/network5G+/g' /usr/bin/connections
ln -sf /usr/bin/menu /usr/bin/h
chmod +x /usr/bin/menu /usr/bin/updatescript 2>/dev/null || true

echo ">>> Actualizare finalizata (userii SSH si config.json nu au fost atinsi)."
if [ -t 0 ] && [ -x /usr/bin/menu ] && [ "${SSHPLUS_NO_EXEC:-0}" != "1" ]; then
  exec /usr/bin/menu
fi
