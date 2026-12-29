#!/usr/bin/env python3
import re, shutil
from pathlib import Path

V2_EMERALD_BLOCK = r'''
def _em_box():
    _G = "\033[1;32m"; _D = "\033[0;32m"; _W = "\033[1;37m"; _M = "\033[0;37m"
    _C = "\033[1;36m"; _Y = "\033[1;33m"; _RED = "\033[1;38;5;203m"
    _BADGE = "\033[48;5;48;1;38;5;16m[network5G+]\033[0m"; _N = "\033[0m"
    _IN = 56
    _LN = "─" * (_IN + 2)
    def top(): print(f"{_D}┌{_LN}┐{_N}")
    def bot(): print(f"{_D}└{_LN}┘{_N}")
    def mid(): print(f"{_D}├{_LN}┤{_N}")
    import unicodedata as _ud
    def _vlen(t):
        clean = re.sub(r"\033\[[0-9;]*m", "", t)
        return sum(2 if _ud.east_asian_width(c) in ("W", "F") else 1 for c in clean)
    def row(plain, styled=None):
        s = plain if styled is None else styled
        pad = max(0, _IN - _vlen(s))
        print(f"{_D}│{_N} {s}{' ' * pad} {_D}│{_N}")
    def header(title):
        sys.stdout.write("\033[H\033[2J\033[3J")
        sys.stdout.flush()
        top()
        row(f"{title:<43} {'[network5G+]':>12}", f"{_G}{title:<43}{_N} {_BADGE}")
        bot()
        print("")
    def footer(has_pages=False):
        print("")
        top()
        if has_pages:
            row("[P] INAPOI                                 [N] INAINTE",
                f"{_G}[P]{_N} {_W}INAPOI{_N}                                 {_G}[N]{_N} {_W}INAINTE{_N}")
        row(f"{'[0] INAPOI':<40}{'[00] IESIRE <<<':>16}",
            f"{_G}[0]{_N} {_W}INAPOI{_N}{' ' * 30}{_G}[00]{_N} {_W}IESIRE <<<{_N}")
        bot()
        print("")
    return _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, header, footer

def _em_check_exit(val):
    if val == "00":
        open("/tmp/.sshplus_exit", "w").close()
        os.system("clear")
        sys.exit(0)

def _em_opt_box(title, items):
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, _, _ = _em_box()
    print("")
    top()
    row(title, f"{_G}{title}{_N}")
    mid()
    for code, lbl in items:
        row(f"[{code}] {lbl}", f"{_G}[{code}]{_N} {_W}{lbl}{_N}")
    bot()

def choose_params():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, _, _ = _em_box()
    prefs = load_prefs()
    _em_opt_box("ALEGE TIPUL DE TRANSPORT", [
        ("01", "WS (WEBSOCKET)"), ("02", "HTTPUPGRADE"), ("03", "TCP"),
        ("04", "HTTP / XHTTP (SPLITHTTP)"), ("05", "GRPC")
    ])
    t_in = input(f"\n{_G}TRANSPORT [ENTER = {prefs['transport'].upper()}] > {_W}").strip()
    _em_check_exit(t_in)
    t_map = {"1": "ws", "01": "ws", "2": "httpupgrade", "02": "httpupgrade", "3": "tcp", "03": "tcp", "4": "http", "04": "http", "5": "grpc", "05": "grpc"}
    tr = t_map.get(t_in, prefs["transport"])

    _em_opt_box("ALEGE FINGERPRINT (FP)", [
        ("01", "CHROME"), ("02", "FIREFOX"), ("03", "SAFARI"),
        ("04", "IOS"), ("05", "ANDROID"), ("06", "RANDOM"), ("07", "NONE (FARA)")
    ])
    f_in = input(f"\n{_G}FINGERPRINT [ENTER = {prefs['fp'].upper()}] > {_W}").strip()
    _em_check_exit(f_in)
    f_map = {"1": "chrome", "01": "chrome", "2": "firefox", "02": "firefox", "3": "safari", "03": "safari", "4": "ios", "04": "ios", "5": "android", "05": "android", "6": "random", "06": "random", "7": "none", "07": "none"}
    fp = f_map.get(f_in, prefs["fp"])

    prefs["transport"], prefs["fp"] = tr, fp
    save_prefs(prefs)
    subprocess.run(["python3", "/etc/SSHPlus/xray_guard.py", "--sync"], check=False)
    return tr, fp
'''

