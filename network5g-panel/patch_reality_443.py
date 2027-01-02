#!/usr/bin/env python3
import os, json, shutil, subprocess, secrets

XRAY_BIN = "/usr/local/bin/xray"
XG_PATH = "/etc/SSHPlus/xray_guard.py"
ST_PATH = "/etc/stunnel/stunnel.conf"
REL_FILE = "/etc/SSHPlus/xray/reality.json"
DEF_SNI = "www." + "microsoft.com"

if not os.path.exists(XRAY_BIN) or not os.path.exists(XG_PATH):
    raise SystemExit(0)

os.makedirs("/etc/SSHPlus/xray", exist_ok=True)

if not os.path.exists(REL_FILE):
    out = subprocess.check_output([XRAY_BIN, "x25519"]).decode("utf-8", "ignore")
    priv = pub = ""
    for line in out.splitlines():
        if ":" in line:
            k, v = [x.strip() for x in line.split(":", 1)]
            if "private" in k.lower(): priv = v
            elif "public" in k.lower() or "password" in k.lower(): pub = v
    if priv and pub:
        rel_data = {
            "port": 443,
            "private_key": priv,
            "public_key": pub,
            "short_id": secrets.token_hex(4),
            "default_sni": DEF_SNI
        }
        open(REL_FILE, "w", encoding="utf-8").write(json.dumps(rel_data, indent=2))

if not os.path.exists(REL_FILE):
    raise SystemExit(0)

