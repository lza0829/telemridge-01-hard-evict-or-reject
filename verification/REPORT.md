# 遥测脊（telemridge）硬水位分叉 · 对拍与修复报告

- 日期：2026-12-04（UTC+8）
- 范围：`/workspace` 全栈应用（FastAPI + SQLite + Vue3），围绕题面「硬水位这一拍：挤旧腾位 vs 门口拒收，必须二选一」
- 复现入口：`bash verification/run_all.sh`
- 机器证据：[`artifacts/crosscheck_results.json`](artifacts/crosscheck_results.json)（154 项检查全量证据）、[`artifacts/crosscheck_summary.md`](artifacts/crosscheck_summary.md)（检查表）、[`artifacts/whitebox_rollback.json`](artifacts/whitebox_rollback.json)（事务回滚白盒）、[`artifacts/baseline_probe.txt`](artifacts/baseline_probe.txt)（**修复前**随仓快照的实测）
- 最终判定：**PASS —— 挤旧臂 49/49、拒收臂 47/47、半水1回滚 17/17、干扰守卫 41/41，合计 154/154；白盒回滚 PASS。两臂均为真实状态分叉，无混用、无文案糊弄。**

---

## 1. 题面契约（本报告使用的判定规则）

硬水位 `hard_water` 贴齐时，新笔（题中标签 `硬水甲`，随后紧接 `硬水甲乙`）的去向只能是以下之一，且必须由**状态与旁读证据**裁决，不能只看回执文案：

| 听法 | 回执 | 新行 | 旧行 | 成员集合（序集合指纹） | 深度 | 挤痕 |
| --- | --- | --- | --- | --- | --- | --- |
| **挤旧腾位**（`挤旧`） | `ok=true`，本笔进入 `在缓` | 新序在 `/入缓条`、`/水位读.members` | 恰好 1 行同口袋旧序消失 | **必变**：`{+新序, −被挤序}`，指纹改变 | 可仍贴硬水位（swap 后数量不变） | 事件 `挤旧腾位` 与 `eviction_log`/`/背压骨.evictions` 均点名**被挤旧序**（不是新序） |
| **门口拒收**（`拒收`/`丢弃`） | `ok=false`，业务失败 | 载荷与新序均不落缓冲 | 无旧行消失 | **逐序不变**，指纹不变 | 不借本笔上升 | 只有 `背压拒收`/`背压丢弃`（指向本次新尝试序）；**零**挤旧记录 |

红账情形（harness 一律判 FAIL）：听挤旧却成员集合未变/无挤痕；听拒收却硬水甲已在缓或旧行被挤；同一拍既出拒收证据又出挤旧证据（「既拒收又挤旧混用」）；只抄深度条数就宣称成员变了；用 `稀样跳过`、`急抛整清`、`断线待补` 冒充本题分叉；第二笔改变听法（翻听）。

附加不变量：

1. 先抄 `硬水位/深度/成员指纹`，再写硬水甲，再对拍回执成败、新行、旧行、挤痕、深度。
2. 改硬水位半截失败：策略页、深度、成员指纹三者同回。
3. 脊端乙（device 2）口袋的深度与成员，不被脊端甲（device 1）这次硬水事件拖改。
4. 深度仍低于硬水位的 `未硬1甲` 必须普通入缓成功且不走挤旧；其载荷长度与 `硬水甲` 载荷长度**不同**（实测 12 vs 15；第二笔 17）。
5. 同一刷新窗内 `策略页`、`背压骨`、`水位读`、`入缓条`、`事件` 同窗一致地只支持一个臂；缺背压骨旁读时挤旧臂对拍先停（harness 把旁读齐全设为硬检查）。
6. 冷启动（重启进程、同一 SQLite 文件）后，硬水位、深度、成员指纹、本笔去向与挤痕/拒收事件仍可读。

---

## 2. 现场勘查：随仓快照原本只有「门口臂」，没有挤旧臂

先在**未改动的原始代码**上起服务（端口 13101、独立 DB），按题面剧本实测，记录于 [`artifacts/baseline_probe.txt`](artifacts/baseline_probe.txt)：

