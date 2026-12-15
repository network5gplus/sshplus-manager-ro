#!/usr/bin/env bash
set +e
GH_HOST="api.github.com"
GH_API="https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents"
GH_HDR="Accept: application/vnd.github.raw"
fetch_gh() {
  local path="$1" out="$2" ip=""
  local url="${GH_API}/${path}?ref=main"
  curl -4 -fsSL --connect-timeout 10 --max-time 30 -H "$GH_HDR" "$url" -o "$out" && [[ -s "$out" ]] && return 0
  ip="$(getent ahostsv4 "$GH_HOST" 2>/dev/null | awk '{print $1; exit}')"
  [[ -z "$ip" ]] && ip="$(curl -4 -fsSL --connect-timeout 5 -H 'accept: application/dns-json' 'https://1.1.1.1/dns-query?name=api.github.com&type=A' 2>/dev/null | python3 -c 'import sys,json; print(next(a["data"] for a in json.load(sys.stdin).get("Answer",[]) if a.get("type")==1))' 2>/dev/null)"
  [[ -n "$ip" ]] && curl -4 -fsSL --connect-timeout 10 --max-time 30 --resolve "${GH_HOST}:443:${ip}" -H "$GH_HDR" "$url" -o "$out" && [[ -s "$out" ]]
}
CUR_ED="classic"
[[ -f /etc/SSHPlus/.edition ]] && CUR_ED="$(cat /etc/SSHPlus/.edition)"
echo "Update SSHPlus RO (editie curenta: ${CUR_ED})"
echo "  [1] Versiunea Clasica (actuala)"
echo "  [2] Versiunea Emerald Matrix (network5G+ cu animatii)"
read -rp "Alege versiunea pentru update [1/2]: " choice
case "$choice" in
  2) TARGET="update-emerald.sh" ;;
  *) TARGET="update.sh"; echo "classic" > /etc/SSHPlus/.edition 2>/dev/null || true ;;
esac
fetch_gh "$TARGET" "/tmp/${TARGET}" && bash "/tmp/${TARGET}"