if os.path.exists(ST_PATH):
    st = open(ST_PATH, "r", encoding="utf-8").read()
    if "accept = 443" in st:
        if not os.path.exists(ST_PATH + ".bak_reality443"):
            shutil.copy2(ST_PATH, ST_PATH + ".bak_reality443")
        st = st.replace("accept = 443", "accept = 127.0.0.1:8444")
        open(ST_PATH, "w", encoding="utf-8").write(st)
        subprocess.run(["systemctl", "restart", "stunnel4"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

xg = open(XG_PATH, "r", encoding="utf-8").read()
if "sni-router-443" not in xg:
    old_sync = '''    for ep in prefs.get("extra_ports", []):
        p_num, tls_b = int(ep["port"]), bool(ep.get("tls", True))
        inbounds.append({"listen": "0.0.0.0", "port": p_num, "protocol": "vless", "settings": {"clients": vless_c, "decryption": "none"}, "streamSettings": make_stream(tr, "/vless", tls_b), "tag": f"vless-{p_num}"})'''

    new_sync = f'''    for ep in prefs.get("extra_ports", []):
        p_num, tls_b = int(ep["port"]), bool(ep.get("tls", True))
        if p_num in (8443, 8444): continue
        inbounds.append({{"listen": "0.0.0.0", "port": p_num, "protocol": "vless", "settings": {{"clients": vless_c, "decryption": "none"}}, "streamSettings": make_stream(tr, "/vless", tls_b), "tag": f"vless-{{p_num}}"}})

    if os.path.exists("/etc/SSHPlus/xray/reality.json"):
        rj2 = json.load(open("/etc/SSHPlus/xray/reality.json", encoding="utf-8"))
        r_priv = rj2.get("private_key", "")
        r_sid = rj2.get("short_id", "")
        def_d = rj2.get("default_sni", "{DEF_SNI}").replace("https://", "").replace("http://", "").strip("/") or "{DEF_SNI}"
        sni_list = [def_d]
        for u in users:
            s_u = str(u.get("sni", "")).replace("https://", "").replace("http://", "").strip("/")
            if u.get("reality") and s_u and s_u not in sni_list:
                sni_list.append(s_u)
        rel_clients = [{{"id": c["id"], "email": c["email"], "level": 0, "flow": "xtls-rprx-vision"}} for c in vless_c]
        inbounds.append({{
            "listen": "0.0.0.0",
            "port": 443,
            "protocol": "dokodemo-door",
            "settings": {{"address": "127.0.0.1", "port": 8444, "network": "tcp"}},
            "sniffing": {{"enabled": True, "destOverride": ["tls"], "routeOnly": True}},
            "tag": "sni-router-443"
        }})
        inbounds.append({{
            "listen": "127.0.0.1",
            "port": 8443,
            "protocol": "vless",
            "settings": {{"clients": rel_clients, "decryption": "none"}},
            "streamSettings": {{
                "network": "tcp",
                "security": "reality",
                "realitySettings": {{
                    "show": False,
                    "dest": f"{{sni_list[0]}}:443",
                    "xver": 0,
                    "serverNames": sni_list,
                    "privateKey": r_priv,
                    "shortIds": ["", r_sid]
                }}
            }},
            "tag": "vless-reality"
        }})'''

    old_cfg_write = '''    cfg = json.load(open(CFG_FILE, "r", encoding="utf-8"))
    cfg["inbounds"] = inbounds'''

    new_cfg_write = f'''    cfg = json.load(open(CFG_FILE, "r", encoding="utf-8"))
    cfg["inbounds"] = inbounds
    sni_r = ["{DEF_SNI}"]
    if os.path.exists("/etc/SSHPlus/xray/reality.json"):
        _rj = json.load(open("/etc/SSHPlus/xray/reality.json", encoding="utf-8"))
        _d0 = _rj.get("default_sni", "{DEF_SNI}").replace("https://", "").replace("http://", "").strip("/") or "{DEF_SNI}"
        sni_r = [_d0]
        for _u in users:
            _su = str(_u.get("sni", "")).replace("https://", "").replace("http://", "").strip("/")
            if _u.get("reality") and _su and _su not in sni_r:
                sni_r.append(_su)
    obs = [o for o in cfg.get("outbounds", []) if o.get("tag") not in ("to-reality", "to-stunnel")]
    obs.append({{"tag": "to-reality", "protocol": "freedom", "settings": {{"redirect": "127.0.0.1:8443"}}}})
    obs.append({{"tag": "to-stunnel", "protocol": "freedom", "settings": {{"redirect": "127.0.0.1:8444"}}}})
    cfg["outbounds"] = obs
    rules = [r for r in cfg.get("routing", {{}}).get("rules", []) if "sni-router-443" not in r.get("inboundTag", [])]
    rules.insert(0, {{"type": "field", "inboundTag": ["sni-router-443"], "domain": sni_r, "outboundTag": "to-reality"}})
    rules.insert(1, {{"type": "field", "inboundTag": ["sni-router-443"], "outboundTag": "to-stunnel"}})
    cfg.setdefault("routing", {{}})["rules"] = rules'''

    if old_sync in xg and old_cfg_write in xg:
        xg = xg.replace(old_sync, new_sync, 1).replace(old_cfg_write, new_cfg_write, 1)
        open(XG_PATH, "w", encoding="utf-8").write(xg)

old_select_port = '''def select_port_and_tls():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, _, _ = _em_box()
    prefs = load_prefs()
    opts = [(443, True, "PORT 443 (TLS / SSL)"), (80, False, "PORT 80 (HTTP / CDN)")]
    for ep in prefs.get("extra_ports", []):
        pn = int(ep["port"]); tb = bool(ep.get("tls", True))
        if pn not in (443, 80): opts.append((pn, tb, f"PORT {pn} ({'TLS' if tb else 'HTTP'})"))'''

new_select_port = '''def select_port_and_tls():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, _, _ = _em_box()
    prefs = load_prefs()
    opts = [(443, True, "PORT 443 (TLS / SSL)"), (80, False, "PORT 80 (HTTP / CDN)"), (8443, "reality", "PORT 443 (VLESS REALITY)")]
    for ep in prefs.get("extra_ports", []):
        pn = int(ep["port"]); tb = bool(ep.get("tls", True))
        if pn not in (443, 80, 8443): opts.append((pn, tb, f"PORT {pn} ({'TLS' if tb else 'HTTP'})"))'''

old_build_url = '''def build_single_url(u):
    all_hosts, _ = get_hosts()
    prefs = load_prefs()
    host = u.get("host") or all_hosts[0]
    port = int(u.get("port", 443))
    tls_on = bool(u.get("tls", True))
    tr = u.get("saved_tr") or prefs["transport"]
    fp = u.get("saved_fp") or prefs["fp"]
    alpn = prefs.get("alpn", "http/1.1")
    proto = (u.get("protocols") or ["vless"])[0]
    nm, uid = u["name"], u["uuid"]'''

new_build_url = f'''def build_single_url(u):
    all_hosts, srv_ip = get_hosts()
    prefs = load_prefs()
    host = u.get("host") or all_hosts[0]
    port = int(u.get("port", 443))
    tls_on = bool(u.get("tls", True))
    tr = u.get("saved_tr") or prefs["transport"]
    fp = u.get("saved_fp") or prefs["fp"]
    alpn = prefs.get("alpn", "http/1.1")
    proto = (u.get("protocols") or ["vless"])[0]
    nm, uid = u["name"], u["uuid"]
    if u.get("reality"):
        rj = json.load(open("/etc/SSHPlus/xray/reality.json", encoding="utf-8")) if os.path.exists("/etc/SSHPlus/xray/reality.json") else {{}}
        pbk = rj.get("public_key", "")
        sid = rj.get("short_id", "")
        sni_val = u.get("sni") or (host if not all(c.isdigit() or c == "." for c in host) else rj.get("default_sni", "{DEF_SNI}"))
        fp_val = fp
        q = f"encryption=none&flow=xtls-rprx-vision&security=reality&sni={{sni_val}}&fp={{fp_val}}&pbk={{pbk}}&sid={{sid}}&type=tcp"
        return f"vless://{{uid}}@{{srv_ip}}:{{port}}?{{q}}#{{nm}}"'''

old_create_tail = '''    host = select_one_domain(all_hosts)
    port, tls_on = select_port_and_tls()
    _em_opt_box("ALEGE PROTOCOLUL", [("01", "VLESS"), ("02", "VMESS"), ("03", "TROJAN")])
    po = input(f"\\n{_G}PROTOCOL > {_W}").strip(); _em_check_exit(po)
    pr = ["vmess"] if po in ("2", "02") else (["trojan"] if po in ("3", "03") else ["vless"])
    tr, fp = choose_params()
    nu = {
        "name": nm, "uuid": str(uuid.uuid4()),
        "expiry": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d"),
        "limit": lim, "protocols": pr, "host": host, "port": port,
        "tls": tls_on, "saved_tr": tr, "saved_fp": fp, "dl": 0, "ul": 0, "disabled": False
    }
    users.append(nu); save_u(users); show_links(nu, ask_params=False)'''

new_create_tail = f'''    host = select_one_domain(all_hosts)
    port, tls_on = select_port_and_tls()
    if tls_on == "reality" or port == 8443:
        pr = ["vless"]
        tr = "tcp"
        _em_opt_box("ALEGE FINGERPRINT REALITY", [
            ("01", "CHROME"), ("02", "FIREFOX"), ("03", "SAFARI"),
            ("04", "IOS"), ("05", "ANDROID"), ("06", "RANDOM")
        ])
        f_in = input(f"\\n{{_G}}FINGERPRINT [ENTER = CHROME] > {{_W}}").strip(); _em_check_exit(f_in)
        f_map = {{"1": "chrome", "01": "chrome", "2": "firefox", "02": "firefox", "3": "safari", "03": "safari", "4": "ios", "04": "ios", "5": "android", "05": "android", "6": "random", "06": "random"}}
        fp = f_map.get(f_in, "chrome")
        def_sni = host if not all(c.isdigit() or c == "." for c in host) else "{DEF_SNI}"
        sni_in = input(f"{{_G}}SNI REALITY [ENTER = {{def_sni}}] > {{_W}}").strip(); _em_check_exit(sni_in)
        sni_val = sni_in if sni_in else def_sni
        nu = {{
            "name": nm, "uuid": str(uuid.uuid4()),
            "expiry": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d"),
            "limit": lim, "protocols": pr, "host": host, "port": 443,
            "tls": True, "reality": True, "sni": sni_val,
            "saved_tr": "tcp", "saved_fp": fp, "dl": 0, "ul": 0, "disabled": False
        }}
        users.append(nu); save_u(users); show_links(nu, ask_params=False)
        return
    _em_opt_box("ALEGE PROTOCOLUL", [("01", "VLESS"), ("02", "VMESS"), ("03", "TROJAN")])
    po = input(f"\\n{{_G}}PROTOCOL > {{_W}}").strip(); _em_check_exit(po)
    pr = ["vmess"] if po in ("2", "02") else (["trojan"] if po in ("3", "03") else ["vless"])
    tr, fp = choose_params()
    nu = {{
        "name": nm, "uuid": str(uuid.uuid4()),
        "expiry": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d"),
        "limit": lim, "protocols": pr, "host": host, "port": port,
        "tls": tls_on, "saved_tr": tr, "saved_fp": fp, "dl": 0, "ul": 0, "disabled": False
    }}
    users.append(nu); save_u(users); show_links(nu, ask_params=False)'''

for vp in ["/bin/v2raymanager", "/etc/SSHPlus/sub_emerald/v2raymanager", "/etc/SSHPlus/sub_classic/v2raymanager"]:
    if not os.path.exists(vp): continue
    txt = open(vp, "r", encoding="utf-8").read()
    if "VLESS REALITY" not in txt and old_select_port in txt and old_build_url in txt and old_create_tail in txt:
        txt = txt.replace(old_select_port, new_select_port, 1).replace(old_build_url, new_build_url, 1).replace(old_create_tail, new_create_tail, 1)
        open(vp, "w", encoding="utf-8").write(txt)
        os.chmod(vp, 0o755)

subprocess.run(["python3", XG_PATH, "--sync"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