- 种子：脊端甲 5 行（seq 1–5，`在缓`），策略 `cap=40 soft=20 hard=30 backpressure=丢弃`。
- 把 `hard_water=5` 后深度恰为 5（贴硬）。写 `硬水甲·HARD-A-0001`（len=15）：
  - 回执 `{"ok": false, "reason": "硬水位丢弃", "status": "丢弃", "seq": 6}`；
  - 深度仍 5；`/入缓条` 无该载荷；成员集合不变；
  - 事件只有 `背压丢弃 seq=6|depth=5`——指向**新尝试序 6**，没有任何旧行被挤。
- 切 `拒收` 模式：同样门口失败、成员不动。
- `POST /策略页 {"backpressure":"挤旧"}` → **400 `背压模式无效`**：代码里根本不存在挤旧腾位路径（`backend/app/services/telem.py` 原 `admit_sample` 只有 `丢弃/降采样/拒收` 三个分支，`丢弃` 也是丢新笔而非挤旧行）。
- `/水位读` 只回深度计数与水位，**没有序集合指纹/口袋拆分**；`/背压骨` 与 `/策略页` 是同一裸 policy 行，无挤痕旁读；`set_policy` 仅校验模式白名单，数值可任意落库，没有「改硬水位失败同回」的校验闸门。

结论：**原快照把硬水位这一拍实现成了纯粹的门口拒收（`丢弃`/`拒收` 两个标签），题面要求的「挤旧腾位」臂在系统中不存在，也缺少判成员变化所需的指纹与挤痕旁读。** 按题面「不能只改回执文案糊弄……必须二选一、两臂都要能验」，我没有改文案冒充，而是把挤旧臂作为**真实的状态分叉**补齐，并让两臂都可被独立对拍。

---

## 3. 实现（改动均在 `/workspace`，未触碰验证脚本之外的运行数据）

### 3.1 策略听法：四个规范模式，二选一互斥

`backend/app/services/telem.py`：

- 规范值：`挤旧`（挤旧腾位臂）、`拒收`（门口拒收臂）、`丢弃`（硬水位丢新笔，同属门口拒收家族，仅回执/事件文案不同）、`降采样`（稀样支线，独立）。
- `normalize_backpressure()` 接受题面可能出现的别名（`挤旧腾位`/`腾位入缓`/`evict`、`门口拒收`/`reject`、`drop`、`downsample` 等）并归一到规范值；非法模式在写库前 400。
- `POST /策略页`（`backend/app/routers/api.py`）改为**先 `_validate_policy_fields` 后 UPDATE**：整数类型/下界（`hard_water≥1`、`buffer_cap≥1`、`downsample_n≥1`、`soft_water≥0`、`replay_window_sec≥0`）、`frozen∈{是,否}`、模式可归一；非法一律 400/422，且发生在任何写操作之前；整个请求在 `app.db.db()` 事务内，异常即 rollback。刻意不做 `soft≤hard≤cap` 之类跨字段联动强校验，以兼容只提交部分字段的既有前端/调用方。

### 3.2 挤旧臂：真删旧行 + 真插新行 + 全链路留痕（同一事务）

`_evict_old_and_admit()`（`telem.py`）：

- **选行算法（题面不规定，实现自定并留痕）**：只在**本次入缓的脊端口袋**内，对 `status IN ('在缓','待补')` 的行按 `buffer_rows.id ASC` 取第一行——`id` 单调递增，即最早入缓的 FIFO 旧行（题面所说「更早的在缓行」）。算法标识 `oldest_fifo_by_id_same_pocket` 写入证据。
- **锁**：进入临界区先 `BEGIN IMMEDIATE` 取 SQLite 写锁，把「读深度→选 victim→DELETE→INSERT 新笔→计数维护→写 `eviction_log`→写事件→刷新投影」压进一个串行事务，由外层 `db()` 上下文统一 commit；任一步失败整体回滚（白盒已证）。
- 被挤行从 `buffer_rows` **物理删除**（成员集合真正变化），其身份永久落在：
  - 新表 `eviction_log`（`backend/app/db.py` 新增，`CREATE TABLE IF NOT EXISTS`，旧库启动自动补表）：`device_id, evict_row_id, evict_seq, payload, payload_len, new_seq, depth_before, depth_after, algo, at`；
  - 事件流 `events`，kind=`挤旧腾位`，detail 含可正则核到的 `evict_seq=<被挤序>|evict_row_id=...|new_seq=<新序>|depth_before/after|hard|algo|gate=pocket`；
  - 回执 `evicted{seq,row_id,payload,payload_len,status,at,algo}` 与 `eviction_trace`。
