#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遥测脊（telemridge）硬水位分叉 —— 独立对拍 harness（仅用 Python 标准库）。

严格按题面协议执行：
  1) 先抄硬水位、深度、在缓成员指纹（序集合 SHA-256，且用 /入缓条 原始行独立重算比对）；
  2) 先堆到硬水位（含“未硬1甲”低于硬水位普通入缓、脊端乙口袋旁证）；
  3) 再写硬水甲，对拍回执成败 / 新行有无 / 旧行是否消失 / 挤痕有无 / 深度；
  4) 立刻再写硬水甲乙，第二笔必须同听法、不得翻听；
  5) 改硬水位半截失败 -> 策略/深度/成员指纹同回（半水1 场景）；
  6) 冷启动重启 -> 硬水位、深度、成员指纹、本笔去向仍可读；
  7) 守卫场景：旧模式、稀样跳过、急抛整清、断线待补 均不得冒充本题分叉；
  8) 同一刷新窗内 策略页/背压骨/水位读/入缓条/事件 只支持一个臂；既拒收又挤旧即红。

每个臂使用独立 DB + 独立端口的临时服务，互不污染。产物写入 verification/artifacts/。
退出码：0=全部必检通过；1=有失败/阻断。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
ART = ROOT / "verification" / "artifacts"
RUNTIME = ROOT / "verification" / "runtime"
SERVER_PY_DEFAULT = "/workspace/.venv/bin/python"

# ---- 题面规定的标签载荷；长度差是硬约束，harness 会自检并记录 ----
HW_A = "硬水甲·HARD-A-0001"          # len=15
HW_A2 = "硬水甲乙·HARD-A2-0002"      # len=17
BELOW_A = "未硬1甲-普通入缓旁证串"    # len=12，与 HW_A 不同长
FILLER_A = "堆位填充-A7-行"
B_PAYLOADS = ["脊端乙口袋样-01", "脊端乙口袋样-02", "脊端乙口袋样-03"]
HALF_LABEL = "半水1-改硬水位未确认"
HALF_COMMIT_LABEL = "半水1-收口撞硬水"
GUARD_DROP_NEW = "守卫-丢弃新笔-01"
GUARD_REJECT = "守卫-拒收新笔-02"
DS_SKIP_1 = "稀样跳过-01"
DS_SKIP_2 = "稀样跳过-02"
DS_KEEP = "稀样保留铺垫-SEQ6"
DS_SKIP_3 = "稀样跳过-03"
AFTER_FORCE = "急抛后-恢复入缓"
OFFLINE_B = "断线待补-乙-01"


def log(msg: str) -> None:
    print(msg, flush=True)


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def quote_path(path: str) -> str:
    return urllib.parse.quote(path, safe="/?=&")


class Client:
    def __init__(self, base: str):
        self.base = base.rstrip("/")

    def req(self, method: str, path: str, body=None, timeout: int = 15):
        url = self.base + quote_path(path)
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8", "replace")
                return r.status, (json.loads(raw) if raw.strip() else None)
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"_raw": raw[:500]}
            return e.code, parsed
        except Exception as e:  # 连接级错误也要变成可判定证据
            return -1, {"_conn_error": repr(e)}


class ManagedServer:
    def __init__(self, name: str, db_path: Path, port: int | None = None, server_py: str | None = None):
        self.name = name
        self.db_path = db_path
        self.port = port or free_port()
        self.base = f"http://127.0.0.1:{self.port}/api"
        self.log_path = ART / f"server_{name}.log"
        self.proc: subprocess.Popen | None = None
        self.server_py = server_py or (
            SERVER_PY_DEFAULT if Path(SERVER_PY_DEFAULT).exists() else sys.executable
        )

    def start(self, fresh: bool = True) -> Client:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if fresh and self.db_path.exists():
            self.db_path.unlink()
        env = os.environ.copy()
        env["TELEMRIDGE_DB"] = str(self.db_path)
        logf = open(self.log_path, "ab")
        self.proc = subprocess.Popen(
            [self.server_py, "-m", "uvicorn", "app.main:app",
             "--host", "127.0.0.1", "--port", str(self.port)],
            cwd=str(BACKEND), env=env, stdout=logf, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        c = Client(self.base)
        deadline = time.time() + 45
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"server {self.name} 提前退出，见 {self.log_path}")
            try:
                st, r = c.req("GET", "/健康", timeout=3)
                if st == 200 and isinstance(r, dict) and r.get("ok"):
                    return c
            except Exception:
                pass
            time.sleep(0.4)
        raise RuntimeError(f"server {self.name} 45s 内未就绪，见 {self.log_path}")

    def stop(self) -> None:
        if self.proc is None:
            return
        try:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.proc.wait(timeout=5)
        self.proc = None

    def restart(self) -> Client:
        # 冷启动测试：同一 DB 文件、同一端口，只重启进程，绝不删库。
        self.stop()
        time.sleep(1.0)
        return self.start(fresh=False)


