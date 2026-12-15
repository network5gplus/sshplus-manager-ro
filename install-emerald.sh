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
fetch_gh "install-sshplus-ro.sh" /tmp/base-run.sh && bash /tmp/base-run.sh
mkdir -p /etc/SSHPlus /usr/lib
fetch_gh "themes/emerald.sh" /etc/SSHPlus/theme.sh
chmod 644 /etc/SSHPlus/theme.sh
echo "emerald" > /etc/SSHPlus/.edition
echo "by: network5G+" > /usr/lib/licence
for bin in /usr/bin/menu /usr/bin/domainmanager /usr/bin/adblockdns /usr/bin/v2raymanager /usr/bin/connections /usr/bin/restartservices; do
  [[ -f "$bin" ]] || continue
  grep -q '/etc/SSHPlus/theme.sh' "$bin" || sed -i '2i [[ -f /etc/SSHPlus/theme.sh ]] && source /etc/SSHPlus/theme.sh' "$bin"
done