- 离线端口袋若 victim 是 `待补` 行，同步把 `disconnects.pending` 减一，保证计数一致；新笔按在线/离线落 `在缓`/`待补`。
- 回执 `ok=true`、`arm="evict_old"`、`pocket_depth` 仍等于硬水位（swap 数量守恒），并附全局 `depth`。

### 3.3 门口拒收臂：纯净不动

`admit_sample()` 在 `pocket_depth >= hard_water` 且模式为 `拒收/丢弃` 时：只写一条 `背压拒收`/`背压丢弃` 事件（detail 带本次 `seq`、`pocket_depth`、`hard`、`new_payload_len`），返回 `ok=false, arm="door_reject"`；**不 INSERT、不 DELETE、不写 eviction_log**。`降采样` 的跳过/保留语义保持原样（跳过返回 `稀样`，命中 `seq%N==1` 的保留样落到普通入缓），与本题分叉完全隔离。

### 3.4 脊端口袋口径与乙端隔离

硬水位判定与挤旧选行都改为**按 incoming device 的口袋深度** `active_depth(conn, device_id)`；`/水位读` 同时保留历史的全局 `depth`（所有活跃行）与新增 `pockets[]`（每端 `depth/seq_set/fingerprint/over_hard/members`）。因此甲贴硬、甲挤旧在结构上不可能动到乙；harness 还在每拍与整段后逐序比对乙指纹。

### 3.5 成员指纹旁读（序集合摘要，非条数）

`telem.digest_keys()` 对 `["device_id:seq", ...]` 排序后取 SHA-256；`/水位读` 返回 `fingerprint`（另给 `member_digest/seq_fingerprint/seq_set/members` 别名）与每口袋指纹。`/对读脊` 的 `watermark` 改用同一 `watermark_view()`，投影串追加 `成员指纹=<前16>` 与 `口袋[脊端甲=n,脊端乙=n]`。harness 不采信服务端摘要，而是用 `/入缓条` 原始行自行重算 SHA-256 比对（154 项中含逐拍一致性检查，全部一致）。

### 3.6 背压骨同窗旁读

`GET /背压骨`、`/稀样骨`、`/策略页` 共用的 policy 读取现在额外返回 `evictions`（最近 20 条挤旧记录，含被挤序）与 `backpressure_conclusion`（一句话裁决）。`POST /策略页` 返回体同样带这两项。这样「策略页硬水位 + 背压骨背压结论」在同一响应族同窗可对，挤旧臂的被挤序可在**事件或背压骨**任一旁读核到。

### 3.7 前端（产品页同步暴露证据，且生产构建通过）

- `frontend/src/views/Backpressure.vue`：模式下拉新增「挤旧（挤掉本端最旧行，新笔腾位入缓）」，并新增「挤旧痕旁读」表（痕 id/端/被挤序/新笔序/挤前挤后深度/算法/时间）与结论行。
- `frontend/src/views/Watermark.vue`：全局深度/水位卡之外，展示全局序集合指纹、可展开序集合，以及每个脊端口袋的深度/硬水位/序集合/口袋指纹/贴硬标记。
- `frontend/src/views/Verify.vue`（对读脊）：增加成员指纹与各口袋序集合行。
- `npm run build` 通过（39 模块，产物 `dist/`；`node_modules`/`dist` 已被 `.gitignore` 忽略；新增 `frontend/package-lock.json`）。后端 `py_compile` 全过。

