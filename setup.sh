#!/usr/bin/env bash
REPO="network5gplus/sshplus-manager-ro"
GH_API="https://api.github.com/repos/${REPO}/contents"

gh_get() {
  local remote="$1" dest="$2"
  curl -fsSL -H "Accept: application/vnd.github.raw" \
    "${GH_API}/${remote}?ref=main" -o "$dest" 2>/dev/null || \
  curl -fsSL --resolve api.github.com:443:140.82.121.6 \
    -H "Accept: application/vnd.github.raw" \
    "${GH_API}/${remote}?ref=main" -o "$dest" 2>/dev/null
}

sync_subdir() {
  local dir="$1" f name
  for f in "$dir"/*; do
    [ -f "$f" ] || continue
    name="$(basename "$f")"
    chmod +x "$f"
    cp -f "$f" "/usr/bin/${name}"
    chmod +x "/usr/bin/${name}"
  done
}

clear
echo "=========================================="
echo "   ACTUALIZARE / SELECTARE EDITIE MENU"
echo "=========================================="
echo " [1] Versiunea Clasica"
echo " [2] Emerald Matrix"
echo " [0] Inapoi"
echo "=========================================="
read -r -p "Alege editia > " ED

case "$ED" in
  1)
    mkdir -p /etc/SSHPlus/sub_classic
    gh_get "themes/classic-menu.sh" /tmp/menu.classic.new && mv /tmp/menu.classic.new /etc/SSHPlus/menu.classic
    if gh_get "themes/sub-classic.tar.gz" /tmp/sub-classic.tar.gz; then
      tar -xzf /tmp/sub-classic.tar.gz -C /etc/SSHPlus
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
      echo "Eroare: /etc/SSHPlus/menu.classic lipseste sau are eroare de sintaxa."
    fi
    sleep 1
    ;;
  2)
    mkdir -p /etc/SSHPlus/sub_emerald
    gh_get "themes/emerald-menu.sh" /tmp/menu.emerald.new && mv /tmp/menu.emerald.new /etc/SSHPlus/menu.emerald
    if gh_get "themes/sub-emerald.tar.gz" /tmp/sub-emerald.tar.gz; then
      tar -xzf /tmp/sub-emerald.tar.gz -C /etc/SSHPlus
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
      echo "Eroare: /etc/SSHPlus/menu.emerald lipseste sau are eroare de sintaxa."
    fi
    sleep 1
    ;;
  *)
    exit 0
    ;;
esac
