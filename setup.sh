#!/usr/bin/env bash
set +e
ensure_dns() {
  if [[ -d /etc/systemd/resolved.conf.d || -L /etc/resolv.conf ]]; then
    if ! getent ahostsv4 "api.github.com" >/dev/null 2>&1; then
      mkdir -p /etc/systemd/resolved.conf.d
      printf "[Resolve]\nDNS=1.1.1.1 8.8.8.8\nFallbackDNS=9.9.9.9\nDNSStubListener=yes\n" > /etc/systemd/resolved.conf.d/99-sshplus-dns.conf
      systemctl restart systemd-resolved >/dev/null 2>&1 || true
    fi
  elif ! grep -q '^nameserver ' /etc/resolv.conf 2>/dev/null; then
    printf "nameserver 1.1.1.1\nnameserver 8.8.8.8\n" >> /etc/resolv.conf 2>/dev/null || true
  fi
}
ensure_dns
GH_HOST="api.github.com"
GH_API="https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents"
GH_HDR="Accept: application/vnd.github.raw"
fetch_gh() {
  local path="$1" out="$2" ip=""
  local url="${GH_API}/${path}?ref=main"
  curl -4 -fsSL --connect-timeout 3 --max-time 30 -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]] && return 0
  ip="$(getent ahostsv4 "$GH_HOST" 2>/dev/null | awk '{print $1; exit}')"
  [[ -z "$ip" ]] && ip="$(curl -4 -fsSL --connect-timeout 3 -H 'accept: application/dns-json' 'https://1.1.1.1/dns-query?name=api.github.com&type=A' 2>/dev/null | python3 -c 'import sys,json; print(next(a["data"] for a in json.load(sys.stdin).get("Answer",[]) if a.get("type")==1))' 2>/dev/null)"
  [[ -z "$ip" ]] && ip="140.82.121.6"
  curl -4 -fsSL --connect-timeout 5 --max-time 30 --resolve "${GH_HOST}:443:${ip}" -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]]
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
