#!/usr/bin/env bash
set +e
REPO="network5gplus/sshplus-manager-ro"
API="https://github.com{REPO}/contents"

fetch_raw() {
  curl -fsSL -H "Accept: application/vnd.github.raw" "${API}/$1?ref=main" -o "$2"
}

MODE="install"
[[ -f /usr/bin/menu || -f /bin/menu ]] && MODE="update"

CUR_ED="classic"
[[ -f /etc/SSHPlus/.edition ]] && CUR_ED="$(cat /etc/SSHPlus/.edition)"

echo "Mod detectat: ${MODE} (editie curenta: ${CUR_ED})"
echo "  [1] Versiunea Clasica (actuala)"
echo "  [2] Versiunea Emerald Matrix (network5G+ cu animatii)"
read -rp "Alege versiunea [1/2]: " choice

case "$choice" in
  2)
    TARGET="${MODE}-emerald.sh"
    ;;
  *)
    [[ "$MODE" == "update" ]] && TARGET="update.sh" || TARGET="install-sshplus-ro.sh"
    echo "classic" > /etc/SSHPlus/.edition 2>/dev/null || true
    ;;
esac

fetch_raw "$TARGET" "/tmp/${TARGET}" && bash "/tmp/${TARGET}"
