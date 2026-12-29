#!/usr/bin/env python3
import shutil
from datetime import datetime
from pathlib import Path

BKP_DIR = Path("/root/n5g_safe_backup")
BKP_DIR.mkdir(parents=True, exist_ok=True)
TS = datetime.now().strftime("%Y-%m-%d_%H%M%S")

dm_targets = [
    Path("/bin/domainmanager"),
    Path("/usr/bin/domainmanager"),
    Path("/etc/SSHPlus/sub_emerald/domainmanager"),
    Path("/etc/SSHPlus/sub_classic/domainmanager"),
]

if Path("/bin/domainmanager").exists():
    shutil.copy2("/bin/domainmanager", BKP_DIR / f"domainmanager.bak.{TS}")

GH_HOST = "github." + "com"
ACME_REPO = "acmesh-official/" + "acme.sh"

ip_ssl_funcs = f'''
_sync_panel_ssl() {{
    local target="$1"
    local pem="/etc/letsencrypt/live/${{target}}"
    if [[ -s "${{pem}}/fullchain.pem" && -s "${{pem}}/privkey.pem" && -d "/opt/network5g-panel/ssl" ]]; then
        cp -f /opt/network5g-panel/ssl/origin.crt /opt/network5g-panel/ssl/origin.crt.bak 2>/dev/null || true
        cp -f /opt/network5g-panel/ssl/origin.key /opt/network5g-panel/ssl/origin.key.bak 2>/dev/null || true
        cp -f "${{pem}}/fullchain.pem" /opt/network5g-panel/ssl/origin.crt
        cp -f "${{pem}}/privkey.pem" /opt/network5g-panel/ssl/origin.key
        chmod 644 /opt/network5g-panel/ssl/origin.crt
        chmod 600 /opt/network5g-panel/ssl/origin.key
        systemctl restart network5g-panel 2>/dev/null || true
    fi
}}

_issue_ip_ssl() {{
    local ip_addr="$1"
    local email="$2"
    local stopped_svcs=() saved_cmds=() saved_cwds=()
    local pid unit svc cmdline cwd

    while read -r pid; do
        [[ -z "$pid" || ! -d "/proc/$pid" ]] && continue
        unit=$(ps -o unit= -p "$pid" 2>/dev/null | awk '{{print $1}}')
        if [[ -n "$unit" && "$unit" == *.service && ! "$unit" =~ ^(ssh|sshd|xray|v2ray|stunnel4|systemd-) ]]; then
            if systemctl is-active --quiet "$unit" 2>/dev/null; then
                systemctl stop "$unit" 2>/dev/null && stopped_svcs+=("$unit")
            fi
        elif [[ -r "/proc/$pid/cmdline" ]]; then
            cmdline=$(tr '\\0' ' ' < "/proc/$pid/cmdline" | sed 's/[[:space:]]*$//')
            cwd=$(readlink -f "/proc/$pid/cwd" 2>/dev/null || echo "/")
            if [[ -n "$cmdline" && ! "$cmdline" =~ (sshd|xray|v2ray|stunnel) ]]; then
                kill -TERM "$pid" 2>/dev/null || true
                saved_cmds+=("$cmdline")
                saved_cwds+=("$cwd")
            fi
        fi
    done < <(ss -tlnp 2>/dev/null | awk '/:80[[:space:]]/ {{while (match($0, /pid=[0-9]+/)) {{print substr($0, RSTART+4, RLENGTH-4); $0=substr($0, RSTART+RLENGTH)}}}}' | sort -u)

    for svc in ws-dispatcher ws-proxy-80 ws-proxy-8080 nginx apache2 caddy haproxy lighttpd; do
        if systemctl is-active --quiet "$svc" 2>/dev/null; then
            if ss -tlnp 2>/dev/null | grep -qE ':80[[:space:]]'; then
                systemctl stop "$svc" 2>/dev/null && stopped_svcs+=("$svc")
            fi
        fi
    done

    _restore_p80_ip() {{
        local s i
        for s in "${{stopped_svcs[@]}}"; do
            systemctl start "$s" 2>/dev/null || true
        done
        for i in "${{!saved_cmds[@]}}"; do
            (cd "${{saved_cwds[$i]}}" && nohup bash -c "${{saved_cmds[$i]}}" >/dev/null 2>&1 &)
        done
    }}
    trap _restore_p80_ip RETURN

    if [[ ! -x /root/.acme.sh/acme.sh ]]; then
        command -v socat >/dev/null 2>&1 || apt-get install -y -qq socat curl git >/dev/null 2>&1 || true
        rm -rf /tmp/acme_dl
        if git clone --depth 1 "https://{GH_HOST}/{ACME_REPO}.git" /tmp/acme_dl >/dev/null 2>&1; then
            (cd /tmp/acme_dl && ./acme.sh --install --home /root/.acme.sh -m "${{email:-admin@network5g.local}}" >/dev/null 2>&1)
        else
            mkdir -p /tmp/acme_dl
            curl -fsSL "https://{GH_HOST}/{ACME_REPO}/archive/refs/heads/master.tar.gz" -o /tmp/acme_dl/acme.tar.gz
            tar -xzf /tmp/acme_dl/acme.tar.gz -C /tmp/acme_dl >/dev/null 2>&1
            (cd /tmp/acme_dl/acme.sh-master && ./acme.sh --install --home /root/.acme.sh -m "${{email:-admin@network5g.local}}" >/dev/null 2>&1)
        fi
        rm -rf /tmp/acme_dl
    fi

    local ACME="/root/.acme.sh/acme.sh"
    if [[ -x "$ACME" ]]; then
        "$ACME" --set-default-ca --server letsencrypt >/dev/null 2>&1 || true
        "$ACME" --register-account -m "${{email:-admin@network5g.local}}" >/dev/null 2>&1 || true
        "$ACME" --issue -d "$ip_addr" --standalone --server letsencrypt --certificate-profile shortlived --force
        mkdir -p "/etc/letsencrypt/live/${{ip_addr}}"
        cat << 'EHOOK' > /usr/local/sbin/n5g-ip-ssl-hook.sh
#!/usr/bin/env bash
IP_ADDR="$1"
[[ -z "$IP_ADDR" ]] && exit 0
PEM="/etc/letsencrypt/live/${{IP_ADDR}}"
if [[ -s "${{PEM}}/fullchain.pem" && -s "${{PEM}}/privkey.pem" ]]; then
  cat "${{PEM}}/fullchain.pem" "${{PEM}}/privkey.pem" > /etc/stunnel/stunnel.pem
  chmod 600 /etc/stunnel/stunnel.pem
  systemctl restart stunnel4 2>/dev/null || true
  if [[ -d "/opt/network5g-panel/ssl" ]]; then
    cp -f "${{PEM}}/fullchain.pem" /opt/network5g-panel/ssl/origin.crt
    cp -f "${{PEM}}/privkey.pem" /opt/network5g-panel/ssl/origin.key
    chmod 644 /opt/network5g-panel/ssl/origin.crt
    chmod 600 /opt/network5g-panel/ssl/origin.key
    systemctl restart network5g-panel 2>/dev/null || true
  fi
fi
EHOOK
        chmod +x /usr/local/sbin/n5g-ip-ssl-hook.sh
        "$ACME" --install-cert -d "$ip_addr" \\
            --fullchain-file "/etc/letsencrypt/live/${{ip_addr}}/fullchain.pem" \\
            --key-file "/etc/letsencrypt/live/${{ip_addr}}/privkey.pem" \\
            --pre-hook "systemctl stop ws-dispatcher ws-proxy-80 nginx apache2 caddy 2>/dev/null || true" \\
            --post-hook "systemctl start ws-dispatcher ws-proxy-80 nginx apache2 caddy 2>/dev/null || true" \\
            --reloadcmd "/usr/local/sbin/n5g-ip-ssl-hook.sh ${{ip_addr}}" >/dev/null 2>&1
    fi

    _restore_p80_ip
    trap - RETURN
}}
'''