---

## 4. 对拍执行与关键证据

`verification/harness/crosscheck.py`（纯标准库）为每个场景**自启独立 uvicorn + 独立 SQLite + 随机端口**，剧本结束后对两臂执行**杀进程→同库重启**的冷启动核验。最终一次 `bash verification/run_all.sh`：**154/154 PASS，退出码 0，日志无 FAIL**（[`artifacts/run_all_final.log`](artifacts/run_all_final.log)、[`artifacts/crosscheck_results.json`](artifacts/crosscheck_results.json)）。

### 4.1 剧本（两臂同剧本，仅听法不同）

1. 写策略 `cap=40 soft=3 hard=7 mode=<臂>`；抄 `策略页/背压骨/水位读/入缓条/事件` 同窗基线，校验四类旁读齐全、指纹自洽。
2. 脊端乙先写 3 行 `脊端乙口袋样-01..03`（B 基线 `seq_set=[1,2,3]`）。
3. 校验载荷长度：`硬水甲`=15、`硬水甲乙`=17、`未硬1甲-普通入缓旁证串`=12，**硬水甲 ≠ 未硬1甲**。
4. 写 `未硬1甲`：甲口袋深度 5 < 7 → `ok=true arm=normal seq=6`，增量恰为 `{(1,6)}`，无挤旧事件。
5. 写 `堆位填充-A7-行`（决策时深度 6<7）→ `seq=7`，甲口袋堆到 `[1..7]`、深度 7 贴硬；记录拍前全局/甲指纹。
6. **硬水甲**（第一笔）→ 立即 **硬水甲乙**（第二笔，不改策略）。
7. 每拍做五向对拍与分类（evict/reject/mixed），并比对乙口袋。
8. 杀进程、同 DB 冷启动，重读全部事实。

### 4.2 挤旧臂实测（`arm_挤旧` 49/49）

| 拍 | 回执 | 集合增量 | 被挤（事件/背压骨/回执三处一致） | 甲深度/指纹 | 分类 |
| --- | --- | --- | --- | --- | --- |
| 硬水甲 | `ok=true arm=evict_old seq=8` | `+{(1,8)} −{(1,1)}` | `evict_seq=1`（温21.0，row_id=1） | depth=7 仍贴硬；指纹 `24b5d568…→9dbb400d…` 变 | `evict=True reject=False mixed=False` |
| 硬水甲乙 | `ok=true arm=evict_old seq=9` | `+{(1,9)} −{(1,2)}` | `evict_seq=2`（温21.2，row_id=2） | depth=7；指纹 `9dbb400d…→c6752856…` 变 | 同上，**未翻听** |

冷启动（同库重启）后：策略仍 `hard=7/挤旧`；甲活跃序 `[3,4,5,6,7,8,9]`，两笔硬水载荷都在 `/入缓条`，被挤序 1/2 不再出现；`eviction_log` 为 `(evict_seq=1→new_seq=8)`、`(2→9)`，事件流两条 `挤旧腾位` 可核；乙仍 `[1,2,3]`、指纹与基线一致。独立直读 SQLite（`runtime/crosscheck_evict.db`）结果与 HTTP 对拍完全一致。

### 4.3 拒收臂实测（`arm_拒收` 47/47）

| 拍 | 回执 | 集合/指纹/深度 | 旁读 |
| --- | --- | --- | --- |
| 硬水甲 | `ok=false arm=door_reject status=拒收 seq=8`（注意 seq=8 是计算出的尝试序，行未插入） | `added=[] removed=[]`；全局指纹 `24b5d568…` 拍前拍后**相同**；全局深度 10（甲7+乙3）不变 | 1 条 `背压拒收 seq=8\|pocket_depth=7\|hard=7\|new_payload_len=15`；`evictions=[]` |
| 硬水甲乙 | 同样失败 `seq=8`（因首笔未建行，MAX(seq) 仍为 7） | 指纹仍 `24b5d568…`；成员仍 `[1..7]` | 第二条 `背压拒收`（`new_payload_len=17`）；零挤痕，**未翻听** |

