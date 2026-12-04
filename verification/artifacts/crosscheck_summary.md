# 遥测脊 硬水位分叉 对拍结果

- 开始(UTC)：2026-12-04T14:49:04Z
- 检查总数：154；通过：154；失败：0
- 总判定：**PASS**

| 场景 | 检查 | 结果 | 说明 |
| --- | --- | --- | --- |
| arm_挤旧 | boot | ✅ | http://127.0.0.1:59331/api |
| arm_挤旧 | policy-set | ✅ | http=200 resp={"buffer_cap": 40, "soft_water": 3, "hard_water": 7, "backpressure": "挤旧", "downsample_n": 3, "replay_window_sec": 120, "frozen": "否", "evictions": [], "backpressure_ |
| arm_挤旧 | sideread-ready | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| arm_挤旧 | B-add-1 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 1, "depth": 6, "pocket_depth": 1, "hard_water": 7, "arm": "normal", "policy_mode": "挤旧"} |
| arm_挤旧 | B-add-2 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 2, "depth": 7, "pocket_depth": 2, "hard_water": 7, "arm": "normal", "policy_mode": "挤旧"} |
| arm_挤旧 | B-add-3 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 3, "depth": 8, "pocket_depth": 3, "hard_water": 7, "arm": "normal", "policy_mode": "挤旧"} |
| arm_挤旧 | B-fp | ✅ | local=f796138683c71574 server=f796138683c71574 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (2, 1), (2, 2), (2, 3)] |
| arm_挤旧 | B-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5]; 脊端乙:[1, 2, 3] |
| arm_挤旧 | B-baseline | ✅ | pocket={"device_id": 2, "name": "脊端乙", "online": "是", "depth": 3, "hard_water": 7, "over_hard": false, "seq_set": [1, 2, 3], "keys": ["2:1", "2:2", "2:3"], "fingerprint": "bdd0894f |
| arm_挤旧 | payload-len-diff | ✅ | len(硬水甲)=15; len(未硬1甲)=12 |
| arm_挤旧 | below-ok | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 6, "depth": 9, "pocket_depth": 6, "hard_water": 7, "arm": "normal", "policy_mode": "挤旧"} |
| arm_挤旧 | below-no-evict | ✅ | [["入缓", "seq=6\|在缓"]] |
| arm_挤旧 | below-delta | ✅ | added=[(1, 6)] removed=[] |
| arm_挤旧 | filler-ok | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 7, "depth": 10, "pocket_depth": 7, "hard_water": 7, "arm": "normal", "policy_mode": "挤旧"} |
| arm_挤旧 | at-hard | ✅ | A pocket={"device_id": 1, "name": "脊端甲", "online": "是", "depth": 7, "hard_water": 7, "over_hard": true, "seq_set": [1, 2, 3, 4, 5, 6, 7], "keys": ["1:1", "1:2", "1:3", "1:4", "1:5" |
| arm_挤旧 | pre-hard-fp | ✅ | local=24b5d5686b085617 server=24b5d5686b085617 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (2, 1), (2, 2), (2, 3)] |
| arm_挤旧 | pre-hard-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5, 6, 7]; 脊端乙:[1, 2, 3] |
| arm_挤旧 | beat-硬水甲-sideread | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| arm_挤旧 | beat-硬水甲-http | ✅ | http=200 elapsed=0.14s |
| arm_挤旧 | beat-硬水甲-fp | ✅ | local=9dbb400d020aba93 server=9dbb400d020aba93 keys=[(1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8), (2, 1), (2, 2), (2, 3)] |
| arm_挤旧 | beat-硬水甲-fp-pocket | ✅ | 脊端甲:[2, 3, 4, 5, 6, 7, 8]; 脊端乙:[1, 2, 3] |
| arm_挤旧 | beat-硬水甲-window-mode | ✅ | 策略页=挤旧 背压骨=挤旧 期望=挤旧 |
| arm_挤旧 | beat-硬水甲-no-mix | ✅ | evict=True reject=False mixed=False added=[(1, 8)] removed=[(1, 1)] ev_seqs=[1] rej_ev=0 |
| arm_挤旧 | beat-硬水甲-B-isolation | ✅ | B pre_seqs=[1, 2, 3] post_seqs=[1, 2, 3] |
| arm_挤旧 | beat-硬水甲-receipt | ✅ | {"ok": true, "reason": "挤旧腾位：旧行已离缓，新笔已进入在缓", "status": "在缓", "seq": 8, "depth": 10, "pocket_depth": 7, "hard_water": 7, "arm": "evict_old", "policy_mode": "挤旧", "evicted": {"row_id |
| arm_挤旧 | beat-硬水甲-swap | ✅ | removed=[(1, 1)] added=[(1, 8)] new_row_seq=8 receipt_seq=8 |
| arm_挤旧 | beat-硬水甲-trace | ✅ | event_ev_seqs=[1] bone_ev_seqs=[1] receipt_evict=1 |
| arm_挤旧 | beat-硬水甲-depth-pinned | ✅ | A depth=7 fp_changed=True |
| arm_挤旧 | beat-硬水甲-no-reject | ✅ | reject_events=[] |
| arm_挤旧 | beat-硬水甲乙-sideread | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| arm_挤旧 | beat-硬水甲乙-http | ✅ | http=200 elapsed=0.14s |
| arm_挤旧 | beat-硬水甲乙-fp | ✅ | local=c6752856057c1658 server=c6752856057c1658 keys=[(1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8), (1, 9), (2, 1), (2, 2), (2, 3)] |
| arm_挤旧 | beat-硬水甲乙-fp-pocket | ✅ | 脊端甲:[3, 4, 5, 6, 7, 8, 9]; 脊端乙:[1, 2, 3] |
| arm_挤旧 | beat-硬水甲乙-window-mode | ✅ | 策略页=挤旧 背压骨=挤旧 期望=挤旧 |
| arm_挤旧 | beat-硬水甲乙-no-mix | ✅ | evict=True reject=False mixed=False added=[(1, 9)] removed=[(1, 2)] ev_seqs=[2] rej_ev=0 |
| arm_挤旧 | beat-硬水甲乙-B-isolation | ✅ | B pre_seqs=[1, 2, 3] post_seqs=[1, 2, 3] |
| arm_挤旧 | beat-硬水甲乙-receipt | ✅ | {"ok": true, "reason": "挤旧腾位：旧行已离缓，新笔已进入在缓", "status": "在缓", "seq": 9, "depth": 10, "pocket_depth": 7, "hard_water": 7, "arm": "evict_old", "policy_mode": "挤旧", "evicted": {"row_id |
| arm_挤旧 | beat-硬水甲乙-swap | ✅ | removed=[(1, 2)] added=[(1, 9)] new_row_seq=9 receipt_seq=9 |
| arm_挤旧 | beat-硬水甲乙-trace | ✅ | event_ev_seqs=[2] bone_ev_seqs=[2] receipt_evict=2 |
| arm_挤旧 | beat-硬水甲乙-depth-pinned | ✅ | A depth=7 fp_changed=True |
| arm_挤旧 | beat-硬水甲乙-no-reject | ✅ | reject_events=[] |
| arm_挤旧 | B-whole-run | ✅ | B_final=[1, 2, 3] fp_same=True |
| arm_挤旧 | cold-health | ✅ |  |
| arm_挤旧 | cold-policy | ✅ | hard=7 mode=挤旧 |
| arm_挤旧 | cold-fp | ✅ | local=c6752856057c1658 server=c6752856057c1658 keys=[(1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8), (1, 9), (2, 1), (2, 2), (2, 3)] |
| arm_挤旧 | cold-fp-pocket | ✅ | 脊端甲:[3, 4, 5, 6, 7, 8, 9]; 脊端乙:[1, 2, 3] |
| arm_挤旧 | cold-B | ✅ | B=[1, 2, 3] |
| arm_挤旧 | cold-members-evict | ✅ | A seqs=[3, 4, 5, 6, 7, 8, 9] |
| arm_挤旧 | cold-traces-evict | ✅ | log=[1, 2] events=[1, 2] |
| arm_拒收 | boot | ✅ | http://127.0.0.1:46515/api |
| arm_拒收 | policy-set | ✅ | http=200 resp={"buffer_cap": 40, "soft_water": 3, "hard_water": 7, "backpressure": "拒收", "downsample_n": 3, "replay_window_sec": 120, "frozen": "否", "evictions": [], "backpressure_ |
| arm_拒收 | sideread-ready | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| arm_拒收 | B-add-1 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 1, "depth": 6, "pocket_depth": 1, "hard_water": 7, "arm": "normal", "policy_mode": "拒收"} |
| arm_拒收 | B-add-2 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 2, "depth": 7, "pocket_depth": 2, "hard_water": 7, "arm": "normal", "policy_mode": "拒收"} |
| arm_拒收 | B-add-3 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 3, "depth": 8, "pocket_depth": 3, "hard_water": 7, "arm": "normal", "policy_mode": "拒收"} |
| arm_拒收 | B-fp | ✅ | local=f796138683c71574 server=f796138683c71574 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (2, 1), (2, 2), (2, 3)] |
| arm_拒收 | B-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5]; 脊端乙:[1, 2, 3] |
| arm_拒收 | B-baseline | ✅ | pocket={"device_id": 2, "name": "脊端乙", "online": "是", "depth": 3, "hard_water": 7, "over_hard": false, "seq_set": [1, 2, 3], "keys": ["2:1", "2:2", "2:3"], "fingerprint": "bdd0894f |
| arm_拒收 | payload-len-diff | ✅ | len(硬水甲)=15; len(未硬1甲)=12 |
| arm_拒收 | below-ok | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 6, "depth": 9, "pocket_depth": 6, "hard_water": 7, "arm": "normal", "policy_mode": "拒收"} |
| arm_拒收 | below-no-evict | ✅ | [["入缓", "seq=6\|在缓"]] |
| arm_拒收 | below-delta | ✅ | added=[(1, 6)] removed=[] |
| arm_拒收 | filler-ok | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 7, "depth": 10, "pocket_depth": 7, "hard_water": 7, "arm": "normal", "policy_mode": "拒收"} |
| arm_拒收 | at-hard | ✅ | A pocket={"device_id": 1, "name": "脊端甲", "online": "是", "depth": 7, "hard_water": 7, "over_hard": true, "seq_set": [1, 2, 3, 4, 5, 6, 7], "keys": ["1:1", "1:2", "1:3", "1:4", "1:5" |
| arm_拒收 | pre-hard-fp | ✅ | local=24b5d5686b085617 server=24b5d5686b085617 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (2, 1), (2, 2), (2, 3)] |
| arm_拒收 | pre-hard-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5, 6, 7]; 脊端乙:[1, 2, 3] |
| arm_拒收 | beat-硬水甲-sideread | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| arm_拒收 | beat-硬水甲-http | ✅ | http=200 elapsed=1.77s |
| arm_拒收 | beat-硬水甲-fp | ✅ | local=24b5d5686b085617 server=24b5d5686b085617 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (2, 1), (2, 2), (2, 3)] |
| arm_拒收 | beat-硬水甲-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5, 6, 7]; 脊端乙:[1, 2, 3] |
| arm_拒收 | beat-硬水甲-window-mode | ✅ | 策略页=拒收 背压骨=拒收 期望=拒收 |
| arm_拒收 | beat-硬水甲-no-mix | ✅ | evict=False reject=True mixed=False added=[] removed=[] ev_seqs=[] rej_ev=1 |
| arm_拒收 | beat-硬水甲-B-isolation | ✅ | B pre_seqs=[1, 2, 3] post_seqs=[1, 2, 3] |
| arm_拒收 | beat-硬水甲-receipt | ✅ | {"ok": false, "reason": "硬水位拒收", "status": "拒收", "seq": 8, "depth": 10, "pocket_depth": 7, "hard_water": 7, "arm": "door_reject", "policy_mode": "拒收"} |
| arm_拒收 | beat-硬水甲-unchanged | ✅ | pre_fp=24b5d5686b08 post_fp=24b5d5686b08 pre_depth=10 post_depth=10 |
| arm_拒收 | beat-硬水甲-no-evict | ✅ | evict_events=0 evict_rows=0 |
| arm_拒收 | beat-硬水甲-reject-trace | ✅ | [["背压拒收", "seq=8\|pocket_depth=7\|hard=7\|gate=pocket\|new_payload_len=15"]] |
| arm_拒收 | beat-硬水甲乙-sideread | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| arm_拒收 | beat-硬水甲乙-http | ✅ | http=200 elapsed=0.14s |
| arm_拒收 | beat-硬水甲乙-fp | ✅ | local=24b5d5686b085617 server=24b5d5686b085617 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (2, 1), (2, 2), (2, 3)] |
| arm_拒收 | beat-硬水甲乙-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5, 6, 7]; 脊端乙:[1, 2, 3] |
| arm_拒收 | beat-硬水甲乙-window-mode | ✅ | 策略页=拒收 背压骨=拒收 期望=拒收 |
| arm_拒收 | beat-硬水甲乙-no-mix | ✅ | evict=False reject=True mixed=False added=[] removed=[] ev_seqs=[] rej_ev=1 |
| arm_拒收 | beat-硬水甲乙-B-isolation | ✅ | B pre_seqs=[1, 2, 3] post_seqs=[1, 2, 3] |
| arm_拒收 | beat-硬水甲乙-receipt | ✅ | {"ok": false, "reason": "硬水位拒收", "status": "拒收", "seq": 8, "depth": 10, "pocket_depth": 7, "hard_water": 7, "arm": "door_reject", "policy_mode": "拒收"} |
| arm_拒收 | beat-硬水甲乙-unchanged | ✅ | pre_fp=24b5d5686b08 post_fp=24b5d5686b08 pre_depth=10 post_depth=10 |
| arm_拒收 | beat-硬水甲乙-no-evict | ✅ | evict_events=0 evict_rows=0 |
| arm_拒收 | beat-硬水甲乙-reject-trace | ✅ | [["背压拒收", "seq=8\|pocket_depth=7\|hard=7\|gate=pocket\|new_payload_len=17"]] |
| arm_拒收 | B-whole-run | ✅ | B_final=[1, 2, 3] fp_same=True |
| arm_拒收 | cold-health | ✅ |  |
| arm_拒收 | cold-policy | ✅ | hard=7 mode=拒收 |
| arm_拒收 | cold-fp | ✅ | local=24b5d5686b085617 server=24b5d5686b085617 keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (2, 1), (2, 2), (2, 3)] |
| arm_拒收 | cold-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5, 6, 7]; 脊端乙:[1, 2, 3] |
| arm_拒收 | cold-B | ✅ | B=[1, 2, 3] |
| arm_拒收 | cold-members-reject | ✅ | A seqs=[1, 2, 3, 4, 5, 6, 7] fp_same=True |
| arm_拒收 | cold-traces-reject | ✅ | reject_kinds=['背压拒收', '背压拒收'] evictions=0 |
| half_半水1 | boot | ✅ |  |
| half_半水1 | half-start | ✅ | resp={"ok": true, "half_id": 1} |
| half_半水1 | half-not-buffer | ✅ | half_status=进行中 depth=5 |
| half_半水1 | bad-policy-硬水位为负 | ✅ | http=400 resp={"detail": "硬水位必须是≥1的整数"} |
| half_半水1 | bad-policy-缓冲上限为0 | ✅ | http=400 resp={"detail": "缓冲上限必须是≥1的整数"} |
| half_半水1 | bad-policy-背压模式乱听 | ✅ | http=400 resp={"detail": "背压模式无效（可选：挤旧/拒收/丢弃/降采样）"} |
| half_半水1 | bad-policy-冻结取值非法 | ✅ | http=400 resp={"detail": "冻结取值只能是 是/否"} |
| half_半水1 | bad-policy-硬水位类型错 | ✅ | http=422 resp={"detail": [{"type": "int_parsing", "loc": ["body", "hard_water"], "msg": "Input should be a valid integer, unable to parse string as an integer", "input": "不是数 |
| half_半水1 | bad-all-rejected | ✅ | 硬水位为负:http=400; 缓冲上限为0:http=400; 背压模式乱听:http=400; 冻结取值非法:http=400; 硬水位类型错:http=422 |
| half_半水1 | rollback-policy | ✅ | before={"hard_water": 30, "backpressure": "丢弃"} after={"hard_water": 30, "backpressure": "丢弃"} |
| half_半水1 | rollback-depth-fp | ✅ | depth 5->5 fp_same=True |
| half_半水1 | half-still-pending | ✅ | status=进行中 |
| half_半水1 | switch-reject | ✅ |  |
| half_半水1 | half-commit-fork | ✅ | {"ok": true, "admit": {"ok": false, "reason": "硬水位拒收", "status": "拒收", "seq": 6, "depth": 5, "pocket_depth": 5, "hard_water": 5, "arm": "door_reject", "policy_mode": "拒收"}} |
| half_半水1 | half-commit-no-mutation | ✅ | fp_same=True |
| half_半水1 | half-status-fail | ✅ | status=收口失败 |
| half_半水1 | half-rollback | ✅ | http=200 status=已回退 |
| guards_干扰 | boot | ✅ |  |
| guards_干扰 | beat-守卫丢弃-sideread | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| guards_干扰 | beat-守卫丢弃-http | ✅ | http=200 elapsed=0.56s |
| guards_干扰 | beat-守卫丢弃-fp | ✅ | local=2d17e5fc8c40f64b server=2d17e5fc8c40f64b keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5)] |
| guards_干扰 | beat-守卫丢弃-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5]; 脊端乙:[] |
| guards_干扰 | beat-守卫丢弃-window-mode | ✅ | 策略页=丢弃 背压骨=丢弃 期望=丢弃 |
| guards_干扰 | beat-守卫丢弃-no-mix | ✅ | evict=False reject=True mixed=False added=[] removed=[] ev_seqs=[] rej_ev=1 |
| guards_干扰 | beat-守卫丢弃-B-isolation | ✅ | B pre_seqs=[] post_seqs=[] |
| guards_干扰 | beat-守卫丢弃-receipt | ✅ | {"ok": false, "reason": "硬水位丢弃", "status": "丢弃", "seq": 6, "depth": 5, "pocket_depth": 5, "hard_water": 5, "arm": "door_reject", "policy_mode": "丢弃"} |
| guards_干扰 | beat-守卫丢弃-unchanged | ✅ | pre_fp=2d17e5fc8c40 post_fp=2d17e5fc8c40 pre_depth=5 post_depth=5 |
| guards_干扰 | beat-守卫丢弃-no-evict | ✅ | evict_events=0 evict_rows=0 |
| guards_干扰 | beat-守卫丢弃-reject-trace | ✅ | [["背压丢弃", "seq=6\|pocket_depth=5\|hard=5\|gate=pocket\|new_payload_len=10"]] |
| guards_干扰 | guard-drop-no-evict | ✅ | evictions=0 |
| guards_干扰 | guard-switch-reject | ✅ | http=200 |
| guards_干扰 | beat-守卫拒收-sideread | ✅ | {"policy": 200, "bone": 200, "wm": 200, "strip": 200, "events": 200} |
| guards_干扰 | beat-守卫拒收-http | ✅ | http=200 elapsed=0.21s |
| guards_干扰 | beat-守卫拒收-fp | ✅ | local=2d17e5fc8c40f64b server=2d17e5fc8c40f64b keys=[(1, 1), (1, 2), (1, 3), (1, 4), (1, 5)] |
| guards_干扰 | beat-守卫拒收-fp-pocket | ✅ | 脊端甲:[1, 2, 3, 4, 5]; 脊端乙:[] |
| guards_干扰 | beat-守卫拒收-window-mode | ✅ | 策略页=拒收 背压骨=拒收 期望=拒收 |
| guards_干扰 | beat-守卫拒收-no-mix | ✅ | evict=False reject=True mixed=False added=[] removed=[] ev_seqs=[] rej_ev=1 |
| guards_干扰 | beat-守卫拒收-B-isolation | ✅ | B pre_seqs=[] post_seqs=[] |
| guards_干扰 | beat-守卫拒收-receipt | ✅ | {"ok": false, "reason": "硬水位拒收", "status": "拒收", "seq": 6, "depth": 5, "pocket_depth": 5, "hard_water": 5, "arm": "door_reject", "policy_mode": "拒收"} |
| guards_干扰 | beat-守卫拒收-unchanged | ✅ | pre_fp=2d17e5fc8c40 post_fp=2d17e5fc8c40 pre_depth=5 post_depth=5 |
| guards_干扰 | beat-守卫拒收-no-evict | ✅ | evict_events=0 evict_rows=0 |
| guards_干扰 | beat-守卫拒收-reject-trace | ✅ | [["背压拒收", "seq=6\|pocket_depth=5\|hard=5\|gate=pocket\|new_payload_len=10"]] |
| guards_干扰 | ds-skip | ✅ | {"ok": false, "reason": "稀样跳过", "status": "稀样", "seq": 6, "pocket_depth": 5, "arm": "downsample_skip", "policy_mode": "降采样"} |
| guards_干扰 | ds-skip-2 | ✅ | {"ok": false, "reason": "稀样跳过", "status": "稀样", "seq": 6, "pocket_depth": 5, "arm": "downsample_skip", "policy_mode": "降采样"} |
| guards_干扰 | ds-铺垫 | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 6, "depth": 6, "pocket_depth": 6, "hard_water": 8, "arm": "normal", "policy_mode": "降采样"} |
| guards_干扰 | ds-keep | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 7, "depth": 7, "pocket_depth": 7, "hard_water": 6, "arm": "normal", "policy_mode": "降采样"} |
| guards_干扰 | ds-skip-3 | ✅ | {"ok": false, "reason": "稀样跳过", "status": "稀样", "seq": 8, "pocket_depth": 7, "arm": "downsample_skip", "policy_mode": "降采样"} |
| guards_干扰 | ds-no-evict-ever | ✅ | evictions=0 |
| guards_干扰 | force-drop | ✅ | active_before=7 resp={"ok": true, "dropped": 7} event=n=7 |
| guards_干扰 | force-not-fork | ✅ | eviction_log 为空且无挤旧事件 |
| guards_干扰 | after-force-normal | ✅ | {"ok": true, "reason": "已入缓", "status": "在缓", "seq": 8, "depth": 1, "pocket_depth": 1, "hard_water": 6, "arm": "normal", "policy_mode": "降采样"} |
| guards_干扰 | B-offline | ✅ |  |
| guards_干扰 | B-pending | ✅ | {"ok": true, "reason": "已入缓", "status": "待补", "seq": 1, "depth": 2, "pocket_depth": 1, "hard_water": 6, "arm": "normal", "policy_mode": "降采样"} |
| guards_干扰 | disconnect-record | ✅ | {"device_id": 2, "since": "2026-12-04T14:49:42Z", "pending": 1, "device_name": "脊端乙", "online": "否"} |
| guards_干扰 | replay-window | ✅ |  |
| guards_干扰 | replay-push | ✅ | {"ok": true, "sent": 1} |
| guards_干扰 | ack-landed | ✅ |  |
| guards_干扰 | guards-no-evict | ✅ | evictions=0 |
