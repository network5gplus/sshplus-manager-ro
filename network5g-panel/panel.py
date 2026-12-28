from fastapi.staticfiles import StaticFiles
import hashlib, hmac, json, math, os, secrets, sqlite3, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
BASE = Path("/opt/network5g-panel")
(BASE / "logos").mkdir(parents=True, exist_ok=True)
DB, SSH_DB = BASE / "panel.db", Path("/root/usuarios.db")
ADM_U = os.environ.get("N5G_ADMIN_USER", "root")
ADM_P = os.environ.get("N5G_ADMIN_PASS", "root")
app = FastAPI(title="network5G+")
app.mount("/logos", StaticFiles(directory=str(BASE / "logos")), name="logos")
def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c
with db() as c:
    c.execute("CREATE TABLE IF NOT EXISTS admin_tokens (token TEXT PRIMARY KEY, created_at INT)")
    c.execute("CREATE TABLE IF NOT EXISTS nodes (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, backend TEXT, host TEXT, port INT, panel_url TEXT DEFAULT '', panel_cookie TEXT DEFAULT '', inbound_id INT DEFAULT 1)")
    c.execute("CREATE TABLE IF NOT EXISTS operators (id TEXT PRIMARY KEY, name TEXT, country TEXT, logo_url TEXT DEFAULT '', node_id INT, mode TEXT, sni TEXT DEFAULT '', proxy_host TEXT DEFAULT '', proxy_port INT DEFAULT 0, ws_path TEXT DEFAULT '', payload TEXT DEFAULT '', enabled INT DEFAULT 1)")
    c.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, pass_hash TEXT, xui_email TEXT DEFAULT '', max_devices INT DEFAULT 2, expires_at INT DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS user_devices (username TEXT, device_id TEXT, last_seen TEXT, PRIMARY KEY (username, device_id))")
def hpass(p: str, s: Optional[str] = None) -> str:
    s = s or secrets.token_hex(16)
    return s + "$" + hashlib.scrypt(p.encode(), salt=s.encode(), n=16384, r=8, p=1).hex()
def vpass(p: str, st: str) -> bool:
    return "$" in st and hmac.compare_digest(hpass(p, st.split("$", 1)[0]), st)
def req_adm(x_admin_token: str = Header(default="")):
    with db() as c:
        if not x_admin_token or not c.execute("SELECT 1 FROM admin_tokens WHERE token=?", (x_admin_token,)).fetchone():
            raise HTTPException(401, "Neautorizat")
def ssh_days(u: str) -> Optional[int]:
    r = subprocess.run(["chage", "-l", u], capture_output=True, text=True, check=False)
    for ln in r.stdout.splitlines():
        if "Account expires" in ln:
            v = ln.split(":", 1)[1].strip()
            if v.lower() == "never":
                return 999
            dt = datetime.strptime(v, "%b %d, %Y").replace(tzinfo=timezone.utc)
            return max(0, math.ceil((dt - datetime.now(timezone.utc)).total_seconds() / 86400))
    return None
def ssh_max(u: str, fb: int) -> int:
    if SSH_DB.exists():
        for ln in SSH_DB.read_text(encoding="utf-8", errors="ignore").splitlines():
            p = ln.split()
            if len(p) >= 2 and p[0] == u and p[1].isdigit():
                return int(p[1])
    return fb
def xui_read(node, email: str) -> Optional[dict]:
    if not node["panel_url"] or not node["panel_cookie"] or not email:
        return None
    u = f"{node['panel_url'].rstrip('/')}/panel/api/inbounds/get/{node['inbound_id']}"
    r = httpx.get(u, headers={"Cookie": f"3x-ui={node['panel_cookie']}"}, timeout=8.0)
    r.raise_for_status()
    st = json.loads((r.json().get("obj") or {}).get("settings", "{}"))
    for cl in st.get("clients", []):
        if cl.get("email") == email:
            if not cl.get("enable", False):
                return {"enabled": False, "days_left": 0}
            em = int(cl.get("expiryTime", 0))
            d = 999 if em == 0 else max(0, math.ceil(((em / 1000.0) - time.time()) / 86400))
            return {"enabled": True, "uuid": cl.get("id"), "flow": cl.get("flow", ""), "days_left": d}
    return None
