import hmac, io, json, os, re, secrets, sqlite3, subprocess, time, zipfile
from pathlib import Path
from fastapi import APIRouter, Cookie, Depends, File, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse

BASE = Path("/opt/network5g-panel")
DB = BASE / "panel.db"
LOGOS = BASE / "logos"
LOGOS.mkdir(parents=True, exist_ok=True)

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS admin_tokens (token TEXT PRIMARY KEY, created_at INT)")
    c.execute("CREATE TABLE IF NOT EXISTS uni_configs (id TEXT PRIMARY KEY, data TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS uni_users (id TEXT PRIMARY KEY, data TEXT)")
    return c

def get_adm_creds():
    adm_file = BASE / ".admin"
    if adm_file.exists():
        txt = adm_file.read_text(encoding="utf-8").strip()
        if ":" in txt:
            return txt.split(":", 1)
    return os.environ.get("N5G_ADMIN_USER", "root"), os.environ.get("N5G_ADMIN_PASS", "root")

def get_domain():
    df = BASE / "domain.txt"
    if df.exists():
        d = df.read_text(encoding="utf-8").strip()
        if d: return d
    import urllib.request
    try:
        ip = urllib.request.urlopen("https://api.ipify.org", timeout=3).read().decode().strip()
        if ip:
            df.write_text(ip, encoding="utf-8")
            return ip
    except Exception:
        pass
    return "127.0.0.1"

def check_auth(x_admin_token: str = Header(default=""), n5g_tok: str = Cookie(default="")):
    tok = x_admin_token or n5g_tok
    with db() as c:
        if not tok or not c.execute("SELECT 1 FROM admin_tokens WHERE token=?", (tok,)).fetchone():
            raise HTTPException(401, "Neautorizat")
    return tok

def sanitize_config(d: dict) -> dict:
    proto = str(d.get("protocol", "SSH-Direct")).strip()
    is_ssh = proto.startswith("SSH-")
    has_tls = ("TLS" in proto) if is_ssh else bool(d.get("tls_enabled") or d.get("security") in ("tls", "reality"))
    has_proxy = is_ssh and ("Proxy" in proto)
    has_payload = is_ssh and ("Payload" in proto)

    srv = str(d.get("server_address") or d.get("host") or get_domain()).strip()
    sni = re.sub(r"^https?://", "", str(d.get("sni", "")).strip(), flags=re.I).split("/")[0] if has_tls else ""
    hh = str(d.get("host_header") or d.get("ws_host") or "").strip() if not is_ssh else ""

    return {
        "id": str(d.get("id") or secrets.token_hex(6)),
        "remark": str(d.get("remark") or "OPERATOR").strip(),
        "country": str(d.get("country") or "").strip().upper(),
        "logo": str(d.get("logo") or "").strip(),
        "protocol": proto,
        "server_address": srv,
        "host": srv,
        "port": int(d.get("port") or 443),
        "udpgw_port": int(d.get("udpgw_port") or 7300) if is_ssh else 7300,
        "udpgw_dns": bool(d.get("udpgw_dns", True)) if is_ssh else True,
        "auth": str(d.get("auth") or "Password") if is_ssh else "Password",
        "ssh_user": str(d.get("ssh_user") or d.get("ssh_username") or "").strip() if is_ssh else "",
        "ssh_pass": str(d.get("ssh_pass") or d.get("ssh_password") or "").strip() if is_ssh else "",
        "uuid": str(d.get("uuid") or "").strip() if not is_ssh else "",
        "encryption": str(d.get("encryption") or "none").strip() if not is_ssh else "none",
        "flow": str(d.get("flow") or "").strip() if not is_ssh else "",
        "transport": str(d.get("transport") or "ws").strip() if not is_ssh else "ws",
        "ws_host": hh,
        "host_header": hh,
        "path": str(d.get("path") or "").strip() if not is_ssh else "",
        "tls_enabled": has_tls,
        "security": (str(d.get("security") or "tls") if not is_ssh else "tls") if has_tls else "none",
        "tls_version": str(d.get("tls_version") or "DEFAULT") if (has_tls and is_ssh) else "DEFAULT",
        "sni": sni,
        "fingerprint": str(d.get("fingerprint") or "chrome") if (has_tls and not is_ssh) else "chrome",
        "alpn": str(d.get("alpn") or "h2,http/1.1").strip() if (has_tls and not is_ssh) else "",
        "allow_insecure": bool(d.get("allow_insecure", False)) if (has_tls and not is_ssh) else False,
        "proxy": str(d.get("proxy") or "").strip() if has_proxy else "",
        "payload": str(d.get("payload") or "") if has_payload else "",
    }


import math as _math
from datetime import datetime as _dt

def _calc_validity(u: dict, now_ts: int = None) -> tuple:
    if now_ts is None: now_ts = int(time.time())
    c_at = int(u.get("created_at") or now_ts)
    u_at = int(u.get("updated_at") or c_at)
    raw_days = int(u.get("days") or 0)
    init_days = int(u.get("initial_days") or raw_days or 30)
    exp_at = u.get("expires_at")
    exp_at = (c_at + raw_days * 86400) if exp_at is None else int(exp_at)
    rem_sec = exp_at - now_ts
    days_left = max(0, _math.ceil(rem_sec / 86400)) if rem_sec > 0 else 0
    return days_left, init_days, exp_at, c_at, u_at

