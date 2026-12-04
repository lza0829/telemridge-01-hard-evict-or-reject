#!/usr/bin/env python3
"""As-found baseline probe against the SHIPPED app (pre-fix). Stdlib only."""
import json, urllib.request, urllib.error, urllib.parse, sys, time

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:13101/api"

def call(method, path, body=None):
    url = BASE + urllib.parse.quote(path, safe="/?=&")
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

def fp(rows):
    # seq-set fingerprint over buffer strip rows (all statuses returned by /入缓条)
    s = sorted((r["device_id"], r["seq"]) for r in rows)
    return s

print("== set hard_water=5, backpressure=丢弃 (shipped default mode) ==")
print(call("POST", "/策略页", {"hard_water": 5, "backpressure": "丢弃"}))
w0 = call("GET", "/水位读")[1]
print("watermark pre:", w0)
strip0 = call("GET", "/入缓条")[1]
print("strip members (id desc, first 12):", [(r["device_id"], r["seq"], r["payload"], r["status"]) for r in strip0[:12]])

# Seed already inserted 5 device-1 rows seq1..5 => depth active = 5 == hard.
print("== write 硬水甲 at hard (payload len deliberately) ==")
hw = "硬水甲·HARD-A-0001"
print("payload len:", len(hw))
st, resp = call("POST", "/入缓条", {"device_id": 1, "payload": hw})
print("ingest status", st, "resp:", json.dumps(resp, ensure_ascii=False))

w1 = call("GET", "/水位读")[1]
strip1 = call("GET", "/入缓条")[1]
print("watermark post:", w1)
ids_before = {(r["device_id"], r["seq"]) for r in strip0}
ids_after = {(r["device_id"], r["seq"]) for r in strip1}
print("member set changed?:", ids_before != ids_after)
print("new payload present in strip?:", any(r["payload"] == hw for r in strip1))
evs = call("GET", "/事件")[1]
print("recent events:", [(e["id"], e["kind"], e["detail"]) for e in evs[:6]])

print("== now try mode 拒收 ==")
print(call("POST", "/策略页", {"backpressure": "拒收"}))
st, resp = call("POST", "/入缓条", {"device_id": 1, "payload": "硬水甲-拒收臂"})
print("ingest status", st, "resp:", json.dumps(resp, ensure_ascii=False))
print("== does mode 挤旧 exist? ==")
st, resp = call("POST", "/策略页", {"backpressure": "挤旧"})
print("set 挤旧 ->", st, resp)
