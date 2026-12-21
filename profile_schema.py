import json

PROTOCOL_FIELDS = {
    "VLESS": [
        "remarks", "address", "port", "uuid", "encryption",
        "flow", "transport", "host", "path", "finalmask",
        "security", "sni", "fingerprint", "alpn",
        "allow_insecure", "pinned_sha256", "verify_cert_name",
    ],
    "SSH-TLS-Payload": [
        "remarks", "ssh_host", "ssh_port", "udpgw_port",
        "udpgw_dns", "ssh_user", "auth_type", "ssh_pass",
        "tls_version", "sni", "payload",
    ],
}

DEFAULTS = {
    "port": 443, "encryption": "none", "transport": "ws",
    "security": "tls", "fingerprint": "chrome", "alpn": "http/1.1",
    "allow_insecure": False, "ssh_port": 443, "udpgw_port": 7100,
    "udpgw_dns": True, "auth_type": "Password", "tls_version": "DEFAULT",
}

def build_profile(protocol: str, data: dict) -> str:
    keys = PROTOCOL_FIELDS.get(protocol)
    if not keys:
        raise ValueError(f"Protocol necunoscut: {protocol}")
    out = {"protocol": protocol}
    for k in keys:
        out[k] = data.get(k, DEFAULTS.get(k, ""))
    return json.dumps(out, ensure_ascii=False)