class AdmIn(BaseModel):
    username: str; password: str
class NodeIn(BaseModel):
    name: str; backend: str; host: str; port: int
    panel_url: str = ""; panel_cookie: str = ""; inbound_id: int = 1
class OpIn(BaseModel):
    id: str; name: str; country: str; logo_url: str = ""; node_id: int; mode: str
    sni: str = ""; proxy_host: str = ""; proxy_port: int = 0; ws_path: str = ""; payload: str = ""; enabled: bool = True
class UsrIn(BaseModel):
    username: str; password: str; xui_email: str = ""; max_devices: int = 2; days: int = 30
class SessIn(BaseModel):
    username: str; password: str; device_id: str; operator_id: str
app.mount("/static", StaticFiles(directory="/opt/network5g-panel/static"), name="static")

@app.get("/", response_class=HTMLResponse)
def home():
    f = BASE / "index.html"
    return f.read_text(encoding="utf-8") if f.exists() else "<h1>network5G+</h1>"
@app.post("/admin/api/login")
def adm_login(b: AdmIn):
    if not (hmac.compare_digest(b.username, ADM_U) and hmac.compare_digest(b.password, ADM_P)):
        raise HTTPException(401, "Date incorecte")
    t = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("INSERT INTO admin_tokens VALUES (?,?)", (t, int(time.time())))
    return {"token": t}
@app.get("/admin/api/overview", dependencies=[Depends(req_adm)])
def adm_over():
    with db() as c:
        nodes = [dict(r) for r in c.execute("SELECT id,name,backend,host,port,panel_url,inbound_id FROM nodes")]
        ops = [dict(r) for r in c.execute("SELECT * FROM operators ORDER BY country,name")]
        users = []
        for u in c.execute("SELECT username,xui_email,max_devices,expires_at FROM users ORDER BY username"):
            cnt = c.execute("SELECT COUNT(*) FROM user_devices WHERE username=?", (u["username"],)).fetchone()[0]
            d = 999 if u["expires_at"] == 0 else max(0, math.ceil((u["expires_at"] - time.time()) / 86400))
            users.append({"username": u["username"], "max_devices": u["max_devices"], "active_devices": cnt, "days_left": d})
    return {"nodes": nodes, "operators": ops, "users": users}
@app.post("/admin/api/nodes", dependencies=[Depends(req_adm)])
def add_node(b: NodeIn):
    with db() as c:
        c.execute("INSERT INTO nodes (name,backend,host,port,panel_url,panel_cookie,inbound_id) VALUES (?,?,?,?,?,?,?)", (b.name, b.backend, b.host, b.port, b.panel_url, b.panel_cookie, b.inbound_id))
    return {"ok": True}
@app.post("/admin/api/operators/{oid}/toggle", dependencies=[Depends(req_adm)])
def tog_op(oid: str):
    with db() as c:
        c.execute("UPDATE operators SET enabled=1-enabled WHERE id=?", (oid,))
    return {"ok": True}
@app.post("/admin/api/operators", dependencies=[Depends(req_adm)])
def add_op(b: OpIn):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO operators VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (b.id.strip(), b.name.strip(), b.country.strip().upper(), b.logo_url.strip(), b.node_id, b.mode, b.sni, b.proxy_host, b.proxy_port, b.ws_path, b.payload, 1 if b.enabled else 0))
    return {"ok": True}
@app.post("/admin/api/users", dependencies=[Depends(req_adm)])
def add_usr(b: UsrIn):
    exp = 0 if b.days <= 0 else int(time.time()) + b.days * 86400
    with db() as c:
        c.execute("INSERT OR REPLACE INTO users VALUES (?,?,?,?,?)", (b.username.strip(), hpass(b.password), b.xui_email.strip(), b.max_devices, exp))
    return {"ok": True}