def _fmt_dt(ts: int) -> str:
    return _dt.fromtimestamp(int(ts)).strftime("%d.%m.%Y %H:%M") if ts else "—"

import threading

_TRACK_LOCK = threading.Lock()
_LAST_SAMPLES = {}

def _client_ip(req: Request) -> str:
    for h in ("cf-connecting-ip", "x-forwarded-for", "x-real-ip"):
        v = req.headers.get(h, "").split(",")[0].strip()
        if v:
            return v
    return (req.client.host if req.client else "") or "unknown"

def _touch_uni_device(username: str, dev_key: str):
    if not username or not dev_key:
        return
    now = int(time.time())
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS uni_devices (username TEXT, device_key TEXT, last_seen INT, PRIMARY KEY (username, device_key))")
        c.execute("REPLACE INTO uni_devices VALUES (?,?,?)", (username, dev_key, now))
        c.execute("DELETE FROM uni_devices WHERE last_seen < ?", (now - 86400,))

def _collect_live_metrics(cfgs_by_id: dict, users_list: list) -> dict:
    uuid_to_name = {}
    x_users_f = Path("/etc/SSHPlus/xray/users.json")
    if x_users_f.exists():
        try:
            xu = json.loads(x_users_f.read_text(encoding="utf-8", errors="ignore"))
            for it in (xu if isinstance(xu, list) else xu.get("users", [])):
                if isinstance(it, dict):
                    uid = str(it.get("uuid") or it.get("id") or "").strip().lower()
                    nm = str(it.get("name") or it.get("user") or it.get("email") or "").strip()
                    if uid and nm:
                        uuid_to_name[uid] = nm
        except Exception:
            pass

    xray_stats = {}
    x_live_f = Path("/etc/SSHPlus/xray/live_state.json")
    if x_live_f.exists():
        try:
            st = json.loads(x_live_f.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(st, dict):
                for nm, info in st.items():
                    if isinstance(info, dict):
                        ips = info.get("ips") if isinstance(info.get("ips"), list) else []
                        cnt = int(info.get("count") or len(ips) or (1 if info.get("online") else 0))
                        on = bool(info.get("online")) or cnt > 0
                        tot_b = int(info.get("dl") or 0) + int(info.get("ul") or 0)
                        xray_stats[nm] = {"online": on, "count": cnt, "bytes": tot_b}
        except Exception:
            pass

    ssh_proc_counts = {}
    try:
        r = subprocess.run(["ps", "-eo", "user,args"], capture_output=True, text=True, check=False)
        for ln in r.stdout.splitlines():
            parts = ln.strip().split(None, 1)
            if len(parts) == 2 and "sshd:" in parts[1]:
                u_sys = parts[0].strip()
                if u_sys not in ("root", "sshd"):
                    ssh_proc_counts[u_sys] = ssh_proc_counts.get(u_sys, 0) + 1
        for k in list(ssh_proc_counts.keys()):
            ssh_proc_counts[k] = max(1, (ssh_proc_counts[k] + 1) // 2)
    except Exception:
        pass

    ssh_conn_files = {}
    conn_dir = Path("/run/sshplus_conn")
    if conn_dir.exists():
        try:
            for f in conn_dir.iterdir():
                if f.is_file() and not f.name.startswith("."):
                    raw = f.read_text(errors="ignore").strip().split("|")
                    if len(raw) >= 2:
                        ssh_conn_files[f.name] = int(raw[0] or 0) + int(raw[1] or 0)
        except Exception:
            pass

    now = int(time.time())
    app_devs = {}
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS uni_devices (username TEXT, device_key TEXT, last_seen INT, PRIMARY KEY (username, device_key))")
        for row in c.execute("SELECT username, COUNT(*) as cnt FROM uni_devices WHERE last_seen >= ? GROUP BY username", (now - 600,)).fetchall():
            app_devs[row["username"]] = int(row["cnt"] or 0)
    res = {}
    with _TRACK_LOCK:
        for u in users_list:
            uname = u.get("name", "")
            op_ids = u.get("operators") or []
            is_on = False
            dev_count = 0
            delta_bytes = 0
            active_ops = []

            seen_xnames = set()
            for oid in op_ids:
                cfg = cfgs_by_id.get(oid)
                if not cfg:
                    continue
                uid = str(cfg.get("uuid") or "").strip().lower()
                xname = uuid_to_name.get(uid)
                if xname and xname not in seen_xnames and xname in xray_stats:
                    seen_xnames.add(xname)
                    xs = xray_stats[xname]
                    if xs["online"]:
                        is_on = True
                        dev_count += xs["count"]
                        if oid not in active_ops: active_ops.append(oid)
                    skey = f"xray:{uname}:{xname}"
                    prev_b = _LAST_SAMPLES.get(skey)
                    cur_b = xs["bytes"]
                    if prev_b is not None and cur_b >= prev_b:
                        delta_bytes += (cur_b - prev_b)
                    _LAST_SAMPLES[skey] = cur_b

            seen_susers = set()
            for oid in op_ids:
                cfg = cfgs_by_id.get(oid)
                if not cfg:
                    continue
                su = str(cfg.get("ssh_user") or "").strip()
                if su and su not in seen_susers:
                    seen_susers.add(su)
                    sc = ssh_proc_counts.get(su, 0)
                    if sc > 0:
                        is_on = True
                        dev_count += sc
                        if oid not in active_ops: active_ops.append(oid)

            if seen_susers and ssh_conn_files:
                for fname, cur_b in ssh_conn_files.items():
                    skey = f"ssh:{uname}:{fname}"
                    prev_b = _LAST_SAMPLES.get(skey)
                    if prev_b is not None and cur_b >= prev_b:
                        delta_bytes += (cur_b - prev_b)
                    elif prev_b is None and cur_b > 0:
                        delta_bytes += cur_b
                    _LAST_SAMPLES[skey] = cur_b

            app_cnt = app_devs.get(uname, 0)
            if dev_count == 0 and app_cnt > 0:
                dev_count = app_cnt
                is_on = True

            stored_gb = float(u.get("traffic_gb") or 0.0)
            if delta_bytes > 0:
                stored_gb = round(stored_gb + (delta_bytes / (1024 ** 3)), 4)
                with db() as c:
                    u_upd = dict(u)
                    u_upd["traffic_gb"] = stored_gb
                    c.execute("REPLACE INTO uni_users VALUES (?,?)", (u["id"], json.dumps(u_upd, ensure_ascii=False)))

            res[uname] = {
                "online": is_on,
                "active_devices": dev_count,
                "traffic_gb": stored_gb,
                "active_ops": active_ops
            }
    return res


def make_router(req_adm):
    r = APIRouter()

    @r.post("/api/auth/login")
    async def api_login(req: Request, resp: Response):
        d = await req.json()
        au, ap = get_adm_creds()
        if not (hmac.compare_digest(str(d.get("username", "")), au) and hmac.compare_digest(str(d.get("password", "")), ap)):
            raise HTTPException(401, "Date incorecte")
        tok = secrets.token_urlsafe(32)
        with db() as c:
            c.execute("INSERT INTO admin_tokens VALUES (?,?)", (tok, int(time.time())))
        resp.set_cookie("n5g_tok", tok, httponly=True, samesite="lax", max_age=86400 * 7)
        return {"ok": True, "token": tok}

    @r.get("/api/auth/logout")
    def api_logout(resp: Response):
        resp.delete_cookie("n5g_tok")
        return HTMLResponse('<script>localStorage.removeItem("n5g_tok");location.href="/";</script>')

    @r.get("/universal", response_class=HTMLResponse)
    def uni_page():
        return (BASE / "universal.html").read_text(encoding="utf-8")

    @r.get("/api/universal/state", dependencies=[Depends(check_auth)])
    def uni_state():
        with db() as c:
            cfgs = [json.loads(x["data"]) for x in c.execute("SELECT data FROM uni_configs")]
            raw_usrs = [json.loads(x["data"]) for x in c.execute("SELECT data FROM uni_users")]
        cfgs_by_id = {x["id"]: x for x in cfgs if "id" in x}
        metrics = _collect_live_metrics(cfgs_by_id, raw_usrs)
        usrs = []
        now_ts = int(time.time())
        for u in raw_usrs:
            m = metrics.get(u.get("name", ""), {})
            d_left, init_d, exp_at, c_at, u_at = _calc_validity(u, now_ts)
            if u.get("expires_at") is None or u.get("initial_days") is None:
                u["expires_at"], u["initial_days"], u["created_at"], u["updated_at"] = exp_at, init_d, c_at, u_at
                with db() as c_upd: c_upd.execute("REPLACE INTO uni_users VALUES (?,?)", (u["id"], json.dumps(u, ensure_ascii=False)))
            u["days"], u["initial_days"], u["created_str"], u["updated_str"] = d_left, init_d, _fmt_dt(c_at), _fmt_dt(u_at)
            u["online"] = bool(m.get("online", False))
            u["active_devices"] = int(m.get("active_devices", 0))
            u["active_ops"] = list(m.get("active_ops") or [])
            u["traffic_gb"] = float(m.get("traffic_gb", u.get("traffic_gb", 0.0)))
            usrs.append(u)
        cfgs.sort(key=lambda x: (x.get("country", ""), x.get("remark", "")))
        usrs.sort(key=lambda x: x.get("name", ""))
        dom = get_domain()
        return {"host": dom, "configs": cfgs, "users": usrs, "sync_code": f"https://{dom}:2096/api/app/sync"}

    @r.post("/api/users/{uid}/reset-traffic", dependencies=[Depends(check_auth)])
    def reset_usr_traffic(uid: str):
        with db() as c:
            row = c.execute("SELECT data FROM uni_users WHERE id=?", (uid,)).fetchone()
            if row:
                u = json.loads(row["data"])
                u["traffic_gb"] = 0.0
                c.execute("REPLACE INTO uni_users VALUES (?,?)", (uid, json.dumps(u, ensure_ascii=False)))
        return {"ok": True}

    @r.post("/api/configs", dependencies=[Depends(check_auth)])
    async def save_cfg(req: Request):
        d = await req.json()
        clean = sanitize_config(d)
        with db() as c:
            c.execute("REPLACE INTO uni_configs VALUES (?,?)", (clean["id"], json.dumps(clean, ensure_ascii=False)))
        return {"ok": True, "config": clean}

    @r.delete("/api/configs/{cid}", dependencies=[Depends(check_auth)])
    def del_cfg(cid: str):
        with db() as c:
            c.execute("DELETE FROM uni_configs WHERE id=?", (cid,))
        return {"ok": True}

    @r.post("/api/logos/upload", dependencies=[Depends(check_auth)])
    async def up_logo(file: UploadFile = File(...)):
        ext = Path(file.filename or "logo.png").suffix.lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            ext = ".png"
        fn = f"op_{secrets.token_hex(6)}{ext}"
        (LOGOS / fn).write_bytes(await file.read())
        return {"url": f"/logos/{fn}"}

    @r.post("/api/logos/delete", dependencies=[Depends(check_auth)])
    async def del_logo(req: Request):
        d = await req.json()
        u = str(d.get("url", ""))
        if u.startswith("/logos/"):
            p = LOGOS / Path(u).name
            if p.exists(): p.unlink()
        return {"ok": True}

    @r.post("/api/users", dependencies=[Depends(check_auth)])
    async def save_usr(req: Request):
        d = await req.json()
        uid = str(d.get("id") or secrets.token_hex(6))
        with db() as c:
            old = c.execute("SELECT data FROM uni_users WHERE id=?", (uid,)).fetchone()
            prev = json.loads(old["data"]) if old else {}
            now_ts = int(time.time())
            new_days = int(d.get("days") if d.get("days") is not None else 30)
            c_at = int(prev.get("created_at") or now_ts)
            old_rem, old_init, old_exp, _, _ = _calc_validity(prev, now_ts) if prev else (new_days, new_days, now_ts + new_days * 86400, now_ts, now_ts)
            exp_at = (now_ts + new_days * 86400) if (not prev or new_days != old_rem) else old_exp
            init_d = (new_days if not prev else max(old_init, new_days)) if (not prev or new_days != old_rem) else old_init
            usr = {
                "id": uid, "name": str(d.get("name") or "").strip(),
                "password": str(d.get("password") or prev.get("password") or ""),
                "phone": str(d.get("phone") or "").strip(), "limit": int(d.get("limit") or 2),
                "days": new_days, "initial_days": init_d, "expires_at": exp_at,
                "operators": list(d.get("operators") or []), "enabled": bool(prev.get("enabled", True)),
                "traffic_gb": float(prev.get("traffic_gb", 0.0)), "created_at": c_at, "updated_at": now_ts,
            }
            c.execute("REPLACE INTO uni_users VALUES (?,?)", (uid, json.dumps(usr, ensure_ascii=False)))
        return {"ok": True}

    @r.post("/api/users/{uid}/toggle", dependencies=[Depends(check_auth)])
    def tog_usr(uid: str):
        with db() as c:
            row = c.execute("SELECT data FROM uni_users WHERE id=?", (uid,)).fetchone()
            if row:
                u = json.loads(row["data"])
                u["enabled"] = not bool(u.get("enabled", True))
                c.execute("REPLACE INTO uni_users VALUES (?,?)", (uid, json.dumps(u, ensure_ascii=False)))
        return {"ok": True}

    @r.delete("/api/users/{uid}", dependencies=[Depends(check_auth)])
    def del_usr(uid: str):
        with db() as c:
            c.execute("DELETE FROM uni_users WHERE id=?", (uid,))
        return {"ok": True}

    @r.post("/api/login-bg/upload", dependencies=[Depends(check_auth)])
    async def up_login_bg(file: UploadFile = File(...)):
        from PIL import Image, ImageDraw, ImageFilter
        import io as _io
        raw = await file.read()
        for old in LOGOS.glob("hero_globe*"):
            old.unlink(missing_ok=True)
        for old in LOGOS.glob("login_bg*"):
            old.unlink(missing_ok=True)
        img = Image.open(_io.BytesIO(raw)).convert("RGBA")
        w, h = img.size
        if w > 1920:
            nh = int(h * (1920 / w))
            img = img.resize((1920, nh), Image.LANCZOS)
        out = LOGOS / "hero_globe.png"
        img.save(out, "PNG")
        return {"ok": True, "url": f"/logos/hero_globe.png?v={int(time.time())}"}

    @r.post("/api/login-bg/reset", dependencies=[Depends(check_auth)])
    async def reset_login_bg():
        for old in LOGOS.glob("hero_globe*"):
            old.unlink(missing_ok=True)
        return {"ok": True}

    @r.get("/api/backup/export", dependencies=[Depends(check_auth)])
    def exp_bkp():
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            if DB.exists(): z.write(DB, "panel.db")
            for f in LOGOS.glob("*"):
                if f.is_file(): z.write(f, f"logos/{f.name}")
        buf.seek(0)
        return StreamingResponse(buf, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=network5g_backup.zip"})


    @r.post("/api/backup/import", dependencies=[Depends(check_auth)])
    async def imp_bkp(file: UploadFile = File(...)):
        raw = await file.read()
        with zipfile.ZipFile(io.BytesIO(raw), "r") as z:
            if "panel.db" in z.namelist():
                DB.write_bytes(z.read("panel.db"))
            for n in z.namelist():
                if n.startswith("logos/") and not n.endswith("/"):
                    (LOGOS / Path(n).name).write_bytes(z.read(n))
        return {"ok": True}

    @r.post("/api/notifications", dependencies=[Depends(check_auth)])
    async def save_notif(req: Request):
        d = await req.json()
        target = str(d.get("target") or "ALL").strip()
        bonus_days = int(d.get("bonus_days") or 0)
        title = str(d.get("title") or "Anunț network5G+").strip()
        message = str(d.get("message") or "").strip()
        with db() as c:
            if bonus_days > 0:
                for row in c.execute("SELECT id, data FROM uni_users").fetchall():
                    u = json.loads(row["data"])
                    if target == "ALL" or u.get("id") == target:
                        now_ts = int(time.time())
                        d_left, init_d, exp_at, _, _ = _calc_validity(u, now_ts)
                        u["expires_at"] = max(now_ts, exp_at) + (bonus_days * 86400)
                        u["days"], u["initial_days"], u["updated_at"] = d_left + bonus_days, init_d + bonus_days, now_ts
                        c.execute("REPLACE INTO uni_users VALUES (?,?)", (row["id"], json.dumps(u, ensure_ascii=False)))
            if message:
                payload = {"id": f"n_{int(time.time())}", "title": title, "message": message, "type": "bonus" if bonus_days > 0 else "info", "ts": int(time.time())}
                c.execute("REPLACE INTO uni_notifs VALUES (?,?)", (target, json.dumps(payload, ensure_ascii=False)))
            elif d.get("clear"):
                c.execute("DELETE FROM uni_notifs WHERE target=?", (target,))
        return {"ok": True}


    def _load_exp_cfg():
        ef = BASE / "expiry_settings.json"
        cfg = json.loads(ef.read_text(encoding="utf-8")) if ef.exists() else {}
        if not cfg.get("webhook_secret"):
            cfg["webhook_secret"] = secrets.token_hex(12)
            ef.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        return {
            "enabled": bool(cfg.get("enabled", False)),
            "pay_mode": str(cfg.get("pay_mode") or "both").strip(),
            "amount": max(1, int(cfg.get("amount") or 1)),
            "unit": "hours" if str(cfg.get("unit")) == "hours" else "days",
            "pay_days": max(1, int(cfg.get("pay_days") or 30)),
            "pay_amount": str(cfg.get("pay_amount") or "50 RON").strip(),
            "pay_prefix": str(cfg.get("pay_prefix") if "pay_prefix" in cfg else "donatie").strip(),
            "pay_link": str(cfg.get("pay_link") or "").strip(),
            "qr_url": str(cfg.get("qr_url") or "").strip(),
            "webhook_secret": str(cfg.get("webhook_secret") or "").strip(),
            "warn_title": str(cfg.get("warn_title") or "⚠️ Abonament aproape expirat").strip(),
            "warn_msg": str(cfg.get("warn_msg") or "Salut {user}, abonamentul tău expiră în {timp}! Tarif: {suma} ({zile} zile). Detalii plată: {cod}").strip(),
            "expired_msg": str(cfg.get("expired_msg") or "Abonamentul tău a expirat! Contactează administratorul sau reînnoiește:").strip()
        }

    def _add_paid_days_to_user(u: dict, add_days: int) -> dict:
        now_ts = int(time.time())
        d_left, init_d, exp_at, c_at, _ = _calc_validity(u, now_ts)
        base_exp = max(now_ts, exp_at)
        new_exp = base_exp + (add_days * 86400)
        new_d_left = max(1, (new_exp - now_ts + 86399) // 86400)
        u["expires_at"] = new_exp
        u["days"] = new_d_left
        u["initial_days"] = max(init_d, new_d_left)
        u["enabled"] = True
        u["updated_at"] = now_ts
        return u

    @r.get("/api/expiry-settings", dependencies=[Depends(check_auth)])
    def get_expiry_settings():
        return _load_exp_cfg()

    @r.post("/api/expiry-settings", dependencies=[Depends(check_auth)])
    async def save_expiry_settings(req: Request):
        d = await req.json()
        cur = _load_exp_cfg()
        if d.get("reset_all"):
            data = {
                "enabled": False,
                "pay_mode": "both",
                "amount": 1,
                "unit": "days",
                "pay_days": 30,
                "pay_amount": "50 RON",
                "pay_prefix": "donatie",
                "pay_link": "",
                "qr_url": "",
                "webhook_secret": cur.get("webhook_secret") or secrets.token_hex(12),
                "warn_title": "⚠️ Abonament aproape expirat",
                "warn_msg": "Salut {user}, abonamentul tău expiră în {timp}! Tarif: {suma} ({zile} zile). Detalii plată: {cod}",
                "expired_msg": "Abonamentul tău a expirat! Contactează administratorul sau reînnoiește:"
            }
        else:
            data = {
                "enabled": bool(d.get("enabled", False)),
                "pay_mode": str(d.get("pay_mode") or "both").strip(),
                "amount": max(1, int(d.get("amount") or 1)),
                "unit": "hours" if str(d.get("unit")) == "hours" else "days",
                "pay_days": max(1, int(d.get("pay_days") or 30)),
                "pay_amount": str(d.get("pay_amount") or "50 RON").strip(),
            "pay_prefix": str(d.get("pay_prefix") if "pay_prefix" in d else cur.get("pay_prefix") or "donatie").strip(),
                "pay_link": str(d.get("pay_link") or "").strip(),
                "qr_url": str(d.get("qr_url") if "qr_url" in d else cur.get("qr_url") or "").strip(),
                "webhook_secret": cur.get("webhook_secret") or secrets.token_hex(12),
                "warn_title": str(d.get("warn_title") or "⚠️ Abonament aproape expirat").strip(),
                "warn_msg": str(d.get("warn_msg") or "").strip(),
                "expired_msg": str(d.get("expired_msg") or "").strip()
            }
        (BASE / "expiry_settings.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"ok": True}

    @r.post("/api/expiry-settings/upload-qr", dependencies=[Depends(check_auth)])
    async def upload_ropay_qr(file: UploadFile = File(...)):
        ext = Path(file.filename or "ropay_qr.png").suffix.lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            ext = ".png"
        fn = f"ropay_qr{ext}"
        (LOGOS / fn).write_bytes(await file.read())
        dom = get_domain()
        qr_link = f"https://{dom}:2096/logos/{fn}"
        cur = _load_exp_cfg()
        cur["qr_url"] = qr_link
        (BASE / "expiry_settings.json").write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"ok": True, "url": qr_link}

    @r.post("/api/users/{uid}/confirm-payment", dependencies=[Depends(check_auth)])
    async def confirm_user_payment(uid: str, req: Request):
        d = await req.json()
        cfg = _load_exp_cfg()
        add_days = max(1, int(d.get("days") or cfg["pay_days"]))
        with db() as c:
            row = c.execute("SELECT data FROM uni_users WHERE id=?", (uid,)).fetchone()
            if not row:
                raise HTTPException(404, "Utilizator inexistent")
            u = _add_paid_days_to_user(json.loads(row["data"]), add_days)
            c.execute("REPLACE INTO uni_users VALUES (?,?)", (uid, json.dumps(u, ensure_ascii=False)))
            c.execute("CREATE TABLE IF NOT EXISTS uni_notifs (target TEXT PRIMARY KEY, data TEXT)")
            exp_str = _fmt_dt(int(u.get("expires_at") or time.time()))
            pay_notif = {
                "id": f"paid_{int(time.time())}",
                "title": "✅ Reîncărcare Confirmată!",
                "message": f"Salut {u.get('name', '')}, plata ta a fost confirmată!\nZile adăugate: +{add_days} zile\nValabilitate totală: {u['days']} zile\nExpiră la: {exp_str}",
                "type": "bonus",
                "ts": int(time.time())
            }
            c.execute("REPLACE INTO uni_notifs VALUES (?,?)", (uid, json.dumps(pay_notif, ensure_ascii=False)))
        return {"ok": True, "days": u["days"], "name": u.get("name", ""), "expires_str": exp_str}

    @r.post("/api/payment/webhook")
    async def payment_webhook(req: Request):
        d = await req.json()
        cfg = _load_exp_cfg()
        if str(d.get("secret") or "").strip() != cfg["webhook_secret"]:
            raise HTTPException(403, "Cheie webhook invalidă")
        raw_text = f"{d.get('username', '')} {d.get('text', '')} {d.get('details', '')}"
        pfx = re.escape(cfg.get("pay_prefix") or "donatie")
        m = re.search(rf"{pfx}[\s_-]+([A-Za-z0-9_.-]+)", raw_text, re.IGNORECASE)
        target_user = (m.group(1) if m else str(d.get("username") or "")).strip()
        if not target_user:
            raise HTTPException(400, "Cod utilizator N5G-user negăsit")
        add_days = max(1, int(d.get("days") or cfg["pay_days"]))
        with db() as c:
            rows = c.execute("SELECT id, data FROM uni_users").fetchall()
            found = None
            for row in rows:
                u = json.loads(row["data"])
                if u.get("name", "").lower() == target_user.lower():
                    found = (row["id"], u)
                    break
            if not found:
                raise HTTPException(404, f"Utilizator {target_user} negăsit")
            uid, u = found
            u = _add_paid_days_to_user(u, add_days)
            c.execute("REPLACE INTO uni_users VALUES (?,?)", (uid, json.dumps(u, ensure_ascii=False)))
            c.execute("CREATE TABLE IF NOT EXISTS uni_notifs (target TEXT PRIMARY KEY, data TEXT)")
            exp_str = _fmt_dt(int(u.get("expires_at") or time.time()))
            pay_notif = {
                "id": f"paid_{int(time.time())}",
                "title": "✅ Reîncărcare Confirmată!",
                "message": f"Salut {u.get('name', '')}, plata ta a fost confirmată!\nZile adăugate: +{add_days} zile\nValabilitate totală: {u['days']} zile\nExpiră la: {exp_str}",
                "type": "bonus",
                "ts": int(time.time())
            }
            c.execute("REPLACE INTO uni_notifs VALUES (?,?)", (uid, json.dumps(pay_notif, ensure_ascii=False)))
        return {"ok": True, "user": u["name"], "days_added": add_days, "new_days": u["days"], "expires_str": exp_str}

    @r.get("/api/v1/operators")
    def public_ops():
        with db() as c:
            cfgs = [json.loads(x["data"]) for x in c.execute("SELECT data FROM uni_configs")]
        cfgs.sort(key=lambda x: (x.get("country", ""), x.get("remark", "")))
        return [{"id": x.get("id",""), "name": x.get("remark","Operator"), "country": x.get("country",""), "mode": x.get("protocol",""), "logo_url": x.get("logo","")} for x in cfgs]

    @r.post("/api/v1/session")
    async def legacy_app_session(req: Request):
        d = await req.json()
        uname = str(d.get("username") or "").strip()
        upass = str(d.get("password") or "").strip()
        op_id = str(d.get("operator_id") or "").strip()
        with db() as c:
            cfgs = {x["id"]: json.loads(x["data"]) for x in c.execute("SELECT id, data FROM uni_configs")}
            usrs = [json.loads(x["data"]) for x in c.execute("SELECT data FROM uni_users")]
        usr = next((u for u in usrs if u.get("name") == uname and u.get("password") == upass), None)
        if not usr:
            raise HTTPException(401, "Username sau parola incorecte")
        if not usr.get("enabled", True):
            raise HTTPException(403, "Cont dezactivat")
        allowed = usr.get("operators") or []
        if op_id and allowed and op_id not in allowed:
            raise HTTPException(403, "Operator neinclus in abonament")
        chosen = cfgs.get(op_id) or (cfgs.get(allowed[0]) if allowed else None)
        if not chosen:
            raise HTTPException(404, "Operator indisponibil")
        item = dict(chosen)
        if item.get("protocol", "").upper().startswith("SSH"):
            su = (item.get("ssh_user") or item.get("ssh_username") or "").strip()
            sp = (item.get("ssh_pass") or item.get("ssh_password") or "").strip()
            item["ssh_user"] = su if su else "EEUK"
            item["ssh_pass"] = sp if sp else "test"
        dev_id = str(d.get("device_id") or d.get("uuid") or _client_ip(req)).strip()
        _touch_uni_device(uname, dev_id)
        m = _collect_live_metrics(cfgs, [usr]).get(uname, {})
        act_dev = max(1, int(m.get("active_devices", 1)))
        return {
            "account": {"username": uname, "active_devices": act_dev, "max_devices": usr.get("limit", 2), "days_left": _calc_validity(usr)[0]},
            "profile": item
        }

    @r.get("/api/app/version")
    def get_app_ver():
        vf = BASE / "app_version.json"
        if vf.exists():
            return json.loads(vf.read_text(encoding="utf-8"))
        return {"version_code": 1, "version_name": "1.0", "apk_url": "", "notes": ""}

    @r.post("/api/app/version", dependencies=[Depends(check_auth)])
    async def set_app_ver(req: Request):
        d = await req.json()
        dom = get_domain()
        data = {
            "version_code": int(d.get("version_code") or 1),
            "version_name": str(d.get("version_name") or "1.0").strip(),
            "apk_url": str(d.get("apk_url") or f"https://{dom}:2096/logos/network5g-latest.apk").strip(),
            "notes": str(d.get("notes") or "Îmbunătățiri de viteză și stabilitate.").strip()
        }
        (BASE / "app_version.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return {"ok": True}

    @r.post("/api/app/upload-apk", dependencies=[Depends(check_auth)])
    async def up_apk(file: UploadFile = File(...)):
        out = LOGOS / "network5g-latest.apk"
        out.write_bytes(await file.read())
        dom = get_domain()
        return {"ok": True, "url": f"https://{dom}:2096/logos/network5g-latest.apk"}

    @r.post("/api/app/sync")
    @r.post("/api/v1/universal/session")
    async def app_sync(req: Request):
        d = await req.json()
        uname = str(d.get("username") or d.get("user") or "").strip()
        upass = str(d.get("password") or d.get("pass") or "").strip()
        with db() as c:
            cfgs = {x["id"]: json.loads(x["data"]) for x in c.execute("SELECT id, data FROM uni_configs")}
            usrs = [json.loads(x["data"]) for x in c.execute("SELECT data FROM uni_users")]
        usr = next((u for u in usrs if u.get("name") == uname and u.get("password") == upass), None)
        if not usr:
            raise HTTPException(401, "Utilizator sau parolă incorectă")
        if not usr.get("enabled", True):
            raise HTTPException(403, "Cont dezactivat")
        out_cfgs = []
        for oid in (usr.get("operators") or []):
            if oid in cfgs:
                item = dict(cfgs[oid])
                if item.get("protocol", "").upper().startswith("SSH"):
                    su = (item.get("ssh_user") or item.get("ssh_username") or "").strip()
                    sp = (item.get("ssh_pass") or item.get("ssh_password") or "").strip()
                    item["ssh_user"] = su if su else "EEUK"
                    item["ssh_pass"] = sp if sp else "test"
                out_cfgs.append(item)
        with db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS uni_notifs (target TEXT PRIMARY KEY, data TEXT)")
            n_ind = c.execute("SELECT data FROM uni_notifs WHERE target=?", (usr.get("id", ""),)).fetchone()
            n_all = c.execute("SELECT data FROM uni_notifs WHERE target='ALL'").fetchone()
        notif = json.loads(n_ind["data"]) if n_ind else (json.loads(n_all["data"]) if n_all else None)
        if n_ind and notif:
            with db() as c_del:
                c_del.execute("DELETE FROM uni_notifs WHERE target=?", (usr.get("id", ""),))
        now_ts = int(time.time())
        d_left, _, exp_at, _, _ = _calc_validity(usr, now_ts)
        rem_sec = max(0, int(exp_at - now_ts))
        exp_cfg = _load_exp_cfg()
        pay_mode = exp_cfg["pay_mode"]
        pay_link = exp_cfg["pay_link"]
        qr_url = exp_cfg["qr_url"]
        pfx_val = exp_cfg["pay_prefix"]
        pay_code = f"{pfx_val} {uname}" if pfx_val else uname
        pay_days = exp_cfg["pay_days"]
        pay_suma = exp_cfg["pay_amount"]

        def _fmt_pay_text(tpl: str, timp_v: str = "") -> str:
            t = (tpl.replace("{user}", uname)
                    .replace("{timp}", timp_v)
                    .replace("{cod}", pay_code)
                    .replace("{zile}", str(pay_days))
                    .replace("{suma}", pay_suma))
            extras = []
            if exp_cfg["enabled"]:
                if pay_mode in ("qr", "link", "both") and pay_code not in t:
                    extras.append(f"Detalii plată: {pay_code}")
                if pay_mode in ("qr", "both") and qr_url and qr_url not in t:
                    extras.append(f"Cod QR RoPay Salt Bank: {qr_url}")
                if pay_mode in ("link", "both") and pay_link and pay_link not in t:
                    extras.append(f"Link plată: {pay_link}")
            return (t + ("\n" + "\n".join(extras) if extras else "")).strip()

        if rem_sec <= 0 or d_left <= 0:
            raise HTTPException(403, _fmt_pay_text(exp_cfg["expired_msg"]))

        if not notif and exp_cfg["enabled"]:
            amt = exp_cfg["amount"]
            unit = exp_cfg["unit"]
            thresh_sec = amt * 3600 if unit == "hours" else amt * 86400
            if 0 < rem_sec <= thresh_sec:
                if rem_sec < 86400:
                    hrs_left = max(1, (rem_sec + 3599) // 3600)
                    timp_str = f"{hrs_left} ore" if hrs_left > 1 else "1 oră"
                    bucket = f"h{hrs_left}"
                else:
                    timp_str = f"{d_left} zile" if d_left > 1 else "1 zi"
                    bucket = f"d{d_left}"
                notif = {
                    "id": f"exp_{uname}_{bucket}",
                    "title": exp_cfg["warn_title"],
                    "message": _fmt_pay_text(exp_cfg["warn_msg"], timp_str),
                    "type": "warning"
                }
        dev_id = str(d.get("device_id") or _client_ip(req)).strip()
        _touch_uni_device(uname, dev_id)
        m = _collect_live_metrics(cfgs, [usr]).get(uname, {})
        act_dev = max(1, int(m.get("active_devices", 1)))
        return {"ok": True, "user": {"username": uname, "days_left": d_left, "limit": usr.get("limit", 2), "active_devices": act_dev, "traffic_gb": m.get("traffic_gb", 0.0)}, "notification": notif, "configs": out_cfgs, "networks": out_cfgs}

    _panel_dir = Path("/opt/network5g-panel")
    _domain_file = _panel_dir / ".panel_domain"
    _env_file = _panel_dir / ".env"
    _url_re = re.compile(r"^https?://[A-Za-z0-9.-]+(?::\d{1,5})?(?:/.*)?$")

    def _get_domain() -> str:
        if _domain_file.exists():
            txt = _domain_file.read_text(encoding="utf-8").strip()
            if txt:
                return txt.rstrip("/")
        env_val = os.getenv("PANEL_PUBLIC_URL", "").strip().rstrip("/")
        return env_val or f"https://{_get_public_host()}:2096"

    @r.get("/api/settings/domain", dependencies=[Depends(check_auth)])
    def api_get_domain():
        return {"domain": _get_domain()}

    @r.post("/api/settings/domain", dependencies=[Depends(check_auth)])
    async def api_set_domain(req: Request):
        body = await req.json()
        raw = str((body or {}).get("domain", "")).strip().rstrip("/")
        if not raw:
            raise HTTPException(status_code=400, detail="Domeniul/URL-ul este gol.")
        if not raw.startswith(("http://", "https://")):
            raw = f"https://{raw}"
        if not _url_re.match(raw):
            raise HTTPException(status_code=400, detail="Format invalid. Exemplu: https://domeniu.com")

        _panel_dir.mkdir(parents=True, exist_ok=True)
        _domain_file.write_text(raw + "\n", encoding="utf-8")

        lines = _env_file.read_text(encoding="utf-8").splitlines() if _env_file.exists() else []
        updated = False
        out = []
        for line in lines:
            if line.startswith("PANEL_PUBLIC_URL="):
                out.append(f"PANEL_PUBLIC_URL={raw}")
                updated = True
            else:
                out.append(line)
        if not updated:
            out.append(f"PANEL_PUBLIC_URL={raw}")
        _env_file.write_text("\n".join(out) + "\n", encoding="utf-8")
        return {"ok": True, "domain": raw}

    return r