冷启动后：策略仍 `hard=7/拒收`；甲 `[1..7]`；两笔硬水载荷在缓冲中均不存在；两条拒收事件持久可读；`eviction_log` 为空；乙 `[1,2,3]` 不变。独立直读 `runtime/crosscheck_reject.db` 一致。

### 4.4 半水1 / 改硬水位半截失败同回（`half_半水1` 17/17）

- 先开半缓 `半水1-改硬水位未确认`（`/半缓途/开始` → half_id=1，状态 `进行中`），确认半缓表不进 buffer 成员、深度仍 5。
- 五笔非法策略更新全部被挡：`hard_water=-5`→400、`buffer_cap=0`→400、`backpressure=乱听模式`→400、`frozen=也许`→400、`hard_water="不是数"`→422。
- 每次失败后重读：策略七字段与改前完全一致（`hard=30/丢弃`），`/水位读` 深度=5、指纹与基线相同、入缓条序集合相同；半水1 半缓记录仍 `进行中`。
- 切 `hard=5/拒收` 后开第二笔半缓 `半水1-收口撞硬水` 并收口：`admit.ok=false, arm=door_reject`（半缓收口走同一个 `admit_sample`，绕不开分叉），半缓行标记 `收口失败`，缓冲指纹不变；第一笔半水1 走回退 → `已回退`。
- 白盒补充 [`whitebox_rollback.json`](artifacts/whitebox_rollback.json)：在 `db()` 事务内先 `UPDATE policy SET hard_water=999` 并插一条 `WHITEBOX` 事件，再抛 `RuntimeError`；新连接读到 `hard_water=30`、幽灵事件 0、事件总数不变 → **事务整体回滚 PASS**；校验函数对 5 类非法字段全部拦截、别名 `腾位入缓→挤旧` 归一成功。

### 4.5 干扰支线守卫（`guards_干扰` 41/41）

- `丢弃` 模式打 `守卫-丢弃新笔-01`：分类为纯拒收臂（`reject=True`），回执 `arm=door_reject/status=丢弃`，零挤旧；随后切 `拒收` 打 `守卫-拒收新笔-02` 同样纯净（harness 显式先切模式再拍，验证模式切换）。
- `降采样 N=3`：`稀样跳过-01/02`（seq=6，6%3≠1）均 `ok=false status=稀样`、有 `稀样跳过` 事件、缓冲不动；铺垫行 seq=6 普通入缓后，`hard=6` 下 `稀样保留-SEQ7`（seq=7，7%3==1）按原语义普通入缓（`arm=normal`），随后 seq=8 又跳过；全程 `eviction_log=[]`。
- `急抛钮`：返回 `dropped=7` 与拍前活跃深度一致，所有活跃行置 `丢弃`、水位深度归 0、留 `急抛 n=7` 事件；但**无** `挤旧腾位` 记录——整清被分类为独立机制，不冒充单笔挤旧；急抛后新笔 `急抛后-恢复入缓` 普通成功（seq=8，序按全表 MAX 递增）。
- `断线待补`：乙标离线 → `断线待补-乙-01` 落 `待补`、`断线签 pending=1/since` 有值 → `补传窗/推送 sent=1` → 行转 `已发`、`回执核` 出现 `补传-1` 回执、乙恢复在线；全程零挤旧。

---

## 5. 题面条款 → 验证落点对照