@app.delete("/admin/api/users/{u}/devices", dependencies=[Depends(req_adm)])
def rst_dev(u: str):
    with db() as c:
        c.execute("DELETE FROM user_devices WHERE username=?", (u,))
    return {"ok": True}
@app.get("/api/v1/operators_old")
def list_ops():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT o.id,o.name,o.country,o.logo_url,n.backend FROM operators o JOIN nodes n ON o.node_id=n.id WHERE o.enabled=1 ORDER BY o.country,o.name")]
@app.post("/api/v1/session_old")
def app_sess(q: SessIn):
    with db() as c:
        u = c.execute("SELECT * FROM users WHERE username=?", (q.username,)).fetchone()
        if not u or not vpass(q.password, u["pass_hash"]):
            raise HTTPException(401, "Username sau parola incorecte")
        op = c.execute("SELECT o.*,n.backend,n.host,n.port,n.panel_url,n.panel_cookie,n.inbound_id FROM operators o JOIN nodes n ON o.node_id=n.id WHERE o.id=? AND o.enabled=1", (q.operator_id,)).fetchone()
        if not op:
            raise HTTPException(404, "Retea indisponibila")
    days = 999 if u["expires_at"] == 0 else max(0, math.ceil((u["expires_at"] - time.time()) / 86400))
    mdev, extra = int(u["max_devices"]), {}
    if op["backend"] == "ssh":
        sd = ssh_days(q.username)
        days = sd if sd is not None else days
        mdev = ssh_max(q.username, mdev)
    elif op["backend"] == "3xui":
        xr = xui_read(op, u["xui_email"] or q.username)
        if xr is not None:
            if not xr["enabled"]:
                raise HTTPException(403, "Cont dezactivat in 3x-ui")
            days, extra = xr["days_left"], {"uuid": xr["uuid"], "flow": xr["flow"]}
    with db() as c:
        uo = c.execute("SELECT ops FROM user_ops WHERE username=?", (q.username,)).fetchone()
    if uo and uo[0].strip():
        allowed = {x.strip() for x in uo[0].split(",") if x.strip()}
        if q.operator_id not in allowed:
            raise HTTPException(403, "Operator neinclus in abonament")
    if days <= 0:
        raise HTTPException(403, "Abonament expirat")
    now = datetime.now(timezone.utc).isoformat()
    with db() as c:
        ex = {r[0] for r in c.execute("SELECT device_id FROM user_devices WHERE username=?", (q.username,))}
        if q.device_id not in ex and len(ex) >= mdev:
            raise HTTPException(403, f"Limita de {mdev} dispozitive atinsa")
        c.execute("INSERT OR REPLACE INTO user_devices VALUES (?,?,?)", (q.username, q.device_id, now))
        act = len(ex | {q.device_id})
    return {
        "account": {"username": q.username, "active_devices": act, "max_devices": mdev, "days_left": days},
        "profile": {"backend": op["backend"], "mode": op["mode"], "host": op["host"], "port": op["port"], "sni": op["sni"], "proxy_host": op["proxy_host"], "proxy_port": op["proxy_port"], "ws_path": op["ws_path"], "payload": op["payload"], **extra},
    }
import base64, re
class LogoIn(BaseModel):
    op_id: str; data_url: str
@app.post("/admin/api/logos", dependencies=[Depends(req_adm)])
def up_logo(b: LogoIn):
    oid = re.sub(r"[^a-zA-Z0-9_-]", "", b.op_id.strip())
    if not oid or "," not in b.data_url:
        raise HTTPException(400, "Date invalide")
    head, raw = b.data_url.split(",", 1)
    ext = "webp" if "webp" in head else ("jpg" if "jpeg" in head or "jpg" in head else "png")
    out = BASE / "logos" / f"{oid}.{ext}"
    out.write_bytes(base64.b64decode(raw))
    return {"url": f"/logos/{oid}.{ext}?v={int(time.time())}"}
import client_routes; app.include_router(client_routes.make_router(req_adm))
import universal_routes; app.include_router(universal_routes.make_router(req_adm))
