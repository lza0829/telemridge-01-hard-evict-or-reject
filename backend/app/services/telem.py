from __future__ import annotations
import hashlib
import sqlite3
from app.services.common import now


# 硬水位之上的裁决听法（策略页 backpressure 字段的规范取值）。
# 挤旧：挤掉本端口袋里最旧的在缓/待补行，新笔腾位入缓（成员集合必变、留挤痕）。
# 拒收/丢弃：门口挡下新笔，缓冲成员集合不变、不挤旧（二者仅回执/事件文案不同，同属拒收臂）。
# 降采样：稀样跳过，是独立支线，不得冒充挤旧/拒收分叉。
MODE_EVICT = "挤旧"
MODE_REJECT = "拒收"
MODE_DROP_NEW = "丢弃"
MODE_DOWNSAMPLE = "降采样"
CANONICAL_MODES = (MODE_EVICT, MODE_REJECT, MODE_DROP_NEW, MODE_DOWNSAMPLE)

_MODE_ALIASES = {
    "挤旧": MODE_EVICT,
    "挤旧腾位": MODE_EVICT,
    "挤旧腾位入缓": MODE_EVICT,
    "腾位": MODE_EVICT,
    "腾位入缓": MODE_EVICT,
    "挤掉旧行": MODE_EVICT,
    "挤掉旧行腾位": MODE_EVICT,
    "evict": MODE_EVICT,
    "evict_old": MODE_EVICT,
    "evictold": MODE_EVICT,
    "reject_evict": MODE_EVICT,
    "拒收": MODE_REJECT,
    "门口拒收": MODE_REJECT,
    "挡下": MODE_REJECT,
    "reject": MODE_REJECT,
    "拒绝": MODE_REJECT,
    "丢弃": MODE_DROP_NEW,
    "硬水位丢弃": MODE_DROP_NEW,
    "丢新笔": MODE_DROP_NEW,
    "drop": MODE_DROP_NEW,
    "discard": MODE_DROP_NEW,
    "降采样": MODE_DOWNSAMPLE,
    "稀样": MODE_DOWNSAMPLE,
    "稀样跳过": MODE_DOWNSAMPLE,
    "downsample": MODE_DOWNSAMPLE,
}


def normalize_backpressure(value: str | None) -> str | None:
    """把各种写法归一到四个规范模式；无法识别返回 None。"""
    if value is None:
        return None
    v = str(value).strip()
    if not v:
        return None
    return _MODE_ALIASES.get(v) or _MODE_ALIASES.get(v.lower())


def get_policy(conn: sqlite3.Connection) -> sqlite3.Row:
    return conn.execute("SELECT * FROM policy WHERE id=1").fetchone()


def active_depth(conn: sqlite3.Connection, device_id: int | None = None) -> int:
    """在缓+待补的活跃成员深度。device_id 给定时只数该脊端口袋。"""
    if device_id is None:
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM buffer_rows WHERE status IN ('在缓','待补')"
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM buffer_rows "
            "WHERE status IN ('在缓','待补') AND device_id=?",
            (device_id,),
        ).fetchone()
    return int(row["c"] or 0)


def next_seq(conn: sqlite3.Connection, device_id: int) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(seq),0) AS m FROM buffer_rows WHERE device_id=?",
        (device_id,),
    ).fetchone()
    return int(row["m"] or 0) + 1


def add_event(conn: sqlite3.Connection, device_id: int | None, kind: str, detail: str) -> None:
    conn.execute(
        "INSERT INTO events(device_id, kind, detail, at) VALUES (?,?,?,?)",
        (device_id, kind, detail, now()),
    )


