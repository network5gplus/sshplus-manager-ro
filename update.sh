#!/usr/bin/env bash
GH_API="https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents"

gh_get() {
  local remote="$1" dest="$2"
  curl -fsSL -H "Accept: application/vnd.github.raw" \
    "${GH_API}/${remote}?ref=main" -o "$dest" 2>/dev/null || \
  curl -fsSL --resolve api.github.com:443:140.82.121.6 \
    -H "Accept: application/vnd.github.raw" \
    "${GH_API}/${remote}?ref=main" -o "$dest" 2>/dev/null
}

ensure_base() {
  mkdir -p /etc/SSHPlus /etc/SSHPlus/.tmp /etc/SSHPlus/sub_classic /etc/SSHPlus/sub_emerald /usr/lib /usr/bin
  printf 'by: network5G+\n' > /usr/lib/licence
  printf 'by: network5G+\n' > /etc/SSHPlus/.tmp/crazy
  if [ -f /usr/bin/connections ]; then
    sed -i 's/@CRAZY_VPN/network5G+/g' /usr/bin/connections
  fi
  # Salveaza meniul existent al serverului (orice limba/versiune) ca fallback clasic
  if [ -f /usr/bin/menu ] && [ ! -f /etc/SSHPlus/menu.classic ]; then
    cp -f /usr/bin/menu /etc/SSHPlus/menu.classic
  fi
  # Isi pastreaza copia actualizata in /usr/bin/updatescript
  if [ "$0" != "/usr/bin/updatescript" ] && [ -f "$0" ]; then
    cp -f "$0" /usr/bin/updatescript
    chmod +x /usr/bin/updatescript
  fi
}

sync_subdir() {
  local dir="$1" f name
  [ -d "$dir" ] || return 0
  for f in "$dir"/*; do
    [ -f "$f" ] || continue
    name="$(basename "$f")"
    chmod +x "$f"
    cp -f "$f" "/usr/bin/${name}"
    chmod +x "/usr/bin/${name}"
  done
}

ensure_base

clear
echo "=========================================="
echo "   ACTUALIZARE / SELECTARE EDITIE MENU"
echo "=========================================="
echo " [1] Versiunea Clasica"
echo " [2] Emerald Matrix"
echo " [0] Inapoi la meniu"
echo "=========================================="
read -r -p "Alege editia > " ED

case "$ED" in
  1)
    if gh_get "themes/classic-menu.sh" /tmp/menu.classic.new && bash -n /tmp/menu.classic.new 2>/dev/null; then
      mv -f /tmp/menu.classic.new /etc/SSHPlus/menu.classic
    else
      rm -f /tmp/menu.classic.new
    fi
    if gh_get "themes/sub-classic.tar.gz" /tmp/sub-classic.tar.gz; then
      tar -xzf /tmp/sub-classic.tar.gz -C /etc/SSHPlus 2>/dev/null
      rm -f /tmp/sub-classic.tar.gz
    fi
    if [ -f /etc/SSHPlus/menu.classic ] && bash -n /etc/SSHPlus/menu.classic; then
      cp -f /etc/SSHPlus/menu.classic /usr/bin/menu
      chmod +x /usr/bin/menu
      ln -sf /usr/bin/menu /usr/bin/h
      sync_subdir /etc/SSHPlus/sub_classic
      echo "classic" > /etc/SSHPlus/.edition
      echo "Activat: Versiunea Clasica"
    else
      echo "Eroare: nu s-a putut incarca Versiunea Clasica."
    fi
    sleep 1
    exec /usr/bin/menu
    ;;
  2)
    if gh_get "themes/emerald-menu.sh" /tmp/menu.emerald.new && bash -n /tmp/menu.emerald.new 2>/dev/null; then
      mv -f /tmp/menu.emerald.new /etc/SSHPlus/menu.emerald
    else
      rm -f /tmp/menu.emerald.new
    fi
    if gh_get "themes/sub-emerald.tar.gz" /tmp/sub-emerald.tar.gz; then
      tar -xzf /tmp/sub-emerald.tar.gz -C /etc/SSHPlus 2>/dev/null
      rm -f /tmp/sub-emerald.tar.gz
    fi
    if [ -f /etc/SSHPlus/menu.emerald ] && bash -n /etc/SSHPlus/menu.emerald; then
      cp -f /etc/SSHPlus/menu.emerald /usr/bin/menu
      chmod +x /usr/bin/menu
      ln -sf /usr/bin/menu /usr/bin/h
      sync_subdir /etc/SSHPlus/sub_emerald
      echo "emerald" > /etc/SSHPlus/.edition
      echo "Activat: Emerald Matrix"
    else
      echo "Eroare: nu s-a putut incarca Emerald Matrix."
    fi
    sleep 1
    exec /usr/bin/menu
    ;;
  *)
    [ -x /usr/bin/menu ] && exec /usr/bin/menu
    exit 0
    ;;
esac
