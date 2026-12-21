import base64, json, sqlite3
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

DB = "/opt/network5g-panel/panel.db"
PROTOS = {"vless", "vmess", "trojan", "shadowsocks", "ss", "hysteria2", "wireguard", "ssh"}

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS uni_profiles(id TEXT PRIMARY KEY, name TEXT, icon TEXT, proto TEXT, inbound TEXT, outbound TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS user_ops(username TEXT, op_id TEXT, PRIMARY KEY(username, op_id))")
    return c

def extract_auth(proto, link, user, pw):
    if proto in ("vless", "trojan") and "://" in link:
        return urlparse(link).username or pw
    if proto == "vmess" and link.startswith("vmess://"):
        try:
            raw = link[8:] + "=" * (-len(link[8:]) % 4)
            return json.loads(base64.b64decode(raw)).get("id", pw)
        except Exception:
            return pw
    return f"{user}:{pw}" if proto == "ssh" else pw

def make_router(req_adm):
    r = APIRouter()

    @r.post("/admin/api/universal/profile", dependencies=[Depends(req_adm)])
    async def save_profile(req: Request):
        d = await req.json()
        p = str(d.get("proto", "")).lower()
        if p not in PROTOS: raise HTTPException(400, "Protocol invalid")
        with db() as c:
            c.execute("REPLACE INTO uni_profiles VALUES(?,?,?,?,?,?)", (d["id"], d["name"], d.get("icon", ""), p, json.dumps(d.get("inbound", {})), json.dumps(d.get("outbound", {}))))
        return {"ok": True}

    @r.get("/admin/api/universal/profiles", dependencies=[Depends(req_adm)])
    def list_profiles():
        with db() as c:
            return [dict(x) for x in c.execute("SELECT id,name,icon,proto FROM uni_profiles ORDER BY name")]

    @r.post("/admin/api/universal/assign", dependencies=[Depends(req_adm)])
    async def assign(req: Request):
        d = await req.json()
        with db() as c:
            c.execute("DELETE FROM user_ops WHERE username=?", (d["username"],))
            c.executemany("INSERT INTO user_ops VALUES(?,?)", [(d["username"], o) for o in d.get("ops", [])])
        return {"ok": True}

    @r.post("/api/v1/universal/session")
    async def app_session(req: Request):
        d = await req.json()
        u, pw = str(d.get("username", "")), str(d.get("password", ""))
        with db() as c:
            if not c.execute("SELECT 1 FROM users WHERE username=? AND password=?", (u, pw)).fetchone():
                raise HTTPException(401, "User sau parola invalida")
            rows = c.execute("SELECT p.* FROM uni_profiles p JOIN user_ops o ON o.op_id=p.id WHERE o.username=? ORDER BY p.name", (u,)).fetchall()
        nets = []
        for x in rows:
            outb = json.loads(x["outbound"] or "{}")
            link = outb.get("link", "")
            nets.append({"id": x["id"], "name": x["name"], "icon": x["icon"], "proto": x["proto"], "link": link, "client_auth": extract_auth(x["proto"], link, u, pw)})
        return {"ok": True, "user": u, "networks": nets}

    @r.get("/universal", response_class=HTMLResponse)
    def uni_page():
        return open("/opt/network5g-panel/universal.html", encoding="utf-8").read()
    return r
