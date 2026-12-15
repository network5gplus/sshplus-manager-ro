#!/usr/bin/env bash
set +e
API="https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents"

fetch_raw() {
  curl -fsSL -H "Accept: application/vnd.github.raw" "${API}/$1?ref=main" -o "$2"
}

CUR_ED="classic"
[[ -f /etc/SSHPlus/.edition ]] && CUR_ED="$(cat /etc/SSHPlus/.edition)"

echo "Update SSHPlus RO (editie curenta: ${CUR_ED})"
echo "  [1] Versiunea Clasica (actuala)"
echo "  [2] Versiunea Emerald Matrix (network5G+ cu animatii)"
read -rp "Alege versiunea pentru update [1/2]: " choice

case "$choice" in
  2)
    TARGET="update-emerald.sh"
    ;;
  *)
    TARGET="update.sh"
    echo "classic" > /etc/SSHPlus/.edition 2>/dev/null || true
    ;;
esac

fetch_raw "$TARGET" "/tmp/${TARGET}" && bash "/tmp/${TARGET}"