| 题面要求 | 落点（代码/证据） | 结果 |
| --- | --- | --- |
| 硬水拍必须二选一，不能只改回执文案 | 新增真实 `挤旧` 状态路径；harness 用集合差+痕迹+回执三方裁决 | PASS |
| 听挤旧：本笔必须在缓，须有可核被挤/丢弃痕迹，深度可贴硬但成员集合必变（旧走新在） | `telem._evict_old_and_admit`；结果 4.2 两拍 `+新−旧`、三处挤序一致 | PASS |
| 听拒收：本笔必须失败，集合不变，不得挤旧，深度不借本笔上升 | 拒收分支；结果 4.3 指纹逐拍相同、零 eviction | PASS |
| 挤旧却集合未变/无挤痕，或拒收却甲已在缓/旧行被挤 = 错账 | harness `hard_beat` 分类器把这些判 `mixed_red/FAIL`（本轮无触发） | PASS |
| 挤哪行算法、锁怎么拿不写 | 自定 FIFO 最旧同口袋 + `BEGIN IMMEDIATE`，算法名与选行依据落 `eviction_log.algo`/事件 | 已实现并留痕 |
| 两臂都要能验：先堆到硬再写硬水甲 | 两独立场景同剧本，硬=7，种子5+未硬1+填充=7 后打两笔 | PASS |
| 改硬水位半截失败：深度、成员集合、策略同回 | 4.4 五笔非法更新黑盒 + 白盒事务注入 | PASS |
| 脊端乙口袋深度与成员不被甲硬水拖改 | 口袋级门控/选行；每拍 + 整段 + 冷启动三次比对乙 `[1,2,3]` 指纹 | PASS |
| 低于硬的未硬1甲普通入缓成功且不走挤旧；两载荷不等长 | `below-ok/below-no-evict/below-delta/payload-len-diff`（12≠15） | PASS |
| 对读脊区分「腾位入缓」与「拒收未动缓冲」 | `/对读脊` 带指纹/口袋；harness 对拍分类；`crosscheck_results.json` classification | PASS |
| 连续两笔硬水第二笔不得翻听 | 两臂各连打两笔并复查策略模式；挤旧连挤 seq1→2，拒收连拒 | PASS |
| 先抄硬水位/深度/成员指纹再入缓，对拍五要素 | `bundle()` 拍前快照 + 拍后对拍，证据 JSON 含 pre/post 指纹与 delta | PASS |
| 缺入缓条/水位读/成员旁读无法对拍 | `sideread-ready/beat-*-sideread` 硬检查；指纹用入缓条独立重算 | PASS |
| 冷启动后硬水位、深度、成员指纹、本笔去向仍可读 | 两臂 `server.restart()` 同库核验 + 直读 SQLite | PASS |
| 硬水下「既拒收又挤旧」混用即红 | `no-mix` 检查与 `mixed_red` 规则；两臂分类互斥 | PASS |
| 稀样跳过/急抛整清/断线待补不得冒充分叉 | guards 场景 41 项，三条支线各自留证且 `eviction_log` 恒空 | PASS |
| 硬水甲载荷与未硬1甲旁证串不同长 | 运行时断言 15≠12（另第二笔 17） | PASS |
| 同一刷新窗三读只支持之一 | 每拍同窗抓取 5 个端点并断言策略页=背压骨=听法、观测臂唯一 | PASS |
| 挤旧臂被挤行的序须在事件或背压骨旁读核到；拒收臂不得伪造挤痕 | 事件 `evict_seq=` + `/背压骨.evictions` + 回执三处；拒收臂 evictions 恒空 | PASS |
| 硬水甲成功后立刻写硬水甲乙，第二笔同听法 | 两臂 beat2 全部断言 | PASS |
| 指纹可用序集合摘要，禁止只抄深度条数宣称成员变 | SHA-256(排序 `dev:seq`)；harness 独立重算比对；报告全部以序集合 delta 表述 | PASS |
| 策略页硬水位与背压骨结论同窗；缺背压骨旁读时挤旧臂对拍先停 | 同函数同源返回 + `window-mode`/`sideread` 闸门 | PASS |

---

## 6. 复现方式与产物

```bash
# 一键：建 venv（如需）→ 154 项黑盒对拍（自启 4 组隔离服务、含冷重启）→ 白盒回滚
bash /workspace/verification/run_all.sh

# 或分步：
/workspace/.venv/bin/python /workspace/verification/harness/crosscheck.py      # 退出码 0=全绿
/workspace/.venv/bin/python /workspace/verification/harness/whitebox_rollback.py
python3 /workspace/verification/harness/baseline_probe.py http://127.0.0.1:13101/api  # 原始快照行为（需先按第2节起旧码）
```

