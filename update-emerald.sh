#!/usr/bin/env bash

# Auto-update selector editii (optiunea 19)
if curl -fsSL -H "Accept: application/vnd.github.raw" "https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents/setup.sh?ref=main" -o /tmp/updatescript.new 2>/dev/null || curl -fsSL --resolve api.github.com:443:140.82.121.6 -H "Accept: application/vnd.github.raw" "https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents/setup.sh?ref=main" -o /tmp/updatescript.new 2>/dev/null; then
  if bash -n /tmp/updatescript.new 2>/dev/null; then
    mv -f /tmp/updatescript.new /usr/bin/updatescript
    chmod +x /usr/bin/updatescript
    exec /usr/bin/updatescript
  fi
  rm -f /tmp/updatescript.new
fi
set +e
GH_HOST="api.github.com"
GH_API="https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents"
GH_HDR="Accept: application/vnd.github.raw"
GH_IP="140.82.121.6"

fetch_gh() {
  local path="$1" out="$2" ip=""
  local url="${GH_API}/${path}?ref=main"
  curl -4 -fsSL --connect-timeout 2 --max-time 25 --resolve "${GH_HOST}:443:${GH_IP}" -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]] && return 0
  curl -4 -fsSL --connect-timeout 2 --max-time 25 -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]] && return 0
  ip="$(timeout 2 curl -4 -fsSL -H 'accept: application/dns-json' 'https://1.1.1.1/dns-query?name=api.github.com&type=A' 2>/dev/null | python3 -c 'import sys,json; print(next(a["data"] for a in json.load(sys.stdin).get("Answer",[]) if a.get("type")==1))' 2>/dev/null)"
  [[ -n "$ip" ]] && curl -4 -fsSL --connect-timeout 3 --max-time 25 --resolve "${GH_HOST}:443:${ip}" -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]]
}
fetch_gh "update.sh" /tmp/base-run.sh && bash /tmp/base-run.sh
mkdir -p /etc/SSHPlus /usr/lib
fetch_gh "themes/emerald.sh" /etc/SSHPlus/theme.sh
chmod 644 /etc/SSHPlus/theme.sh
echo "emerald" > /etc/SSHPlus/.edition
echo "by: network5G+" > /usr/lib/licence
for bin in /usr/bin/menu /usr/bin/domainmanager /usr/bin/adblockdns /usr/bin/v2raymanager /usr/bin/connections /usr/bin/restartservices; do
  [[ -f "$bin" ]] || continue
done
sed -i '/\/etc\/SSHPlus\/theme\.sh/d' /usr/bin/menu /usr/bin/domainmanager /usr/bin/adblockdns /usr/bin/v2raymanager /usr/bin/connections /usr/bin/restartservices 2>/dev/null || true