V2_EMERALD_BLOCK += r'''
def select_one_domain(hosts):
    if len(hosts) <= 1:
        return hosts[0]
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, _, _ = _em_box()
    page, per_page = 1, 12
    total = len(hosts)
    pages = max(1, (total + per_page - 1) // per_page)
    while True:
        start = (page - 1) * per_page
        chunk = hosts[start:start + per_page]
        print("")
        top()
        hdr_t = f"ALEGE DOMENIUL (PAG {page}/{pages})" if pages > 1 else "ALEGE DOMENIUL PENTRU CLIENT"
        row(hdr_t, f"{_G}{hdr_t}{_N}")
        mid()
        for idx, h in enumerate(chunk, start + 1):
            row(f"[{idx:02d}] {h[:49]}", f"{_G}[{idx:02d}]{_N} {_W}{h[:49]}{_N}")
        if pages > 1:
            mid()
            row("[P] INAPOI                                 [N] INAINTE",
                f"{_G}[P]{_N} {_W}INAPOI{_N}                                 {_G}[N]{_N} {_W}INAINTE{_N}")
        bot()
        sel = input(f"\n{_G}SELECTEAZA DOMENIUL > {_W}").strip()
        _em_check_exit(sel)
        if sel.lower() in ("n", "+"):
            page = page + 1 if page < pages else 1; continue
        if sel.lower() in ("p", "-"):
            page = page - 1 if page > 1 else pages; continue
        if sel.isdigit() and 1 <= int(sel) <= total:
            return hosts[int(sel) - 1]
        return hosts[0]

def select_port_and_tls():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, _, _ = _em_box()
    prefs = load_prefs()
    opts = [(443, True, "PORT 443 (TLS / SSL)"), (80, False, "PORT 80 (HTTP / CDN)")]
    for ep in prefs.get("extra_ports", []):
        pn = int(ep["port"]); tb = bool(ep.get("tls", True))
        if pn not in (443, 80): opts.append((pn, tb, f"PORT {pn} ({'TLS' if tb else 'HTTP'})"))
    items = [(f"{i:02d}", lbl) for i, (_, _, lbl) in enumerate(opts, 1)]
    custom_idx = len(opts) + 1
    items.append((f"{custom_idx:02d}", "ALT PORT (EX: 8443, 2053, 8080)"))
    _em_opt_box("ALEGE PORTUL PENTRU CLIENT", items)
    sel = input(f"\n{_G}SELECTEAZA PORTUL > {_W}").strip()
    _em_check_exit(sel)
    if sel.isdigit():
        val = int(sel)
        if 1 <= val <= len(opts): return opts[val - 1][0], opts[val - 1][1]
        elif val == custom_idx:
            pt = input(f"\n{_G}NUMAR PORT (1-65535) > {_W}").strip()
            if pt.isdigit() and 1 <= int(pt) <= 65535 and int(pt) not in (22, 80, 443, 8081, 10085):
                tls_b = (input(f"{_G}FOLOSESTE TLS/SSL? [Y/N] > {_W}").strip().lower() != "n")
                prefs["extra_ports"] = [e for e in prefs.get("extra_ports", []) if int(e["port"]) != int(pt)] + [{"port": int(pt), "tls": tls_b}]
                save_prefs(prefs)
                subprocess.run(["iptables", "-I", "INPUT", "1", "-p", "tcp", "--dport", pt, "-j", "ACCEPT"], stderr=subprocess.DEVNULL)
                subprocess.run(["python3", "/etc/SSHPlus/xray_guard.py", "--sync"], check=False)
                return int(pt), tls_b
            else:
                print(f"{_RED}✖ PORT INVALID SAU REZERVAT! SE FOLOSEȘTE 443.{_N}"); time.sleep(1.2)
    return 443, True

def build_query(tr, host, path, tls_on, fp, alpn):
    q = ["encryption=none", f"security={'tls' if tls_on else 'none'}"]
    if tls_on:
        q.append(f"sni={host}")
        if fp and fp != "none": q.append(f"fp={fp}")
        if alpn and alpn != "none": q.append(f"alpn={alpn.replace(',', '%2C')}")
    q.append(f"type={tr}")
    if tr in ("ws", "httpupgrade", "http"): q.extend([f"host={host}", f"path={path.replace('/', '%2F')}"])
    elif tr == "grpc": q.extend([f"serviceName={path.lstrip('/')}", "mode=gun"])
    return "&".join(q)

def build_single_url(u):
    all_hosts, _ = get_hosts()
    prefs = load_prefs()
    host = u.get("host") or all_hosts[0]
    port = int(u.get("port", 443))
    tls_on = bool(u.get("tls", True))
    tr = u.get("saved_tr") or prefs["transport"]
    fp = u.get("saved_fp") or prefs["fp"]
    alpn = prefs.get("alpn", "http/1.1")
    proto = (u.get("protocols") or ["vless"])[0]
    nm, uid = u["name"], u["uuid"]
    sfx = "?ed=2048" if tr == "ws" else ""
    if proto == "vmess":
        vo = {
            "v": "2", "ps": nm, "add": host, "port": str(port), "id": uid,
            "aid": "0", "scy": "auto", "net": tr, "type": "none",
            "host": host if tr in ("ws", "httpupgrade", "http") else "",
            "path": f"/vmess{sfx}" if tr in ("ws", "httpupgrade", "http", "grpc") else "",
            "tls": "tls" if tls_on else "", "sni": host if tls_on else "",
            "alpn": alpn if (tls_on and alpn != "none") else "",
            "fp": fp if (tls_on and fp != "none") else ""
        }
        return "vmess://" + base64.b64encode(json.dumps(vo).encode()).decode()
    elif proto == "trojan":
        q = build_query(tr, host, f"/trojan{sfx}", tls_on, fp, alpn).replace("encryption=none&", "")
        return f"trojan://{uid}@{host}:{port}?{q}#{nm}"
    else:
        q = build_query(tr, host, f"/vless{sfx}", tls_on, fp, alpn)
        return f"vless://{uid}@{host}:{port}?{q}#{nm}"

def read_touch_or_key():
    import tty, termios
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    termios.tcflush(fd, termios.TCIFLUSH)
    sys.stdout.write("\033[?1000h\033[?1006h")
    sys.stdout.flush()
    try:
        tty.setraw(fd)
        ch = os.read(fd, 64).decode("utf-8", "ignore")
        if ch.startswith("\033[<"):
            m = re.match(r"\033\[<(\d+);(\d+);(\d+)([Mm])", ch)
            if m and m.group(4) == "M":
                return ("CLICK", int(m.group(2)), int(m.group(3)))
            return ("IGNORE", 0, 0)
        if ch in ("\r", "\n", "\x1b"):
            return ("IGNORE", 0, 0)
        return ("KEY", ch.strip(), 0)
    except Exception:
        return ("KEY", "0", 0)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        sys.stdout.write("\033[?1000l\033[?1006l")
        sys.stdout.flush()

def show_links(u, ask_params=False):
    url = build_single_url(u)
    proto = (u.get("protocols") or ["vless"])[0].upper()
    host = u.get("host", "")
    port = u.get("port", 443)
    copied = False
    while True:
        os.system("clear")
        cols = int(subprocess.check_output("tput cols 2>/dev/null || echo 54", shell=True).decode().strip() or 54)
        cur_row = 1
        print(f"{B}" + "_" * 54 + f"{N}"); cur_row += 1
        print(f"{BG_B}{f'{u["name"]} _ {proto} ({host}:{port})'.center(54)}{N}"); cur_row += 1
        print(f"{B}" + "_" * 54 + f"{N}"); cur_row += 1
        qr_start = cur_row
        if subprocess.run(["which", "qrencode"], stdout=subprocess.DEVNULL).returncode == 0:
            qr_out = subprocess.check_output(["qrencode", "-t", "ANSIUTF8", "-m", "1", url]).decode("utf-8", "ignore")
            qr_lines = qr_out.rstrip("\n").splitlines()
            for ql in qr_lines:
                print(ql)
            cur_row += len(qr_lines)
        else:
            print(f"{R}Instaleaza qrencode: apt install qrencode{N}")
            cur_row += 1
        qr_end = cur_row - 1
        print(""); cur_row += 1
        print(f"{W}{url}{N}")
        cur_row += max(1, (len(url) + cols - 1) // cols)
        print(""); cur_row += 1
        btn_lbl = " ✔ Copied! " if copied else " ❐ Copy "
        btn_col = "\033[42;1;30m" if copied else "\033[1;38;5;255m"
        print(f" {btn_col}{btn_lbl}\033[0m   {C}(Atinge codul QR sau butonul Copy){N}")
        btn_row = cur_row
        cur_row += 1
        print(f"\n{B}" + "_" * 54 + f"{N}"); cur_row += 2
        print(f" \033[1;48;5;52;38;5;203m ◀ ÎNAPOI (0) \033[0m")
        back_row = cur_row
        ev, a, b = read_touch_or_key()
        if ev == "KEY":
            if a in ("0", "q", "Q", "\x03"): break
            elif a in ("c", "C", "1"): copy_clip(url); copied = True
        elif ev == "CLICK":
            x, y = a, b
            if y == back_row and 1 <= x <= 18: break
            elif (qr_start <= y <= qr_end) or (y == btn_row and 1 <= x <= 16): copy_clip(url); copied = True

def manage_ports():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, header, footer = _em_box()
    while True:
        prefs = load_prefs()
        header("GESTIONARE PORTURI SUPLIMENTARE")
        ep_str = ", ".join(f"{e['port']}({'TLS' if e.get('tls') else 'HTTP'})" for e in prefs["extra_ports"]) or "NICIUNUL (DOAR 80 & 443)"
        top()
        row("PORTURI UZUALE ACTIVE : 80 (HTTP) & 443 (TLS)", f"{_G}PORTURI UZUALE ACTIVE :{_N} {_W}80 (HTTP) & 443 (TLS){_N}")
        row(f"PORTURI SUPLIMENTARE  : {ep_str[:32]}", f"{_G}PORTURI SUPLIMENTARE  :{_N} {_Y}{ep_str[:32]}{_N}")
        bot()
        _em_opt_box("OPTIUNI PORTURI", [("01", "ADAUGA PORT NOU (EX: 8443, 2053, 8080)"), ("02", "STERGE PORTURILE SUPLIMENTARE")])
        footer(False)
        ch = input(f"{_G}Alege optiunea > {_N}").strip()
        _em_check_exit(ch)
        if ch in ("1", "01"):
            pt = input(f"\n{_G}NUMAR PORT (1-65535) > {_W}").strip()
            if pt.isdigit() and 1 <= int(pt) <= 65535 and int(pt) not in (22, 80, 443, 8081, 10085):
                tls_b = (input(f"{_G}FOLOSESTE TLS/SSL PE ACEST PORT? [Y/N] > {_W}").strip().lower() != "n")
                prefs["extra_ports"] = [e for e in prefs.get("extra_ports", []) if int(e["port"]) != int(pt)] + [{"port": int(pt), "tls": tls_b}]
                save_prefs(prefs)
                subprocess.run(["iptables", "-I", "INPUT", "1", "-p", "tcp", "--dport", pt, "-j", "ACCEPT"], stderr=subprocess.DEVNULL)
                subprocess.run(["python3", "/etc/SSHPlus/xray_guard.py", "--sync"], check=False)
                print(f"\n{_G}✔ PORTUL {pt} A FOST ADAUGAT!{_N}"); time.sleep(1.2)
            else:
                print(f"\n{_RED}✖ PORT INVALID SAU REZERVAT!{_N}"); time.sleep(1.2)
        elif ch in ("2", "02"):
            prefs["extra_ports"] = []; save_prefs(prefs)
            subprocess.run(["python3", "/etc/SSHPlus/xray_guard.py", "--sync"], check=False)
            print(f"\n{_G}✔ PORTURI STERSE!{_N}"); time.sleep(1.2)
        elif ch in ("0", ""): break

def create_u():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, header, footer = _em_box()
    header("CREEAZA UTILIZATOR V2RAY / XRAY")
    top()
    row("PASUL 1: DATE CONT UTILIZATOR", f"{_G}PASUL 1: DATE CONT UTILIZATOR{_N}")
    mid()
    row("[0] INAPOI                              [00] IESIRE <<<", f"{_G}[0]{_N} {_W}INAPOI{_N}                              {_G}[00]{_N} {_W}IESIRE <<<{_N}")
    bot()
    users = load_u()
    nm = input(f"\n{_G}NUME UTILIZATOR > {_W}").strip()
    _em_check_exit(nm)
    if not nm or nm == "0": return
    if any(x["name"] == nm for x in users):
        print(f"\n{_RED}✖ UTILIZATORUL EXISTA DEJA!{_N}"); time.sleep(1.5); return
    ds = input(f"{_G}ZILE VALABILITATE [ENTER = 30] > {_W}").strip(); _em_check_exit(ds)
    days = int(ds) if ds.isdigit() and int(ds) > 0 else 30
    ls = input(f"{_G}LIMITA DISPOZITIVE [ENTER = 2] > {_W}").strip(); _em_check_exit(ls)
    lim = int(ls) if ls.isdigit() and int(ls) > 0 else 2
    all_hosts, _ = get_hosts()
    host = select_one_domain(all_hosts)
    port, tls_on = select_port_and_tls()
    _em_opt_box("ALEGE PROTOCOLUL", [("01", "VLESS"), ("02", "VMESS"), ("03", "TROJAN")])
    po = input(f"\n{_G}PROTOCOL > {_W}").strip(); _em_check_exit(po)
    pr = ["vmess"] if po in ("2", "02") else (["trojan"] if po in ("3", "03") else ["vless"])
    tr, fp = choose_params()
    nu = {
        "name": nm, "uuid": str(uuid.uuid4()),
        "expiry": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d"),
        "limit": lim, "protocols": pr, "host": host, "port": port,
        "tls": tls_on, "saved_tr": tr, "saved_fp": fp, "dl": 0, "ul": 0, "disabled": False
    }
    users.append(nu); save_u(users); show_links(nu, ask_params=False)
'''

