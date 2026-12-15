#!/usr/bin/env bash
REPO="network5gplus/sshplus-manager-ro"
GH_API="https://api.github.com/repos/${REPO}/contents"
FORCE_REMOTE="${1:-}"

gh_get() {
  local remote="$1" dest="$2"
  curl -fsSL --connect-timeout 2 --max-time 6 \
    -H "Accept: application/vnd.github.raw" \
    "${GH_API}/${remote}?ref=main" -o "$dest" 2>/dev/null || \
  curl -fsSL --connect-timeout 2 --max-time 6 \
    --resolve api.github.com:443:140.82.121.6 \
    -H "Accept: application/vnd.github.raw" \
    "${GH_API}/${remote}?ref=main" -o "$dest" 2>/dev/null
}

sync_subdir() {
  local dir="$1"
  [ -d "$dir" ] || return 0
  chmod +x "$dir"/* 2>/dev/null || true
  cp -f "$dir"/* /usr/bin/ 2>/dev/null || true
}

ensure_classic_backup() {
  mkdir -p /etc/SSHPlus /etc/SSHPlus/.tmp /etc/SSHPlus/sub_classic /etc/SSHPlus/sub_emerald /usr/lib /usr/bin
  [ -f /usr/lib/licence ] || printf 'by: network5G+\n' > /usr/lib/licence
  [ -f /etc/SSHPlus/.tmp/crazy ] || printf 'by: network5G+\n' > /etc/SSHPlus/.tmp/crazy
  [ -f /usr/bin/connections ] && sed -i 's/@CRAZY_VPN/network5G+/g' /usr/bin/connections

  # Daca serverul vine de pe un SSHPlus clasic, salveaza meniul curent ca menu.classic
  if [ -s /usr/bin/menu ] && ! grep -q 'count_online_users' /usr/bin/menu 2>/dev/null; then
    [ -s /etc/SSHPlus/menu.classic ] || cp -f /usr/bin/menu /etc/SSHPlus/menu.classic
  fi

  # Isi pastreaza mereu copia curenta in /usr/bin/updatescript
  if [ "$0" != "/usr/bin/updatescript" ] && [ -f "$0" ]; then
    cp -f "$0" /usr/bin/updatescript
    chmod +x /usr/bin/updatescript
  fi
}

ensure_classic_backup

clear
echo "=========================================="
echo "   ACTUALIZARE / SELECTARE EDITIE MENU"
echo "=========================================="
echo " [1] Versiunea Clasica"
echo " [2] Emerald Matrix"
echo " [3] Descarca ultima versiune de pe GitHub"
echo " [0] Inapoi la meniu"
echo "=========================================="
read -r -p "Alege editia > " ED

case "$ED" in
  1)
    if [ "$FORCE_REMOTE" = "update" ] || [ ! -s /etc/SSHPlus/menu.classic ]; then
      if gh_get "themes/classic-menu.sh" /tmp/menu.classic.new && bash -n /tmp/menu.classic.new 2>/dev/null; then
        mv -f /tmp/menu.classic.new /etc/SSHPlus/menu.classic
      else
        rm -f /tmp/menu.classic.new
      fi
      if gh_get "themes/sub-classic.tar.gz" /tmp/sub-classic.tar.gz && tar -tzf /tmp/sub-classic.tar.gz >/dev/null 2>&1; then
        tar -xzf /tmp/sub-classic.tar.gz -C /etc/SSHPlus 2>/dev/null
      fi
      rm -f /tmp/sub-classic.tar.gz
    fi
    if [ -s /etc/SSHPlus/menu.classic ] && bash -n /etc/SSHPlus/menu.classic 2>/dev/null; then
      cp -f /etc/SSHPlus/menu.classic /usr/bin/menu
      chmod +x /usr/bin/menu
      ln -sf /usr/bin/menu /usr/bin/h
      sync_subdir /etc/SSHPlus/sub_classic
      echo "classic" > /etc/SSHPlus/.edition
    fi
    exec /usr/bin/menu
    ;;
  2)
    if [ "$FORCE_REMOTE" = "update" ] || ! grep -q 'count_online_users' /etc/SSHPlus/menu.emerald 2>/dev/null; then
      if gh_get "themes/emerald-menu.sh" /tmp/menu.emerald.new && bash -n /tmp/menu.emerald.new 2>/dev/null; then
        mv -f /tmp/menu.emerald.new /etc/SSHPlus/menu.emerald
      else
        rm -f /tmp/menu.emerald.new
      fi
      if gh_get "themes/sub-emerald.tar.gz" /tmp/sub-emerald.tar.gz && tar -tzf /tmp/sub-emerald.tar.gz >/dev/null 2>&1; then
        tar -xzf /tmp/sub-emerald.tar.gz -C /etc/SSHPlus 2>/dev/null
      fi
      rm -f /tmp/sub-emerald.tar.gz
    fi
    if [ -s /etc/SSHPlus/menu.emerald ] && bash -n /etc/SSHPlus/menu.emerald 2>/dev/null; then
      cp -f /etc/SSHPlus/menu.emerald /usr/bin/menu
      chmod +x /usr/bin/menu
      ln -sf /usr/bin/menu /usr/bin/h
      sync_subdir /etc/SSHPlus/sub_emerald
      echo "emerald" > /etc/SSHPlus/.edition
    fi
    exec /usr/bin/menu
    ;;
  3)
    exec /usr/bin/updatescript update
    ;;
  *)
    [ -x /usr/bin/menu ] && exec /usr/bin/menu
    exit 0
    ;;
esac