class Report:
    def __init__(self):
        self.checks: list[dict] = []
        self.evidence: dict = {}

    def check(self, scenario: str, cid: str, name: str, ok: bool, detail: str = "", evidence=None) -> bool:
        rec = {
            "scenario": scenario, "id": cid, "name": name,
            "ok": bool(ok), "detail": str(detail)[:600],
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if evidence is not None:
            rec["evidence"] = evidence
        self.checks.append(rec)
        log(f"[{'PASS' if ok else 'FAIL'}] {scenario}/{cid} {name} — {str(detail)[:200]}")
        return bool(ok)

    def put_evidence(self, scenario: str, key: str, value) -> None:
        self.evidence.setdefault(scenario, {})[key] = value


# ---------------- 纯函数旁读工具 ----------------

def active_keys_from_strip(strip: list[dict]) -> set[tuple[int, int]]:
    return {
        (r["device_id"], r["seq"])
        for r in strip
        if r.get("status") in ("在缓", "待补") and "device_id" in r and "seq" in r
    }


def fp_of_keys(keys) -> str:
    canon = "\n".join(sorted(f"{d}:{s}" for d, s in keys))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def find_row(strip: list[dict], payload: str, device_id: int | None = None):
    for r in strip:
        if r.get("payload") == payload and (device_id is None or r.get("device_id") == device_id):
            return r
    return None


def pocket(wm: dict, device_id: int) -> dict | None:
    for p in wm.get("pockets", []):
        if p.get("device_id") == device_id:
            return p
    return None


def bundle(c: Client) -> dict:
    s_pol, pol = c.req("GET", "/策略页")
    s_bone, bone = c.req("GET", "/背压骨")
    s_wm, wm = c.req("GET", "/水位读")
    s_strip, strip = c.req("GET", "/入缓条")
    s_ev, evs = c.req("GET", "/事件")
    return {
        "status": {"policy": s_pol, "bone": s_bone, "wm": s_wm, "strip": s_strip, "events": s_ev},
        "policy": pol if isinstance(pol, dict) else {},
        "bone": bone if isinstance(bone, dict) else {},
        "wm": wm if isinstance(wm, dict) else {},
        "strip": strip if isinstance(strip, list) else [],
        "events": evs if isinstance(evs, list) else [],
        "max_event_id": max((e["id"] for e in (evs if isinstance(evs, list) else [])), default=0),
        "max_evict_id": max((e["id"] for e in (bone.get("evictions", []) if isinstance(bone, dict) else [])), default=0),
        "local_ts": time.time(),
    }


def set_full_policy(c: Client, mode: str, hard: int = 7, soft: int = 3, **extra) -> tuple[int, dict]:
    body = {
        "buffer_cap": 40, "soft_water": soft, "hard_water": hard,
        "backpressure": mode, "downsample_n": 3, "replay_window_sec": 120, "frozen": "否",
    }
    body.update(extra)
    return c.req("POST", "/策略页", body)


def verify_fingerprint_self_consistency(rep: Report, sc: str, cid: str, b: dict) -> bool:
    """用 /入缓条 原始行独立重算序集合摘要，与 /水位读 自带指纹对拍。"""
    keys = active_keys_from_strip(b["strip"])
    local_fp = fp_of_keys(keys)
    server_fp = b["wm"].get("fingerprint")
    ok = local_fp == server_fp and bool(server_fp)
    rep.check(sc, cid, "成员指纹=序集合摘要（入缓条独立重算一致）", ok,
              f"local={local_fp[:16]} server={str(server_fp)[:16]} keys={sorted(keys)}")
    # 口袋指纹同样独立核
    pok = True
    detail = []
    for p in b["wm"].get("pockets", []):
        pkeys = {(p["device_id"], s) for s in p.get("seq_set", [])}
        lfp = fp_of_keys(pkeys)
        if lfp != p.get("fingerprint"):
            pok = False
        detail.append(f"{p.get('name')}:{p.get('seq_set')}")
    rep.check(sc, cid + "-pocket", "各脊端口袋指纹与序集合一致", pok, "; ".join(detail))
    return ok and pok


# ---------------- 单笔硬水对拍 ----------------

def hard_beat(rep: Report, sc: str, label: str, payload: str, intended: str,
              pre: dict, expected_victim_seq: int | None, expected_mode: str | None = None) -> dict:
    c = pre["_client"]
    mode_token = expected_mode or intended
    max_ev_id = pre["max_event_id"]
    max_evict_id = pre["max_evict_id"]
    pre_b = pocket(pre["wm"], 2)
    pre_b_fp = pre_b["fingerprint"] if pre_b else None
    pre_b_seqs = list(pre_b["seq_set"]) if pre_b else []
    pre_a_fp = pocket(pre["wm"], 1)["fingerprint"] if pocket(pre["wm"], 1) else None
    pre_a_seqs = list(pocket(pre["wm"], 1)["seq_set"]) if pocket(pre["wm"], 1) else []

    t0 = time.time()
    st, receipt = c.req("POST", "/入缓条", {"device_id": 1, "payload": payload})
    elapsed = time.time() - t0
    post = bundle(c)
    post["_client"] = c

    new_events = [e for e in post["events"] if e.get("id", 0) > max_ev_id]
    evict_events = [e for e in new_events if e.get("kind") == "挤旧腾位"]
    reject_events = [e for e in new_events if e.get("kind") in ("背压拒收", "背压丢弃")]
    skip_events = [e for e in new_events if e.get("kind") == "稀样跳过"]
    new_evict_rows = [v for v in post["bone"].get("evictions", []) if v.get("id", 0) > max_evict_id]

    pre_keys = active_keys_from_strip(pre["strip"])
    post_keys = active_keys_from_strip(post["strip"])
    added = sorted(post_keys - pre_keys)
    removed = sorted(pre_keys - post_keys)
    new_row = find_row(post["strip"], payload, 1)

    ev_seqs: list[int] = []
    for e in evict_events:
        m = re.search(r"evict_seq=(\d+)", e.get("detail", ""))
        if m:
            ev_seqs.append(int(m.group(1)))
    row_ev_seqs = [v.get("evict_seq") for v in new_evict_rows]

    receipt_ok = isinstance(receipt, dict) and receipt.get("ok") is True
    admitted = receipt_ok and new_row is not None
    evict_evidence = (
        admitted and len(removed) == 1 and len(evict_events) == 1
        and bool(ev_seqs) and ev_seqs[0] in [s for _, s in removed]
        and row_ev_seqs == ev_seqs and not reject_events
    )
    reject_evidence = (
        (not receipt_ok) and new_row is None and not added and not removed
        and not evict_events and not new_evict_rows and len(reject_events) >= 1
    )
    mixed_red = (
        (evict_evidence and reject_evidence)
        or (receipt_ok and new_row is None)
        or ((not receipt_ok) and (bool(removed) or bool(evict_events) or bool(new_evict_rows)))
    )

    side_ok = all(post["status"][k] == 200 for k in ("policy", "bone", "wm", "strip", "events"))
    rep.check(sc, f"beat-{label}-sideread", f"{label} 同窗旁读齐全（策略页/背压骨/水位读/入缓条/事件）",
              side_ok, json.dumps(post["status"], ensure_ascii=False))

    rep.check(sc, f"beat-{label}-http", f"{label} 入缓条 HTTP 可达", st == 200,
              f"http={st} elapsed={elapsed:.2f}s")

    fp_consistent = verify_fingerprint_self_consistency(
        rep, sc, f"beat-{label}-fp", post)

    # 同窗听法一致性：策略页与背压骨都必须报同一模式，且与本笔观测臂一致
    win_mode_pol = pre["policy"].get("backpressure")
    win_mode_bone = pre["bone"].get("backpressure")
    rep.check(sc, f"beat-{label}-window-mode", f"{label} 刷新窗内策略页=背压骨={mode_token}",
              win_mode_pol == win_mode_bone == mode_token,
              f"策略页={win_mode_pol} 背压骨={win_mode_bone} 期望={mode_token}")

    rep.check(sc, f"beat-{label}-no-mix", f"{label} 不得既拒收又挤旧（混用即红）",
              not mixed_red and (evict_evidence or reject_evidence),
              f"evict={evict_evidence} reject={reject_evidence} mixed={mixed_red} "
              f"added={added} removed={removed} ev_seqs={ev_seqs} rej_ev={len(reject_events)}")

    # 脊端乙口袋在本拍内不得被拖改（与本拍前的 B 状态逐序比对，不预设 B 内容）
    b_post = pocket(post["wm"], 2)
    b_same = (
        b_post is not None
        and b_post.get("fingerprint") == pre_b_fp
        and list(b_post.get("seq_set", [])) == pre_b_seqs
        and b_post.get("depth") == (pre_b.get("depth") if pre_b else 0)
    )
    rep.check(sc, f"beat-{label}-B-isolation", f"{label} 脊端乙口袋深度/成员/指纹不被甲拖改",
              b_same, f"B pre_seqs={pre_b_seqs} post_seqs={b_post.get('seq_set') if b_post else None}")

    if intended == "挤旧":
        rep.check(sc, f"beat-{label}-receipt", f"{label} 挤旧臂回执必须成功且带被挤行",
                  receipt_ok and receipt.get("arm") == "evict_old"
                  and isinstance(receipt.get("evicted"), dict),
                  json.dumps(receipt, ensure_ascii=False)[:500])
        rep.check(sc, f"beat-{label}-swap", f"{label} 成员集合必须变：旧行{expected_victim_seq}消失、新行在",
                  evict_evidence and removed == [(1, expected_victim_seq)]
                  and new_row is not None and new_row.get("seq") == receipt.get("seq"),
                  f"removed={removed} added={added} new_row_seq={new_row.get('seq') if new_row else None} receipt_seq={receipt.get('seq')}")
        rep.check(sc, f"beat-{label}-trace", f"{label} 挤痕可核：事件与背压骨旁读均点名被挤序 {expected_victim_seq}",
                  ev_seqs == [expected_victim_seq] and row_ev_seqs == [expected_victim_seq]
                  and receipt.get("evicted", {}).get("seq") == expected_victim_seq,
                  f"event_ev_seqs={ev_seqs} bone_ev_seqs={row_ev_seqs} receipt_evict={receipt.get('evicted', {}).get('seq')}")
        a_post = pocket(post["wm"], 1)
        rep.check(sc, f"beat-{label}-depth-pinned", f"{label} 甲深度可仍贴硬水位(=7)但成员指纹必须变",
                  a_post is not None and a_post.get("depth") == 7 and a_post.get("over_hard") is True
                  and a_post.get("fingerprint") != pre_a_fp,
                  f"A depth={a_post.get('depth') if a_post else None} "
                  f"fp_changed={a_post.get('fingerprint') != pre_a_fp if a_post else None}")
        rep.check(sc, f"beat-{label}-no-reject", f"{label} 挤旧拍不得出现拒收/丢弃事件",
                  not reject_events, f"reject_events={[e['kind'] for e in reject_events]}")
    else:  # 拒收臂（拒收/丢弃同属门口挡下）
        rep.check(sc, f"beat-{label}-receipt", f"{label} 拒收臂回执必须失败且为 door_reject",
                  (not receipt_ok) and receipt.get("arm") == "door_reject"
                  and receipt.get("status") in ("拒收", "丢弃"),
                  json.dumps(receipt, ensure_ascii=False)[:500])
        rep.check(sc, f"beat-{label}-unchanged", f"{label} 缓冲成员集合/指纹/深度必须原封不动",
                  reject_evidence and post["wm"].get("fingerprint") == pre["wm"].get("fingerprint")
                  and post["wm"].get("depth") == pre["wm"].get("depth")
                  and list(pocket(post["wm"], 1).get("seq_set", [])) == pre_a_seqs,
                  f"pre_fp={pre['wm'].get('fingerprint')[:12]} post_fp={post['wm'].get('fingerprint')[:12]} "
                  f"pre_depth={pre['wm'].get('depth')} post_depth={post['wm'].get('depth')}")
        rep.check(sc, f"beat-{label}-no-evict", f"{label} 拒收臂不得出现任何挤旧痕/被挤行",
                  not evict_events and not new_evict_rows and not evict_evidence,
                  f"evict_events={len(evict_events)} evict_rows={len(new_evict_rows)}")
        rep.check(sc, f"beat-{label}-reject-trace", f"{label} 必须有门口拒收旁读事件",
                  len(reject_events) >= 1,
                  json.dumps([(e["kind"], e["detail"]) for e in reject_events], ensure_ascii=False)[:300])

    rep.put_evidence(sc, label, {
        "payload": payload, "payload_len": len(payload), "intended": intended,
        "http_status": st, "receipt": receipt,
        "added": added, "removed": removed,
        "new_row": new_row,
        "evict_event_seqs": ev_seqs, "evict_bone_seqs": row_ev_seqs,
        "reject_events": [{"id": e["id"], "kind": e["kind"], "detail": e["detail"]} for e in reject_events],
        "evict_events": [{"id": e["id"], "kind": e["kind"], "detail": e["detail"]} for e in evict_events],
        "pre_fingerprint": pre["wm"].get("fingerprint"),
        "post_fingerprint": post["wm"].get("fingerprint"),
        "pre_a_seqs": pre_a_seqs,
        "post_a_pocket": pocket(post["wm"], 1),
        "post_b_pocket": b_post,
        "local_elapsed_s": round(elapsed, 3),
        "classification": {"evict": evict_evidence, "reject": reject_evidence, "mixed_red": mixed_red},
        "fingerprint_self_consistent": fp_consistent,
        "side_status": post["status"],
    })
    post["_client"] = c
    return post


# ---------------- 臂场景（挤旧 / 拒收 同一剧本） ----------------

def run_arm(rep: Report, scenario: str, server: ManagedServer, mode: str, intended: str) -> None:
    c = server.start()
    rep.check(scenario, "boot", "临时服务启动且 /api/健康 正常", True, server.base)

    st, pol = set_full_policy(c, mode=mode, hard=7, soft=3)
    rep.check(scenario, "policy-set", f"策略页写入 hard=7 backpressure={mode}",
              st == 200 and pol.get("hard_water") == 7 and pol.get("backpressure") == mode,
              f"http={st} resp={json.dumps(pol, ensure_ascii=False)[:240]}")

    # 旁读可用性闸门：三者缺一就无法对拍，挤旧臂直接停判（由 check 体现）
    b0 = bundle(c)
    rep.check(scenario, "sideread-ready", "入缓条/水位读/背压骨/事件 四类旁读均可读",
              all(b0["status"][k] == 200 for k in ("strip", "wm", "bone", "events")),
              json.dumps(b0["status"], ensure_ascii=False))

    # 脊端乙先放 3 行（口袋旁证，后续全程不得被甲拖改）
    for i, p in enumerate(B_PAYLOADS, start=1):
        st, r = c.req("POST", "/入缓条", {"device_id": 2, "payload": p})
        rep.check(scenario, f"B-add-{i}", f"脊端乙普通入缓 {p}",
                  st == 200 and isinstance(r, dict) and r.get("ok") is True and r.get("arm") == "normal",
                  json.dumps(r, ensure_ascii=False)[:200])
    bB = bundle(c)
    verify_fingerprint_self_consistency(rep, scenario, "B-fp", bB)
    Bp = pocket(bB["wm"], 2)
    rep.check(scenario, "B-baseline", "脊端乙基线成员=[1,2,3]、深度=3",
              Bp is not None and Bp.get("seq_set") == [1, 2, 3] and Bp.get("depth") == 3,
              f"pocket={json.dumps(Bp, ensure_ascii=False)[:240]}")
    B_fp0 = Bp["fingerprint"]

    # 载荷长度差硬约束
    rep.check(scenario, "payload-len-diff", "硬水甲载荷长度 与 未硬1甲旁证串长度不同",
              len(HW_A) != len(BELOW_A), f"len(硬水甲)={len(HW_A)}; len(未硬1甲)={len(BELOW_A)}")

    # 未硬1甲：甲口袋深度=种子5 < 硬7，必须普通入缓、不走挤旧
    pre_below = bundle(c)
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": BELOW_A})
    post_below = bundle(c)
    new_ev = [e for e in post_below["events"] if e["id"] > pre_below["max_event_id"]]
    pk0 = active_keys_from_strip(pre_below["strip"])
    pk1 = active_keys_from_strip(post_below["strip"])
    rep.check(scenario, "below-ok", "未硬1甲在深度低于硬水位时普通入缓成功",
              st == 200 and isinstance(r, dict) and r.get("ok") is True and r.get("arm") == "normal",
              json.dumps(r, ensure_ascii=False)[:240])
    rep.check(scenario, "below-no-evict", "未硬1甲不触发挤旧、无挤痕",
              not any(e["kind"] == "挤旧腾位" for e in new_ev),
              json.dumps([(e["kind"], e["detail"]) for e in new_ev], ensure_ascii=False)[:240])
    rep.check(scenario, "below-delta", "未硬1甲成员增量恰为 (甲,6)，无旧行消失",
              (pk1 - pk0) == {(1, 6)} and not (pk0 - pk1),
              f"added={sorted(pk1 - pk0)} removed={sorted(pk0 - pk1)}")

    # 再补 1 条把甲口袋堆到 hard=7（该笔决策时深度=6<7，仍普通入缓）
    pre_fill = bundle(c)
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": FILLER_A})
    post_fill = bundle(c)
    rep.check(scenario, "filler-ok", "堆位填充笔普通入缓（深度6→7）",
              st == 200 and r.get("ok") is True and r.get("arm") == "normal" and r.get("seq") == 7,
              json.dumps(r, ensure_ascii=False)[:240])
    PRE = post_fill
    PRE["_client"] = c
    Ap = pocket(PRE["wm"], 1)
    rep.check(scenario, "at-hard", "先堆到硬水位：脊端甲口袋深度=7 且 over_hard",
              Ap is not None and Ap.get("depth") == 7 and Ap.get("over_hard") is True
              and Ap.get("seq_set") == [1, 2, 3, 4, 5, 6, 7],
              f"A pocket={json.dumps(Ap, ensure_ascii=False)[:300]}")
    verify_fingerprint_self_consistency(rep, scenario, "pre-hard-fp", PRE)
    pre_hw_global_fp = PRE["wm"]["fingerprint"]

    # 硬水甲（第一笔硬水）
    beat1 = hard_beat(rep, scenario, "硬水甲", HW_A, intended, PRE,
                      expected_victim_seq=1 if mode == "挤旧" else None)
    # 硬水甲乙（第二笔，紧接，同听法）
    beat2 = hard_beat(rep, scenario, "硬水甲乙", HW_A2, intended, beat1,
                      expected_victim_seq=2 if mode == "挤旧" else None)

    # 全程 B 指纹不变（跨整段）
    B_final = pocket(beat2["wm"], 2)
    rep.check(scenario, "B-whole-run", "整段剧本后脊端乙口袋=[1,2,3]且指纹与基线一致",
              B_final is not None and B_final.get("seq_set") == [1, 2, 3]
              and B_final.get("fingerprint") == B_fp0,
              f"B_final={B_final.get('seq_set') if B_final else None} fp_same={B_final is not None and B_final.get('fingerprint')==B_fp0}")

    # ---- 冷启动：同一 DB 重启进程，所有关键事实仍可读 ----
    c2 = server.restart()
    cold = bundle(c2)
    rep.check(scenario, "cold-health", "冷启动后服务健康", c2.req("GET", "/健康")[0] == 200)
    rep.check(scenario, "cold-policy", "冷启动后硬水位=7、听法不变",
              cold["policy"].get("hard_water") == 7 and cold["policy"].get("backpressure") == mode,
              f"hard={cold['policy'].get('hard_water')} mode={cold['policy'].get('backpressure')}")
    verify_fingerprint_self_consistency(rep, scenario, "cold-fp", cold)
    Ac = pocket(cold["wm"], 1)
    Bc = pocket(cold["wm"], 2)
    rep.check(scenario, "cold-B", "冷启动后脊端乙口袋仍=[1,2,3]、指纹不变",
              Bc is not None and Bc.get("seq_set") == [1, 2, 3] and Bc.get("fingerprint") == B_fp0,
              f"B={Bc.get('seq_set') if Bc else None}")

    if mode == "挤旧":
        rep.check(scenario, "cold-members-evict", "冷启动后甲成员=[3..9]，硬水甲/甲乙在、被挤序1/2不在",
                 Ac is not None and Ac.get("seq_set") == [3, 4, 5, 6, 7, 8, 9]
                 and find_row(cold["strip"], HW_A, 1) is not None
                 and find_row(cold["strip"], HW_A2, 1) is not None
                 and not any((r["device_id"] == 1 and r["seq"] in (1, 2)) for r in cold["strip"]),
                 f"A seqs={Ac.get('seq_set') if Ac else None}")
        ev_seqs_cold = sorted(v["evict_seq"] for v in cold["bone"].get("evictions", []))
        ev_event_seqs = sorted({int(m.group(1)) for e in cold["events"] if e["kind"] == "挤旧腾位"
                                for m in [re.search(r"evict_seq=(\d+)", e["detail"])] if m})
        rep.check(scenario, "cold-traces-evict", "冷启动后挤痕仍可核：被挤序集合={1,2}",
                  ev_seqs_cold == [1, 2] and ev_event_seqs == [1, 2],
                  f"log={ev_seqs_cold} events={ev_event_seqs}")
        rep.put_evidence(scenario, "cold_start", {"a_seqs": Ac.get("seq_set"), "evict_log_seqs": ev_seqs_cold})
    else:
        rep.check(scenario, "cold-members-reject", "冷启动后甲成员仍=[1..7]，两笔硬水载荷均从未入缓",
                  Ac is not None and Ac.get("seq_set") == [1, 2, 3, 4, 5, 6, 7]
                  and find_row(cold["strip"], HW_A, 1) is None
                  and find_row(cold["strip"], HW_A2, 1) is None
                  and cold["wm"].get("fingerprint") == pre_hw_global_fp,
                  f"A seqs={Ac.get('seq_set') if Ac else None} fp_same={cold['wm'].get('fingerprint')==pre_hw_global_fp}")
        rej_kinds = [e["kind"] for e in cold["events"] if e["kind"] in ("背压拒收", "背压丢弃")]
        rep.check(scenario, "cold-traces-reject", "冷启动后两笔拒收旁读事件仍在、且无任何挤痕",
                  len(rej_kinds) >= 2 and cold["bone"].get("evictions", []) == [],
                  f"reject_kinds={rej_kinds} evictions={len(cold['bone'].get('evictions', []))}")
        rep.put_evidence(scenario, "cold_start", {"a_seqs": Ac.get("seq_set"), "reject_event_kinds": rej_kinds})

    server.stop()


# ---------------- 半水1 / 改硬水位半截失败 回滚场景 ----------------

def run_half_rollback(rep: Report, scenario: str, server: ManagedServer) -> None:
    c = server.start()
    rep.check(scenario, "boot", "半水1场景服务启动", c.req("GET", "/健康")[0] == 200)

    p0 = c.req("GET", "/策略页")[1]
    w0 = bundle(c)
    half_st, half = c.req("POST", "/半缓途/开始", {"device_id": 1, "payload": HALF_LABEL})
    half_id = half.get("half_id")
    rep.check(scenario, "half-start", "半水1 半缓在途记录已开（未确认收口）",
              half_st == 200 and isinstance(half_id, int), f"resp={json.dumps(half, ensure_ascii=False)[:200]}")
    halves = c.req("GET", "/半缓途")[1]
    hrow = next((h for h in halves if h.get("id") == half_id), None)
    rep.check(scenario, "half-not-buffer", "半缓在途行不进 buffer 成员/深度",
              hrow is not None and hrow.get("status") == "进行中" and w0["wm"].get("depth") == 5,
              f"half_status={hrow.get('status') if hrow else None} depth={w0['wm'].get('depth')}")

    bad_attempts = [
        ("硬水位为负", {"hard_water": -5}, {400, 422}),
        ("缓冲上限为0", {"buffer_cap": 0}, {400, 422}),
        ("背压模式乱听", {"hard_water": 5, "backpressure": "乱听模式"}, {400, 422}),
        ("冻结取值非法", {"frozen": "也许"}, {400, 422}),
        ("硬水位类型错", {"hard_water": "不是数"}, {400, 422}),
    ]
    all_rejected = True
    details = []
    for name, body, allowed in bad_attempts:
        st, r = c.req("POST", "/策略页", body)
        ok = st in allowed
        all_rejected &= ok
        details.append(f"{name}:http={st}")
        rep.check(scenario, f"bad-policy-{name}", f"非法改策略被挡：{name}", ok,
                  f"http={st} resp={json.dumps(r, ensure_ascii=False)[:160]}")
    rep.check(scenario, "bad-all-rejected", "五笔非法策略更新全部未被接受", all_rejected, "; ".join(details))

    p1 = c.req("GET", "/策略页")[1]
    w1 = bundle(c)
    keys0 = active_keys_from_strip(w0["strip"])
    keys1 = active_keys_from_strip(w1["strip"])
    policy_same = all(p1.get(k) == p0.get(k) for k in
                      ("buffer_cap", "soft_water", "hard_water", "backpressure", "downsample_n", "replay_window_sec", "frozen"))
    rep.check(scenario, "rollback-policy", "半截失败后策略与改前完全同回（hard=30/mode=丢弃）",
              policy_same and p1.get("hard_water") == 30 and p1.get("backpressure") == "丢弃",
              f"before={json.dumps({k:p0.get(k) for k in ('hard_water','backpressure')}, ensure_ascii=False)} "
              f"after={json.dumps({k:p1.get(k) for k in ('hard_water','backpressure')}, ensure_ascii=False)}")
    rep.check(scenario, "rollback-depth-fp", "半截失败后深度与成员指纹同回",
              w1["wm"].get("depth") == w0["wm"].get("depth") == 5
              and w1["wm"].get("fingerprint") == w0["wm"].get("fingerprint")
              and keys0 == keys1,
              f"depth {w0['wm'].get('depth')}->{w1['wm'].get('depth')} fp_same={w1['wm'].get('fingerprint')==w0['wm'].get('fingerprint')}")
    halves2 = c.req("GET", "/半缓途")[1]
    hrow2 = next((h for h in halves2 if h.get("id") == half_id), None)
    rep.check(scenario, "half-still-pending", "半水1 停在改硬水位未确认：半缓记录仍为进行中",
              hrow2 is not None and hrow2.get("status") == "进行中",
              f"status={hrow2.get('status') if hrow2 else None}")

    # 半缓收口必须走同一个硬水分叉：切拒收臂 + hard=5（种子5行贴硬），收口笔失败且不动缓冲
    st, pol = set_full_policy(c, mode="拒收", hard=5, soft=3)
    rep.check(scenario, "switch-reject", "半缓场景切到拒收臂 hard=5",
              st == 200 and pol.get("backpressure") == "拒收" and pol.get("hard_water") == 5, "")
    hs, hb = c.req("POST", "/半缓途/开始", {"device_id": 1, "payload": HALF_COMMIT_LABEL})
    hid2 = hb.get("half_id")
    pre_commit = bundle(c)
    st, r = c.req("POST", "/半缓途/收口", {"half_id": hid2, "commit": True})
    post_commit = bundle(c)
    admit = (r or {}).get("admit") if isinstance(r, dict) else None
    rep.check(scenario, "half-commit-fork", "半缓收口撞硬水同样听拒收：admit.ok=false",
              st == 200 and isinstance(admit, dict) and admit.get("ok") is False
              and admit.get("arm") == "door_reject",
              json.dumps(r, ensure_ascii=False)[:300])
    rep.check(scenario, "half-commit-no-mutation", "半缓收口失败不改缓冲成员/指纹",
              post_commit["wm"].get("fingerprint") == pre_commit["wm"].get("fingerprint")
              and active_keys_from_strip(post_commit["strip"]) == active_keys_from_strip(pre_commit["strip"]),
              f"fp_same={post_commit['wm'].get('fingerprint')==pre_commit['wm'].get('fingerprint')}")
    halves3 = c.req("GET", "/半缓途")[1]
    hc = next((h for h in halves3 if h.get("id") == hid2), None)
    rep.check(scenario, "half-status-fail", "收口的半缓行标记为收口失败",
              hc is not None and hc.get("status") == "收口失败", f"status={hc.get('status') if hc else None}")

    # 第一笔半水1 走回退
    st, r = c.req("POST", "/半缓途/收口", {"half_id": half_id, "commit": False})
    halves4 = c.req("GET", "/半缓途")[1]
    hr = next((h for h in halves4 if h.get("id") == half_id), None)
    rep.check(scenario, "half-rollback", "半水1 回退成功、状态=已回退",
              st == 200 and hr is not None and hr.get("status") == "已回退",
              f"http={st} status={hr.get('status') if hr else None}")

    rep.put_evidence(scenario, "rollback", {
        "policy_before": {k: p0.get(k) for k in ("hard_water", "backpressure", "buffer_cap", "frozen")},
        "policy_after_bad": {k: p1.get(k) for k in ("hard_water", "backpressure", "buffer_cap", "frozen")},
        "fingerprint_before": w0["wm"].get("fingerprint"),
        "fingerprint_after_bad": w1["wm"].get("fingerprint"),
        "bad_attempts": details,
    })
    server.stop()


# ---------------- 守卫场景：干扰机制不得冒充分叉 ----------------

def run_guards(rep: Report, scenario: str, server: ManagedServer) -> None:
    c = server.start()
    rep.check(scenario, "boot", "守卫场景服务启动", c.req("GET", "/健康")[0] == 200)

    # G1 旧“丢弃”模式 = 门口丢新笔（拒收臂家族），不得有挤旧
    set_full_policy(c, mode="丢弃", hard=5, soft=3)
    pre = bundle(c); pre["_client"] = c
    b1 = hard_beat(rep, scenario, "守卫丢弃", GUARD_DROP_NEW, "拒收", pre, None,
                   expected_mode="丢弃")
    ev_all = c.req("GET", "/背压骨")[1].get("evictions", [])
    rep.check(scenario, "guard-drop-no-evict", "丢弃模式不产生挤旧痕", ev_all == [], f"evictions={len(ev_all)}")

    # G2 显式拒收（先切听法再打第二笔，验证模式切换后同属门口臂且无挤旧）
    st, pol = set_full_policy(c, mode="拒收", hard=5, soft=3)
    rep.check(scenario, "guard-switch-reject", "守卫场景切到拒收模式",
              st == 200 and pol.get("backpressure") == "拒收", f"http={st}")
    pre = bundle(c); pre["_client"] = c
    b2 = hard_beat(rep, scenario, "守卫拒收", GUARD_REJECT, "拒收", pre, None)

    # G3 降采样支线：跳过样与保留样都不得被分类成挤旧/拒收分叉
    set_full_policy(c, mode="降采样", hard=5, soft=3, downsample_n=3)
    pre = bundle(c); pre["_client"] = c
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": DS_SKIP_1})
    post = bundle(c)
    new_ev = [e for e in post["events"] if e["id"] > pre["max_event_id"]]
    rep.check(scenario, "ds-skip", "降采样稀样跳过：失败、状态稀样、有稀样跳过事件、缓冲不动",
              st == 200 and r.get("ok") is False and r.get("status") == "稀样"
              and any(e["kind"] == "稀样跳过" for e in new_ev)
              and active_keys_from_strip(post["strip"]) == active_keys_from_strip(pre["strip"]),
              json.dumps(r, ensure_ascii=False)[:220])
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": DS_SKIP_2})
    rep.check(scenario, "ds-skip-2", "第二笔稀样同样跳过且无挤痕",
              r.get("ok") is False and r.get("status") == "稀样", json.dumps(r, ensure_ascii=False)[:160])

    # 铺垫一条普通行把 MAX(seq) 推到 6，再在 hard=6 下降采样：seq=7 命中保留 (7%3==1) 应普通入缓
    set_full_policy(c, mode="降采样", hard=8, soft=3, downsample_n=3)
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": DS_KEEP})
    rep.check(scenario, "ds-铺垫", "低水位铺垫行普通入缓 seq=6",
              r.get("ok") is True and r.get("seq") == 6, json.dumps(r, ensure_ascii=False)[:200])
    set_full_policy(c, mode="降采样", hard=6, soft=3, downsample_n=3)
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": "稀样保留-SEQ7"})
    rep.check(scenario, "ds-keep", "降采样保留样(seq%N==1)落到普通入缓，非挤旧",
              r.get("ok") is True and r.get("arm") == "normal" and r.get("seq") == 7,
              json.dumps(r, ensure_ascii=False)[:220])
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": DS_SKIP_3})
    rep.check(scenario, "ds-skip-3", "其后 seq=8 仍按稀样跳过",
              r.get("ok") is False and r.get("status") == "稀样", json.dumps(r, ensure_ascii=False)[:160])
    bone = c.req("GET", "/背压骨")[1]
    rep.check(scenario, "ds-no-evict-ever", "整个降采样支线零挤旧记录",
              bone.get("evictions", []) == [], f"evictions={len(bone.get('evictions', []))}")

    # G4 急抛整清：一次性把活跃行置为丢弃，是整清而非单笔挤旧
    pre_force = bundle(c)
    active_before = pre_force["wm"].get("depth")
    st, r = c.req("POST", "/急抛钮", {})
    post_force = bundle(c)
    force_ev = [e for e in post_force["events"] if e["id"] > pre_force["max_event_id"]
                and e["kind"] == "急抛"]
    rep.check(scenario, "force-drop", "急抛整清：返回 dropped=活跃深度、活跃成员清空、留急抛事件",
              st == 200 and r.get("ok") is True and r.get("dropped") == active_before
              and post_force["wm"].get("depth") == 0 and bool(force_ev),
              f"active_before={active_before} resp={json.dumps(r, ensure_ascii=False)[:200]} "
              f"event={force_ev[0]['detail'] if force_ev else None}")
    rep.check(scenario, "force-not-fork", "急抛整清不产生挤旧腾位记录（不得冒充分叉）",
              c.req("GET", "/背压骨")[1].get("evictions", []) == []
              and not any(e["kind"] == "挤旧腾位" for e in post_force["events"]),
              "eviction_log 为空且无挤旧事件")
    st, r = c.req("POST", "/入缓条", {"device_id": 1, "payload": AFTER_FORCE})
    rep.check(scenario, "after-force-normal", "急抛后深度归零，新笔普通入缓恢复",
              r.get("ok") is True and r.get("arm") == "normal", json.dumps(r, ensure_ascii=False)[:200])

    # G5 断线待补 + 补传：独立支线，不碰甲的硬水分叉、不留挤痕
    st, r = c.req("POST", "/端名册/离线", {"device_id": 2})
    rep.check(scenario, "B-offline", "脊端乙标记离线", st == 200 and r.get("ok") is True, "")
    st, r = c.req("POST", "/入缓条", {"device_id": 2, "payload": OFFLINE_B})
    rep.check(scenario, "B-pending", "乙离线入缓进待补（不计入在缓但属活跃成员）",
              r.get("ok") is True and r.get("status") == "待补", json.dumps(r, ensure_ascii=False)[:200])
    dw = c.req("GET", "/断线签")[1]
    d2 = next((d for d in dw if d.get("device_id") == 2), None)
    rep.check(scenario, "disconnect-record", "断线签记录乙 since 与 pending=1",
              d2 is not None and d2.get("pending") == 1 and bool(d2.get("since")),
              json.dumps(d2, ensure_ascii=False)[:200])
    rw = c.req("GET", "/补传窗")[1]
    rep.check(scenario, "replay-window", "补传窗能读到乙的待补行",
              any(p.get("payload") == OFFLINE_B for p in rw.get("pending", [])), "")
    st, r = c.req("POST", "/补传窗/推送", {"device_id": 2})
    rep.check(scenario, "replay-push", "补传推送 sent=1 并落回执",
              st == 200 and r.get("sent") == 1, json.dumps(r, ensure_ascii=False)[:200])
    acks = c.req("GET", "/回执核")[1]
    rep.check(scenario, "ack-landed", "回执核出现乙补传回执",
              any(a.get("cloud_ref") == "补传-1" and a.get("device_id") == 2 for a in acks), "")
    final_bone = c.req("GET", "/背压骨")[1]
    rep.check(scenario, "guards-no-evict", "全部干扰支线后挤旧记录仍为零（本题分叉未被冒充）",
              final_bone.get("evictions", []) == [], f"evictions={len(final_bone.get('evictions', []))}")

    rep.put_evidence(scenario, "guard_summary", {
        "force_dropped": active_before,
        "note": "丢弃/拒收=门口臂；降采样=稀样；急抛=整清；断线=待补补传；均与挤旧臂互斥",
    })
    server.stop()


def main() -> int:
    ap = argparse.ArgumentParser(description="telemridge 硬水位分叉对拍 harness")
    ap.add_argument("--server-py", default=None, help="启动 uvicorn 的 Python 解释器")
    ap.add_argument("--keep-runtime-db", action="store_true", help="保留各场景 DB 文件")
    args = ap.parse_args()

    ART.mkdir(parents=True, exist_ok=True)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    rep = Report()
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    servers = {
        "evict": ManagedServer("arm_evict", RUNTIME / "crosscheck_evict.db", server_py=args.server_py),
        "reject": ManagedServer("arm_reject", RUNTIME / "crosscheck_reject.db", server_py=args.server_py),
        "half": ManagedServer("half_rollback", RUNTIME / "crosscheck_half.db", server_py=args.server_py),
        "guards": ManagedServer("guards", RUNTIME / "crosscheck_guards.db", server_py=args.server_py),
    }

    try:
        run_arm(rep, "arm_挤旧", servers["evict"], "挤旧", "挤旧")
    except Exception as e:
        rep.check("arm_挤旧", "fatal", "挤旧臂场景未抛异常完成", False, repr(e))
        log(f"!! arm_挤旧 fatal: {e!r}")
    finally:
        servers["evict"].stop()

    try:
        run_arm(rep, "arm_拒收", servers["reject"], "拒收", "拒收")
    except Exception as e:
        rep.check("arm_拒收", "fatal", "拒收臂场景未抛异常完成", False, repr(e))
        log(f"!! arm_拒收 fatal: {e!r}")
    finally:
        servers["reject"].stop()

    try:
        run_half_rollback(rep, "half_半水1", servers["half"])
    except Exception as e:
        rep.check("half_半水1", "fatal", "半水1场景未抛异常完成", False, repr(e))
        log(f"!! half fatal: {e!r}")
    finally:
        servers["half"].stop()

    try:
        run_guards(rep, "guards_干扰", servers["guards"])
    except Exception as e:
        rep.check("guards_干扰", "fatal", "守卫场景未抛异常完成", False, repr(e))
        log(f"!! guards fatal: {e!r}")
    finally:
        servers["guards"].stop()

    total = len(rep.checks)
    passed = sum(1 for c in rep.checks if c["ok"])
    failed = total - passed
    verdict = "PASS" if failed == 0 else "FAIL"

    summary = {
        "started_utc": started,
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "server_py": args.server_py or (SERVER_PY_DEFAULT if Path(SERVER_PY_DEFAULT).exists() else sys.executable),
        "total_checks": total, "passed": passed, "failed": failed,
        "verdict": verdict,
        "checks": rep.checks,
        "evidence": rep.evidence,
    }
    (ART / "crosscheck_results.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        "# 遥测脊 硬水位分叉 对拍结果",
        "",
        f"- 开始(UTC)：{started}",
        f"- 检查总数：{total}；通过：{passed}；失败：{failed}",
        f"- 总判定：**{verdict}**",
        "",
        "| 场景 | 检查 | 结果 | 说明 |",
        "| --- | --- | --- | --- |",
    ]
    for c in rep.checks:
        detail = c["detail"].replace("|", "\\|").replace("\n", " ")[:180]
        md.append(f"| {c['scenario']} | {c['id']} | {'✅' if c['ok'] else '❌'} | {detail} |")
    (ART / "crosscheck_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    log("")
    log(f"==== 对拍完成：{passed}/{total} 通过，判定 {verdict} ====")
    log(f"证据：{ART / 'crosscheck_results.json'}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