V2_EMERALD_BLOCK += r'''
def monitor_u():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, header, footer = _em_box()
    page, per_page = 1, 10
    while True:
        subprocess.run(["python3", "/etc/SSHPlus/xray_guard.py"], check=False)
        users = load_u()
        st = (json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else {})
        on_list, off_list = [], []
        tot_con = 0
        for u in users:
            un = u["name"]; s = st.get(un, {}); cnt = s.get("count", 0)
            if cnt > 0 and not u.get("disabled"):
                tot_con += cnt; on_list.append((u, s))
            else:
                off_list.append((u, s))
        ordered = on_list + off_list
        total_u = len(ordered)
        total_p = max(1, (total_u + per_page - 1) // per_page)
        page = max(1, min(page, total_p))
        chunk = ordered[(page - 1) * per_page : page * per_page]

        header("MONITORIZARE LIVE V2RAY / XRAY")
        top()
        row(f"CONECTATI: {tot_con:<10} USERI: {total_u:<10} PAGINA: {page}/{total_p}",
            f"{_G}CONECTATI:{_N} {_W}{tot_con:<10}{_N} {_G}USERI:{_N} {_W}{total_u:<10}{_N} {_M}PAGINA: {page}/{total_p}{_N}")
        bot()
        print("")
        top()
        row(f"{'USER':<15} {'DISP':<7} {'STATUS':<9} {'TRAFIC DL/UL':>22}",
            f"{_G}{'USER':<15} {'DISP':<7} {'STATUS':<9} {'TRAFIC DL/UL':>22}{_N}")
        mid()
        if not chunk:
            row("Niciun utilizator V2Ray / Xray creat.", f"{_M}Niciun utilizator V2Ray / Xray creat.{_N}")
        else:
            for idx, (u, s) in enumerate(chunk):
                un = u["name"][:15]; cnt = s.get("count", 0)
                disp = f"{cnt}/{u.get('limit', 1)}"
                tr = f"{fmt_b(u.get('dl', 0))}/{fmt_b(u.get('ul', 0))}"
                if u.get("disabled"): st_p, st_s = "BLOCAT ", f"{_RED}BLOCAT {_N}"
                elif cnt > 0: st_p, st_s = "ONLINE ", f"{_G}ONLINE {_N}"
                else: st_p, st_s = "OFFLINE", f"{_RED}OFFLINE{_N}"
                row(f"{un:<15} {disp:<7} {st_p:<9} {tr:>22}",
                    f"{_W}{un:<15}{_N} {_C}{disp:<7}{_N} {st_s}   {_Y}{tr:>22}{_N}")
                ips = ", ".join(s.get("ips", [])) or "-"
                sub_p = f"  EXP: {u.get('expiry', 'N/A')} | IP: {ips[:30]}"
                sub_s = f"  {_M}EXP:{_N} {_W}{u.get('expiry', 'N/A')}{_N} {_D}|{_N} {_M}IP:{_N} {_C}{ips[:30]}{_N}"
                row(sub_p, sub_s)
                if idx < len(chunk) - 1: mid()
        bot()
        footer(total_p > 1)
        ch = input(f"{_G}Alege optiunea (ENTER=Refresh) > {_N}").strip()
        _em_check_exit(ch)
        if ch.lower() in ("n", "+"): page = page + 1 if page < total_p else 1
        elif ch.lower() in ("p", "-"): page = page - 1 if page > 1 else total_p
        elif ch == "0": break
'''