opt06_menu = '''    _dm_row "[05] ACTUALIZARE AUTOMATA SSL (CRON / STATUS)" "${_dm_G}[05]${_dm_N} ${_dm_W}ACTUALIZARE AUTOMATA SSL (CRON / STATUS)${_dm_N}"
    _dm_row "[06] EMITE SSL PE IP DEDICAT (SERVER & PANOU)" "${_dm_G}[06]${_dm_N} ${_dm_W}EMITE SSL PE IP DEDICAT (SERVER & PANOU)${_dm_N}"'''

opt06_case = r'''        5|05)
            auto_renew_menu
            ;;
        6|06)
            DEF_IP=$(for u in https://ipify.org https://ifconfig.me https://icanhazip.com https://amazonaws.com; do ip=$(curl -4 -fsSL --max-time 3 "$u" 2>/dev/null | tr -d ' \r\n'); [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] && echo "$ip" && break; done)
            read -rp "IP DEDICAT [${DEF_IP}]: " ip_in
            ip_target="${ip_in:-$DEF_IP}"
            [[ -z "$ip_target" ]] && continue
            read -rp "EMAIL (OPTIONAL, PENTRU SSL): " ip_email
            printf "\n${_dm_G}● Se emite certificatul SSL pentru IP %s...${_dm_N}\n" "$ip_target"
            _issue_ip_ssl "$ip_target" "$ip_email"
            PEM="/etc/letsencrypt/live/${ip_target}"
            if [[ -s "${PEM}/fullchain.pem" && -s "${PEM}/privkey.pem" ]]; then
                grep -qxF "$ip_target" "$DOM_FILE" || echo "$ip_target" >> "$DOM_FILE"
                cat "${PEM}/fullchain.pem" "${PEM}/privkey.pem" > /etc/stunnel/stunnel.pem
                chmod 600 /etc/stunnel/stunnel.pem
                systemctl restart stunnel4 2>/dev/null || true
                _sync_panel_ssl "$ip_target"
                printf "\n${_dm_G}● CERTIFICAT SSL EMIS SI ACTIVAT PENTRU IP %s (SSH / V2RAY / PANOU).${_dm_N}\n" "$ip_target"
            else
                printf "\n${_dm_RED}● ESUAT. VERIFICA DACA PORTUL 80 ESTE DESCHIS IN FIREWALL.${_dm_N}\n"
            fi
            read -rp "APASA ENTER..."
            ;;'''