产物（`/workspace/verification/`）：

- `harness/crosscheck.py`：对拍 harness（标准库，自管服务生命周期）。
- `harness/whitebox_rollback.py`：事务回滚/校验闸门白盒。
- `harness/baseline_probe.py`：修复前行为探针。
- `artifacts/crosscheck_results.json`：154 条检查 + 每拍完整证据（回执、delta、痕迹、指纹、分类、旁读状态）。
- `artifacts/crosscheck_summary.md`：可读检查表。
- `artifacts/whitebox_rollback.json`、`artifacts/baseline_probe.txt`、`artifacts/live_readonly.txt`、`artifacts/run_all_final.log`、`artifacts/server_*.log`。
- `runtime/crosscheck_*.db`：四个场景的持久化库（可直接用 sqlite3 复核）；`runtime/live_13100.log` 为常驻服务日志。

当前还在本机 **13100** 端口运行修复后的 API（`0.0.0.0:13100`，DB=`/workspace/data/telemridge.db`，全新种子：甲 5 行、`hard=30/backpressure=丢弃`，仅做过只读核验，未被对拍污染）：

```bash
curl -s http://127.0.0.1:13100/api/健康
curl -s http://127.0.0.1:13100/api/水位读 | python3 -m json.tool
# 手动验挤旧臂（会改动该库；验完可删库重启）：
curl -s -X POST http://127.0.0.1:13100/api/策略页 -H 'Content-Type: application/json' \
  -d '{"hard_water":5,"backpressure":"挤旧"}'
curl -s -X POST http://127.0.0.1:13100/api/入缓条 -H 'Content-Type: application/json' \
  -d '{"device_id":1,"payload":"硬水甲·手动复验"}'
# 停服： kill $(cat /workspace/verification/runtime/live_13100.pid) （实际 uvicorn 子进程见 ps）
```

Docker 路径未在本容器验证（环境无 docker 二进制），但 `backend/Dockerfile` 依赖与启动命令不变，前端 `npm run build` 已通过；`docker compose up --build` 会用同一套代码与 `/data/telemridge.db`（宿主 `/workspace/data`）。

## 7. 改动文件

- `backend/app/services/telem.py`：模式归一、口袋深度、序集合指纹、`watermark_view`、`recent_evictions`、`policy_conclusion`、挤旧原子臂、拒收/降采样分支收口、投影增强。
- `backend/app/routers/api.py`：`/水位读`、`/对读脊` 改用 `watermark_view`；策略 GET 三别名附带挤痕/结论；`POST /策略页` 先校验归一后落库并返回证据。
- `backend/app/db.py`：新增 `eviction_log` 表。
- `frontend/src/views/Backpressure.vue`、`Watermark.vue`、`Verify.vue`：挤旧选项与挤痕表、指纹/口袋旁读、对读指纹行。
- `.gitignore`：忽略 `verification/runtime/`。
- 新增 `frontend/package-lock.json`、`verification/`（harness、artifacts、报告、run_all.sh）。

未做 git commit（按约定等用户明确要求）。

## 8. 最终结论

随仓快照的硬水位拍**原本只听门口拒收**（`丢弃`/`拒收`，且 `挤旧` 模式直接 400），不满足题面「两臂都要能验、必须二选一且状态可核」。已在产品代码中把**挤旧腾位**实现为与**门口拒收**严格互斥的真实状态分叉，并补齐序集合指纹、被挤序痕迹（事件+背压骨+eviction_log）、口袋隔离、策略失败同回、冷启动可读与前端旁读。最终对拍 **154/154 全绿**：挤旧臂两笔硬水分别真的挤掉甲口袋最旧序 1、2 并让硬水甲/甲乙入缓（成员集合逐拍变化、深度贴硬、乙口袋不动、第二笔不翻听、冷启动可核）；拒收臂两笔硬水均失败且缓冲指纹/集合/深度逐拍不变、零挤痕、冷启动可核；半水1 非法改硬水位全部同回；稀样/急抛/断线三条干扰支线均未冒充分叉。