V2_EMERALD_BLOCK += r'''
def manage_u():
    _G, _D, _W, _M, _C, _Y, _RED, _N, top, bot, mid, row, header, footer = _em_box()
    page, per_page = 1, 12
    while True:
        users = load_u()
        total_u = len(users)
        total_p = max(1, (total_u + per_page - 1) // per_page)
        page = max(1, min(page, total_p))
        start = (page - 1) * per_page
        chunk = users[start:start + per_page]

        header("GESTIONARE UTILIZATORI V2RAY / XRAY")
        top()
        row(f"TOTAL USERI: {total_u:<22} PAGINA: {page} / {total_p}",
            f"{_G}TOTAL USERI:{_N} {_W}{total_u:<22}{_N} {_G}PAGINA:{_N} {_W}{page} / {total_p}{_N}")
        bot()
        print("")
        top()
        row(f"{'NR':<6} {'UTILIZATOR':<22} {'DISP':<8} {'EXPIRA':<12} {'ST':>4}",
            f"{_G}{'NR':<6} {'UTILIZATOR':<22} {'DISP':<8} {'EXPIRA':<12} {'ST':>4}{_N}")
        mid()
        if not chunk:
            row("Niciun utilizator creat.", f"{_RED}Niciun utilizator creat.{_N}")
        else:
            for idx, u in enumerate(chunk, start + 1):
                un = u["name"][:22]; dp = f"{u.get('limit', 1)} disp"; ex = str(u.get("expiry", "N/A"))[:12]
                st_p = "OFF" if u.get("disabled") else "ON "
                st_s = f"{_RED}●{_N}" if u.get("disabled") else f"{_G}●{_N}"
                row(f"[{idx:02d}]   {un:<22} {dp:<8} {ex:<12}   {st_p}",
                    f"{_G}[{idx:02d}]{_N}   {_W}{un:<22}{_N} {_C}{dp:<8}{_N} {_Y}{ex:<12}{_N}   {st_s}")
        bot()
        footer(total_p > 1)
        sel = input(f"{_G}Alege optiunea > {_N}").strip()
        _em_check_exit(sel)
        if sel.lower() in ("n", "+"): page = page + 1 if page < total_p else 1; continue
        if sel.lower() in ("p", "-"): page = page - 1 if page > 1 else total_p; continue
        if not sel or sel == "0": break
        if not sel.isdigit() or not (1 <= int(sel) <= total_u): continue

        u = users[int(sel) - 1]
        _em_opt_box(f"ACTIUNI USER: {u['name'][:38]}", [
            ("01", "GENEREAZA / COPIAZA LINK & QR"),
            ("02", "MODIFICA LIMITA DISPOZITIVE"),
            ("03", "PRELUNGESTE VALABILITATE (+ZILE)"),
            ("04", "STERGE UTILIZATOR")
        ])
        act = input(f"\n{_G}OPTIUNEA > {_W}").strip()
        _em_check_exit(act)
        if act in ("1", "01"): show_links(u, ask_params=False)
        elif act in ("2", "02"):
            nl = input(f"{_G}NOUA LIMITA > {_W}").strip()
            if nl.isdigit() and int(nl) > 0:
                u["limit"] = int(nl); u["disabled"] = False; u.pop("temp_block", None); save_u(users)
                print(f"\n{_G}✔ LIMITA ACTUALIZATA!{_N}"); time.sleep(1.2)
        elif act in ("3", "03"):
            zd = input(f"{_G}ZILE DE AZI INAINTE > {_W}").strip()
            if zd.isdigit() and int(zd) > 0:
                u["expiry"] = (datetime.now() + timedelta(days=int(zd))).strftime("%Y-%m-%d")
                u["disabled"] = False; u.pop("temp_block", None); save_u(users)
                print(f"\n{_G}✔ VALABILITATE ACTUALIZATA!{_N}"); time.sleep(1.2)
        elif act in ("4", "04"):
            users.pop(int(sel) - 1); save_u(users)
            print(f"\n{_G}✔ UTILIZATOR STERS!{_N}"); time.sleep(1.2)
'''

