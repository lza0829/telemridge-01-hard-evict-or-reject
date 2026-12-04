#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
白盒事务回滚旁证（用后端 venv 运行）：
  1) 在 db() 事务里先把 policy.hard_water 改成 999 并写“改策略”事件，随后抛异常，
     验证 db() 上下文整体回滚 —— 策略行与事件都回到失败前；
  2) 直接调用路由层 _validate_policy_fields，验证非法改硬水位在任何 UPDATE 之前被挡；
  3) 验证模式别名归一（腾位入缓 -> 挤旧）。
这是 HTTP 黑盒对拍（crosscheck.py 的 half_半水1 场景）之外的事务级补充证据。
"""
import json
import os
import sys
from pathlib import Path

BACKEND = Path("/workspace/backend")
sys.path.insert(0, str(BACKEND))
os.environ["TELEMRIDGE_DB"] = "/workspace/verification/runtime/whitebox_rollback.db"
DB = Path(os.environ["TELEMRIDGE_DB"])
if DB.exists():
    DB.unlink()

from app.db import db, connect  # noqa: E402
from app.seed import seed_if_empty  # noqa: E402

seed_if_empty()

result = {"steps": []}

# ---- 1) 事务中途异常 -> 策略 UPDATE 与事件 INSERT 同回 ----
before = None
with connect() as conn:
    before = dict(conn.execute("SELECT hard_water, backpressure FROM policy WHERE id=1").fetchone())
    events_before = conn.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]

rolled_back = False
try:
    with db() as conn:
        conn.execute("UPDATE policy SET hard_water=999 WHERE id=1")
        conn.execute(
            "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
            (None, "改策略", "WHITEBOX-SHOULD-ROLLBACK hard=999", "2026-12-04T00:00:00Z"),
        )
        raise RuntimeError("模拟改硬水位半截失败")
except RuntimeError as e:
    result["steps"].append({"step": "inject-mid-failure", "raised": str(e)})

with connect() as conn:
    after = dict(conn.execute("SELECT hard_water, backpressure FROM policy WHERE id=1").fetchone())
    ghost = conn.execute(
        "SELECT COUNT(*) AS c FROM events WHERE detail LIKE '%WHITEBOX-SHOULD-ROLLBACK%'"
    ).fetchone()["c"]
    events_after = conn.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]

rollback_ok = (
    before == {"hard_water": 30, "backpressure": "丢弃"}
    and after == before
    and ghost == 0
    and events_after == events_before
)
result["rollback"] = {
    "before": before, "after": after,
    "ghost_events": ghost,
    "events_before": events_before, "events_after": events_after,
    "ok": rollback_ok,
}

# ---- 2) 校验闸门：非法字段在写库前抛 HTTPException(400) ----
from fastapi import HTTPException  # noqa: E402
from app.routers.api import _validate_policy_fields  # noqa: E402

def base_fields(**over):
    f = {
        "buffer_cap": 40, "soft_water": 20, "hard_water": 30,
        "backpressure": "丢弃", "downsample_n": 3,
        "replay_window_sec": 120, "frozen": "否",
    }
    f.update(over)
    return f

validation_cases = {}
for name, fields in [
    ("hard_negative", base_fields(hard_water=-1)),
    ("cap_zero", base_fields(buffer_cap=0)),
    ("bad_mode", base_fields(backpressure="乱听模式")),
    ("bad_frozen", base_fields(frozen="也许")),
    ("n_float", base_fields(downsample_n=1.5)),
]:
    try:
        _validate_policy_fields(fields)
        validation_cases[name] = {"blocked": False}
    except HTTPException as e:
        validation_cases[name] = {"blocked": True, "status": e.status_code, "detail": e.detail}

# 合法 + 别名归一
alias_fields = base_fields(backpressure="腾位入缓", hard_water=7, soft_water=3)
_validate_policy_fields(alias_fields)
validation_cases["alias_normalize"] = {"canonical": alias_fields["backpressure"], "ok": alias_fields["backpressure"] == "挤旧"}
result["validation"] = validation_cases
validation_ok = all(v.get("blocked") for k, v in validation_cases.items() if k != "alias_normalize") and validation_cases["alias_normalize"]["ok"]

result["verdict"] = "PASS" if rollback_ok and validation_ok else "FAIL"
print(json.dumps(result, ensure_ascii=False, indent=2))
sys.exit(0 if result["verdict"] == "PASS" else 1)