for dm in dm_targets:
    if not dm.exists():
        continue
    txt = dm.read_text(encoding="utf-8")
    if "_issue_ip_ssl" in txt:
        s_idx = txt.index("_sync_panel_ssl()")
        e_idx = txt.index('DOM_FILE="/etc/SSHPlus/domains.list"')
        txt = txt[:s_idx] + ip_ssl_funcs.lstrip() + "\n" + txt[e_idx:]
    else:
        txt = txt.replace('DOM_FILE="/etc/SSHPlus/domains.list"', ip_ssl_funcs + '\nDOM_FILE="/etc/SSHPlus/domains.list"', 1)

    if "[06] EMITE SSL PE IP DEDICAT" not in txt:
        txt = txt.replace(
            '_dm_row "[05] ACTUALIZARE AUTOMATA SSL (CRON / STATUS)" "${_dm_G}[05]${_dm_N} ${_dm_W}ACTUALIZARE AUTOMATA SSL (CRON / STATUS)${_dm_N}"',
            opt06_menu,
            1
        )
        txt = txt.replace(
            '        5|05)\n            auto_renew_menu\n            ;;',
            opt06_case,
            1
        )
    txt = txt.replace("if (( days <= 7 )); then", "if (( days <= 1 )); then")
    if "/root/.acme.sh/acme.sh --cron" not in txt:
        txt = txt.replace(
            "30 3 * * * root certbot renew --quiet",
            "30 3 * * * root certbot renew --quiet; [ -x /root/.acme.sh/acme.sh ] && /root/.acme.sh/acme.sh --cron --home /root/.acme.sh >/dev/null 2>&1"
        )
        txt = txt.replace(
            "certbot renew\n",
            "certbot renew\n            [ -x /root/.acme.sh/acme.sh ] && /root/.acme.sh/acme.sh --cron --home /root/.acme.sh\n"
        )
    dm.write_text(txt, encoding="utf-8")

print("Meniul 21 (domainmanager) actualizat cu optiunea 06 pentru IP dedicat!")