for fp in ["/bin/v2raymanager", "/usr/bin/v2raymanager", "/etc/SSHPlus/sub_emerald/v2raymanager", "/etc/SSHPlus/sub_classic/v2raymanager"]:
    p = Path(fp)
    if not p.exists(): continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    pat = r'(?:def _em_box\(\):|def choose_params\(\):).*?(?=\nwhile True:\s*\n\s*_G\s*=)'
    if re.search(pat, txt, flags=re.S):
        txt = re.sub(pat, lambda m: V2_EMERALD_BLOCK.lstrip(), txt, count=1, flags=re.S)
    else:
        txt = re.sub(r'def choose_params\(\):.*?' + re.escape(marker), lambda m: V2_EMERALD_BLOCK.lstrip() + '\n' + marker, txt, flags=re.S)

    txt = txt.replace(
        'def _row(plain, styled=None):\n        s = plain if styled is None else styled\n        pad = max(0, _IN - len(plain))\n        print(f"{_D}│{_N} {s}{\' \' * pad} {_D}│{_N}")',
        'import unicodedata as _ud\n    def _vlen(t):\n        clean = re.sub(r"\\033\\[[0-9;]*m", "", t)\n        return sum(2 if _ud.east_asian_width(c) in ("W", "F") else 1 for c in clean)\n    def _row(plain, styled=None):\n        s = plain if styled is None else styled\n        pad = max(0, _IN - _vlen(s))\n        print(f"{_D}│{_N} {s}{\' \' * pad} {_D}│{_N}")'
    )

    p.write_text(txt, encoding="utf-8")
    p.chmod(0o755)

print("Meniul 23 (submeniurile 01, 02, 03, 04) actualizat in chenare Emerald cu paginare!")