def digest_keys(keys: list[str]) -> str:
    """序集合摘要：对 'device_id:seq' 键排序后做 SHA-256。

    成员指纹只认序集合本身，绝不允许用深度/条数冒充成员变化。
    """
    canon = "\n".join(sorted(keys))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def active_members(conn: sqlite3.Connection, device_id: int | None = None) -> list[dict]:
    sql = (
        "SELECT b.id, b.device_id, d.name AS device_name, b.seq, b.payload, "
        "b.status, b.at FROM buffer_rows b JOIN devices d ON d.id=b.device_id "
        "WHERE b.status IN ('在缓','待补')"
    )
    args: list = []
    if device_id is not None:
        sql += " AND b.device_id=?"
        args.append(device_id)
    sql += " ORDER BY b.device_id, b.seq"
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def recent_evictions(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM eviction_log ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def policy_conclusion(pol: sqlite3.Row | dict) -> str:
    mode = pol["backpressure"]
    hw = pol["hard_water"]
    if mode == MODE_EVICT:
        verdict = "挤旧腾位：硬水位之上挤掉本端最旧行，新笔必须进入在缓，成员集合必变并留挤痕"
    elif mode == MODE_REJECT:
        verdict = "门口拒收：硬水位之上新笔失败，缓冲成员集合不变、不挤旧"
    elif mode == MODE_DROP_NEW:
        verdict = "硬水位丢新笔：新笔门口丢弃，缓冲成员集合不变、不挤旧（拒收臂）"
    elif mode == MODE_DOWNSAMPLE:
        verdict = "降采样：按 N 稀样跳过，独立支线，不做挤旧/拒收分叉"
    else:
        verdict = f"未知背压模式={mode}"
    return f"硬水位={hw}；背压结论={mode}｜{verdict}"


def watermark_view(conn: sqlite3.Connection) -> dict:
    """水位读的完整旁读：深度、水位、序集合指纹、按脊端口袋拆分。"""
    pol = get_policy(conn)
    members = active_members(conn)
    all_keys = [f"{m['device_id']}:{m['seq']}" for m in members]
    fingerprint = digest_keys(all_keys)

    pockets: list[dict] = []
    for d in conn.execute("SELECT id, name, online FROM devices ORDER BY id").fetchall():
        dm = [m for m in members if m["device_id"] == d["id"]]
        keys = [f"{d['id']}:{m['seq']}" for m in dm]
        hw = int(pol["hard_water"])
        pockets.append(
            {
                "device_id": d["id"],
                "name": d["name"],
                "online": d["online"],
                "depth": len(dm),
                "hard_water": hw,
                "over_hard": len(dm) >= hw,
                "seq_set": [m["seq"] for m in dm],
                "keys": keys,
                "fingerprint": digest_keys(keys),
                "members": dm,
            }
        )

    depth = len(members)
    soft = int(pol["soft_water"])
    hard = int(pol["hard_water"])
    return {
        "depth": depth,
        "buffer_cap": int(pol["buffer_cap"]),
        "soft_water": soft,
        "hard_water": hard,
        "over_soft": depth >= soft,
        "over_hard": depth >= hard,
        # 成员指纹的多种可读别名，供对拍方直接取用；权威算法见 digest_keys。
        "fingerprint": fingerprint,
        "member_digest": fingerprint,
        "seq_fingerprint": fingerprint[:16],
        "seq_set": all_keys,
        "members": members,
        "pockets": pockets,
        "backpressure": pol["backpressure"],
        "backpressure_conclusion": policy_conclusion(pol),
    }


def refresh_verify(conn: sqlite3.Connection) -> None:
    wv = watermark_view(conn)
    pol = get_policy(conn)
    online = conn.execute("SELECT COUNT(*) AS c FROM devices WHERE online='是'").fetchone()["c"]
    pending = conn.execute("SELECT COALESCE(SUM(pending),0) AS c FROM disconnects").fetchone()["c"]
    acked = conn.execute("SELECT COUNT(*) AS c FROM acks").fetchone()["c"]
    pocket_txt = ",".join(f"{p['name']}={p['depth']}" for p in wv["pockets"])
    proj = (
        f"深度={wv['depth']}/{pol['buffer_cap']};软={pol['soft_water']};硬={pol['hard_water']};"
        f"背压={pol['backpressure']};稀样每{pol['downsample_n']}条;"
        f"在线端={online};断线积压={pending};回执数={acked};"
        f"成员指纹={wv['fingerprint'][:16]};口袋[{pocket_txt}]"
    )
    conn.execute("DELETE FROM verify_proj")
    conn.execute(
        "INSERT INTO verify_proj(kind, projection, at) VALUES (?,?,?)",
        ("综合", proj, now()),
    )


def should_downsample(conn: sqlite3.Connection, device_id: int, seq: int) -> bool:
    pol = get_policy(conn)
    n = max(1, int(pol["downsample_n"]))
    if pol["backpressure"] != MODE_DOWNSAMPLE:
        return False
    return seq % n != 1


def _evict_old_and_admit(
    conn: sqlite3.Connection,
    device_id: int,
    payload: str,
    seq: int,
    depth_before: int,
    offline: bool,
) -> dict:
    """挤旧腾位臂：在同一事务内选最旧行、删除、插入新笔、留挤痕。

    选行算法（本题不规定，实现自定并留痕）：本端口袋内 status IN ('在缓','待补')
    中按 buffer_rows.id 升序取第一行——id 单调递增即最早入缓的 FIFO 旧行。
    只在 incoming device 自己的口袋里选，绝不跨脊端（脊端乙不受甲这次硬水拖改）。
    """
    pol = get_policy(conn)
    hard = int(pol["hard_water"])

    # 立即取得写锁，把“读深度→选旧行→挤删→插新”压成一个串行临界区。
    conn.execute("BEGIN IMMEDIATE")
    victim = conn.execute(
        "SELECT * FROM buffer_rows WHERE device_id=? AND status IN ('在缓','待补') "
        "ORDER BY id ASC LIMIT 1",
        (device_id,),
    ).fetchone()
    if victim is None:
        # 理论不可达：depth_before>=hard 且 depth 只数这些行。防御性回滚并报错。
        conn.execute("ROLLBACK")
        raise RuntimeError("挤旧臂找不到可挤的旧行")

    evict_row_id = int(victim["id"])
    evict_seq = int(victim["seq"])
    victim_payload = victim["payload"]
    victim_len = len(victim_payload)
    victim_status = victim["status"]
    victim_at = victim["at"]

    deleted = conn.execute(
        "DELETE FROM buffer_rows WHERE id=? AND device_id=?",
        (evict_row_id, device_id),
    ).rowcount
    if deleted != 1:
        conn.execute("ROLLBACK")
        raise RuntimeError(f"挤旧删除行数异常: {deleted}")

    new_status = "待补" if offline else "在缓"
    conn.execute(
        "INSERT INTO buffer_rows(device_id, seq, payload, status, at) VALUES (?,?,?,?,?)",
        (device_id, seq, payload, new_status, now()),
    )

    if offline:
        conn.execute(
            "UPDATE disconnects SET pending=pending+1 WHERE device_id=?",
            (device_id,),
        )
        if victim_status == "待补":
            # 被挤的是断线待补行，同步把积压计数减回去，避免计数虚高。
            conn.execute(
                "UPDATE disconnects SET pending=MAX(pending-1,0) WHERE device_id=?",
                (device_id,),
            )

    depth_after = active_depth(conn, device_id)
    conn.execute(
        "INSERT INTO eviction_log(device_id, evict_row_id, evict_seq, payload, payload_len, "
        "new_seq, depth_before, depth_after, algo, at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            device_id,
            evict_row_id,
            evict_seq,
            victim_payload,
            victim_len,
            seq,
            depth_before,
            depth_after,
            "oldest_fifo_by_id_same_pocket",
            now(),
        ),
    )
    add_event(
        conn,
        device_id,
        "挤旧腾位",
        f"evict_seq={evict_seq}|evict_row_id={evict_row_id}|dev={device_id}|"
        f"victim_status={victim_status}|victim_payload_len={victim_len}|"
        f"new_seq={seq}|depth_before={depth_before}|depth_after={depth_after}|"
        f"hard={hard}|algo=oldest_fifo_by_id_same_pocket|gate=pocket",
    )
    add_event(
        conn,
        device_id,
        "入缓",
        f"seq={seq}|{new_status}|via=挤旧腾位|evict_seq={evict_seq}",
    )
    refresh_verify(conn)

    return {
        "ok": True,
        "reason": "挤旧腾位：旧行已离缓，新笔已进入在缓",
        "status": new_status,
        "seq": seq,
        "depth": active_depth(conn),
        "pocket_depth": depth_after,
        "hard_water": hard,
        "arm": "evict_old",
        "policy_mode": MODE_EVICT,
        "evicted": {
            "row_id": evict_row_id,
            "device_id": device_id,
            "seq": evict_seq,
            "payload": victim_payload,
            "payload_len": victim_len,
            "status": victim_status,
            "at": victim_at,
            "algo": "oldest_fifo_by_id_same_pocket",
        },
        "eviction_trace": {
            "evict_seq": evict_seq,
            "evict_row_id": evict_row_id,
            "device_id": device_id,
            "new_seq": seq,
            "depth_before": depth_before,
            "depth_after": depth_after,
        },
    }


