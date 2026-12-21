import glob, json, re

def scan_existing():
    out = {"vless": [], "ssh_tls": []}
    paths = [
        "/usr/local/etc/xray/config.json",
        "/etc/xray/config.json",
        "/etc/v2ray/config.json",
    ] + glob.glob("/usr/local/x-ui/bin/*.json")
    for p in paths:
        try:
            cfg = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        for ib in cfg.get("inbounds", []):
            if ib.get("protocol") not in ("vless", "vmess"):
                continue
            st = ib.get("streamSettings", {})
            ws = st.get("wsSettings", {})
            tls = st.get("tlsSettings", {})
            clients = ib.get("settings", {}).get("clients", [])
            out["vless"].append({
                "protocol": ib.get("protocol", "vless").upper(),
                "port": ib.get("port", 443),
                "uuid": clients[0].get("id", "") if clients else "",
                "flow": clients[0].get("flow", "") if clients else "",
                "transport": st.get("network", "ws"),
                "security": st.get("security", "tls"),
                "path": ws.get("path", ""),
                "host": ws.get("headers", {}).get("Host", ""),
                "sni": tls.get("serverName", ""),
            })
    for sp in glob.glob("/etc/stunnel/*.conf"):
        try:
            txt = open(sp, encoding="utf-8", errors="ignore").read()
            m = re.search(r"accept\s*=\s*(?:[\d.:]+:)?(\d+)", txt)
            if m:
                out["ssh_tls"].append({"ssh_port": int(m.group(1)), "udpgw_port": 7100})
        except Exception:
            pass
    return out

if __name__ == "__main__":
    print(json.dumps(scan_existing(), indent=2))
