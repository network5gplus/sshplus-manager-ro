#!/usr/bin/env bash
set +e
REPO="network5gplus/sshplus-manager-ro"
API="https://github.com{REPO}/contents"

fetch_raw() {
  curl -fsSL -H "Accept: application/vnd.github.raw" "${API}/$1?ref=main" -o "$2"
}

fetch_raw "install-sshplus-ro.sh" /tmp/install-base.sh && bash /tmp/install-base.sh
mkdir -p /etc/SSHPlus /usr/lib
fetch_raw "themes/emerald.sh" /etc/SSHPlus/theme.sh
chmod 644 /etc/SSHPlus/theme.sh
echo "emerald" > /etc/SSHPlus/.edition
echo "by: network5G+" > /usr/lib/licence

for bin in /usr/bin/menu /usr/bin/domainmanager /usr/bin/adblockdns /usr/bin/v2raymanager /usr/bin/connections /usr/bin/restartservices; do
  [[ -f "$bin" ]] || continue
  grep -q '/etc/SSHPlus/theme.sh' "$bin" || sed -i '2i [[ -f /etc/SSHPlus/theme.sh ]] && source /etc/SSHPlus/theme.sh' "$bin"
done