def admit_sample(conn: sqlite3.Connection, device_id: int, payload: str) -> dict:
    pol = get_policy(conn)
    if pol["frozen"] == "是":
        add_event(conn, device_id, "策略冻结", f"seq-ish|payload_len={len(payload)}")
        refresh_verify(conn)
        return {"ok": False, "reason": "策略冻结", "status": "拒收", "arm": "frozen"}

    hard = int(pol["hard_water"])
    pocket_depth = active_depth(conn, device_id)
    seq = next_seq(conn, device_id)
    disc = conn.execute(
        "SELECT since FROM disconnects WHERE device_id=?", (device_id,)
    ).fetchone()
    offline = bool(disc and disc["since"])
    mode = normalize_backpressure(pol["backpressure"]) or pol["backpressure"]

    if pocket_depth >= hard:
        # —— 硬水位之上：听策略页/背压骨的同一裁决，二选一（外加降采样支线）——
        if mode == MODE_EVICT:
            return _evict_old_and_admit(
                conn, device_id, payload, seq, pocket_depth, offline
            )

        if mode == MODE_DOWNSAMPLE:
            if should_downsample(conn, device_id, seq):
                add_event(
                    conn,
                    device_id,
                    "稀样跳过",
                    f"seq={seq}|pocket_depth={pocket_depth}|hard={hard}",
                )
                refresh_verify(conn)
                return {
                    "ok": False,
                    "reason": "稀样跳过",
                    "status": "稀样",
                    "seq": seq,
                    "pocket_depth": pocket_depth,
                    "arm": "downsample_skip",
                    "policy_mode": mode,
                }
            # 命中保留样（seq % N == 1）：沿用原语义，落到下面的普通入缓。

        elif mode in (MODE_REJECT, MODE_DROP_NEW):
            # 门口拒收臂：本笔失败，缓冲成员集合不因本笔改变，绝不挤旧。
            if mode == MODE_REJECT:
                kind, reason, status = "背压拒收", "硬水位拒收", "拒收"
            else:
                kind, reason, status = "背压丢弃", "硬水位丢弃", "丢弃"
            add_event(
                conn,
                device_id,
                kind,
                f"seq={seq}|pocket_depth={pocket_depth}|hard={hard}|gate=pocket|"
                f"new_payload_len={len(payload)}",
            )
            refresh_verify(conn)
            return {
                "ok": False,
                "reason": reason,
                "status": status,
                "seq": seq,
                "depth": active_depth(conn),
                "pocket_depth": pocket_depth,
                "hard_water": hard,
                "arm": "door_reject",
                "policy_mode": mode,
            }
        # 未知模式（正常 API 写不进来）沿用历史行为：落到普通入缓。

    # —— 深度仍低于硬水位（或降采样保留样）：普通入缓，不走挤旧 ——
    status = "待补" if offline else "在缓"
    conn.execute(
        "INSERT INTO buffer_rows(device_id, seq, payload, status, at) VALUES (?,?,?,?,?)",
        (device_id, seq, payload, status, now()),
    )
    if offline:
        conn.execute(
            "UPDATE disconnects SET pending=pending+1 WHERE device_id=?",
            (device_id,),
        )
    add_event(conn, device_id, "入缓", f"seq={seq}|{status}")
    refresh_verify(conn)
    return {
        "ok": True,
        "reason": "已入缓",
        "status": status,
        "seq": seq,
        "depth": active_depth(conn),
        "pocket_depth": active_depth(conn, device_id),
        "hard_water": hard,
        "arm": "normal",
        "policy_mode": mode,
    }
