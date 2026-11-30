# 证据摘要：审稿人视角（2026-11-24）

## 数字速览（单页，2026-11-30）

供operator挑选的应用与功能数字；完整逐臂、失败和准备记录均在§九。

| 范围 | 已测数字与比较条件 | Job | 记录 · commit |
|---|---|---|---|
| 整镜像 | 每负载10对；Native/AOT吞吐成本比 nginx **1.142**、PG **1.058**、Redis GET/SET **1.014/1.067**。 | 1950–1952 | [nginx](../../experiments/final-real-applications/nginx-1950/analysis.md) · `22c261a3be`；[PG](../../experiments/final-real-applications/postgres-1951/analysis.md)；[Redis](../../experiments/final-real-applications/redis-1952/analysis.md) · `b8975db07e` |
| 上游整组件 | virtio-net五对 HTTP **+4.357115%**、p99 **−4.608415%**；ext4五对PG差 **−32.625 TPS**。 | 2235/2259 | [live](../../experiments/final-real-applications/upstream-live-20261128/analysis.md) · `152d7924d0` |
| case 1 独立配置 | process/cgroup映射selected **7/7**、peer **0/7**；另Wine **16,384** 值一致（分开实验）。 | 1912/1913/1918/1919；Wine reader2172 | [config](../../experiments/case1-per-process-config/final-20261122/analysis.md) · `5a6e388212`；[Wine](../../experiments/case1-per-process-config/wine-20261123/analysis.md) · `9f5017bf63` |
| HTTP fast path | Apache五对 **+622.1143% / p99−6.76ms**；nginx静态GET **+473.2273% / −5.542ms**。 | 2937/2159 | [Apache](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md) · `5e9fdf0f4d`；[nginx](../../experiments/usecases/uc1-specialized/nginx-http-20261128/analysis.md) · `f9753fde9b` 另3088单candidate：55,699.48req/s、p9914.91ms、实际1verified1trusted（74d67cdda4）；非新配对ratio。 |
| KV fast path | Redis GET五对 **+144.9179% / −2.016ms**；immutable Memcached **+115.056840% / −0.368ms**。 | 2144/2984 | [Redis](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md) · `364b9e50cc`；[Memcached](../../experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md) · `ecc5e7fd3e` 另3089单candidate：64,157.31GET/s、p999.343ms、实际1verified1trusted（74d67cdda4）；非新配对ratio。 |
| case 2 自改作用域 | 提案1875：LLVM **−40.947779s**，Linux **−1.573127s**；npm **+19.159s**（套件105/107 passed）。 | 2026/2011/2064 | [LLVM](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/llvm-1875-plan.md) · `4e5f4d5fd6`；[Linux](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-1875-plan.md) · `e63071434f`；[npm](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/npm-1875-plan.md) · `4bed2cc9fa` |
| case 3 共存 | packed AOT保留计时9对：PG **+27.68%**、完成间隔p99 **−23.52%**，执行p99 **+19.60%**。 | 2780/2905 | [packed](../../experiments/perf/realtime/scoped-sleeper-20261129/packed-summary.json) · `4147d24737` |
| case 4 请求 | 固定两类URI五对：selected **+296.601756%**、p99 **−1.000ms**；原服务类 **+12,645.91req/s**。 | 2303 | [URI](../../experiments/usecases/uc1-specialized/request-http-20261123/cohort-2303/analysis.md) · `93d11219ec` |
| case 5 应用 | nginx verified-view **5,932.42** vs gVisor **637.83req/s**（观测比9.30，各1臂，非配对）。 | 1622/2008 | [view/gVisor](../../experiments/case5-verified-view/gvisor-20261127/analysis.md) · `370426148f` |
| view 功能 | timestamp **rc1→0→1**（外/修正/冻结）；clone_mnt允许copy→**EINVAL（test rc0→1）**。inside请求 **1,368verified/0trusted**、绑定1,334；BTF **rc1→0** 的改变体为trusted，inside **1,368verified/2trusted**；完整mount程序 **1pass5fail→6pass0fail**，改变体verified。 | 2368/2369/2423；2945/2957；3058/3059；3065/3066 | [timestamp](../../experiments/case5-verified-view/tstamp/analysis.md) · `45ea027319`；[mount](../../experiments/case5-verified-view/mount/analysis.md) · `65d7797dfe`；[BTF](../../experiments/case5-verified-view/tstamp/analysis.md) · `66e795c644`；[上游mount](../../experiments/case5-verified-view/mount/analysis.md) · `323f2ec422` |
| scheduler feature | NI_RANDOM on→split：nginx p99 **80.72→45.04ms**；CockroachDB **1,736.2→1,654.5ops/s**、p99 **486.5→318.8ms**。 | 2944 | [NI_RANDOM](../../experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md) · `e5f0e0d7dd` |
| 作用域tick/PG | 256 clients三窗TPS **10,902.03/11,766.68/10,390.96**；候选对前/后 **+7.931096%/+13.239593%**；3070 global/scoped对image **+13.437825%/+9.436436%**，scoped对global **−3.527386%**，未见global邻居吞吐损失（固定顺序）。 | 3001；3070 | [sched_tick](../../experiments/perf/realtime/preempt-none-20261130/analysis.md) · `448272ae92`；[global/scoped](../../experiments/perf/realtime/preempt-none-20261130/analysis.md) · `64c1aa006e` |
| regression pins | UDP **4.928643×/3.556751× reported-attempt pps**（非交付）；ext4 **+0.010µs/call/+3.952569%**（folio未知）。 | 3015/2998 | [UDP](../../experiments/usecases/uc1-specialized/udp-reconnect-regression-20261130/analysis.md) · `64842d2dbb`；[ext4](../../experiments/usecases/uc1-specialized/ext4-overwrite-regression-20261130/analysis.md) · `8636bb854a` |
| mutable fallback | 三mix Total **−3.612468%/−16.307677%/−5.860952%**；30个final值均匹配Native；3入口组件保留，非持续mutable加速。 | 3022–3024 | [mutable](../../experiments/usecases/uc1-specialized/memcached-mutable-20261130/analysis.md) · `883480240b` |
| TCP task view | CUBIC **6/6 entries+1/1 ops** 回滚；**1 nginx socket** callback命中；仍有 **4 WAIT/256of512键不符**，job1。 | 3035 | [CUBIC](../../experiments/perf/tcp-congestion-20261130/analysis.md) · `a08e297386` |
| TTWU_QUEUE服务 | 3056 trusted：global-off对首窗：nginx **+17.245% RPS/−76.046% p99**，PG **+69.737% TPS**；scoped PG **89,609.926130 TPS**。首窗PG warmup **0tx**，固定顺序、两发布各1trusted/0verified，无body-hit。；3085 normal **1verified/0trusted**，PG scoped **84,943.903391TPS**，nginx global/scoped p99 **609.07/36.67ms**。 | 3056；3085 | [TTWU](../../experiments/perf/realtime/scheduler-scopes-20261130/ttwu-analysis.md) · `2423a9ad29` ；[normal](../../experiments/perf/realtime/scheduler-scopes-20261130/analysis.md) · `4481c10fe6` |
| slab-free zeroing两root | PG global/scoped **11,203.873633/10,842.923945 TPS**；scoped/global **−3.221651%**，HTTP selected/peer **−5.514381%/−6.216995%**；**2trusted/0verified**，warm0tx、无per-object erasure见证。 | 3073 | [slab](../../experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md) · `41b6766afd` |
| DNS/TCP | 五对completed-QPS中位 **8.012075×（6.020009–10.438653×）**；peer吞吐 **−3.596641%**、pair4 p99 **+51.05ms**；**1lost、2trusted/0verified**。预检10byte比较0mismatch/2fast replies100wireB另保留。 | 3078；3079 | [DNS](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md) · `172c0b25c1`、`800d6e2ccf` |

**读法**：只作数字选择页；完整逐臂、准备、失败及缺失均保留在§九和链接记录。比值方向按行定义；共享host/顺序窗不等于独立因果。Fast paths限固定key/payload；case3为保留计时且有findings/缺失；view/gVisor跨image/host单臂。Trusted compat是隔离，不是verification；verified view不代表所有callee或全kernel均verified。

---

读取时间 2026-11-24 23:20–23:40 UTC，读取的 origin/main 为 ddecdcdb79；**11-25、11-27/28、11-29 三节及正文里带日期的括号是后来补的**，每条都按当时发布的记录重写，未回改 11-24 的读数。只读 Git 里已发布的 analysis.md、CSV、docs/evaluation.md、docs/paper-1201/{todo.md,rq.md,draft/}。最终镜像是内核 c6426300d8（下称 c642）的 Native 和 AOT。没有运行任何作业。

状态的含义：
- 完成：问题要求的数字已在 c642 上测出并发布；
- 部分：有一部分数字，或数字来自旧镜像、共享主机单窗口、只有准备没有运行；
- 缺失：决定性的数字没有。

问题来源：operator 的十二个审稿项；docs/evaluation.md 的 RQ1–RQ7；todo.md 的 A1–A7、B1–B3 和 1–26 项。

---

## 一、十二个审稿项

### 1. 整个组件换成真正不同的上游实现，应用一直在跑，测出差别；两个进程跑不同组合 —— 部分

已有证据：
- virtio-net 换成 v7.2-rc1 版本：101 个程序（96 个入口加 6 个操作表）。Native、AOT 各 10 对交替启动（**11-23 的 2324/2325**，trial 1795437921753193887 / 1795437922538605939；与 11-28 更新流复用了同一对 job 号），40 臂全部干净，HTTP、Redis 字节比较 0 错。上游/镜像的中位比：Native 选中 HTTP 吞吐 0.983、AOT 0.995；p99 为 1.030、0.993。来源 experiments/final-real-applications/virtio-ten-pairs-20261123/analysis.md（acd954a799）。
- virtio-net 同一次启动 11 段 10 次切换（**2423 是 AOT、2424 是 Native**）：选中 HTTP 吞吐 Native 0.992269、AOT 1.035117；p99 Native 1.026654、AOT 0.997394。来源 component-within-boot-20261123/analysis.md（9644c7d158）。
- ext4 换成 v7.2-rc1 版本：692 个组件、842 个程序。Native 2381、AOT 2394 单次全包通过（**11-23 的 job 号；store 里 2394/2396/2397 已被 11-29 的新 job 复用，同号不同日**）：800 个入口和 36 个操作表发布、回滚 0 错，842 个 trusted、0 个 verified。
- ext4 编译加三服务，10 对交替（下表每个比值都是**十对各自比值的中位**，不是两组中位之比；每臂 image 是镜像、upstream 是上游版本）：
  - AOT 2397（11-23，4301a078e2；`paired-aot-2397`）：nginx 吞吐 0.904079、p99 1.391724，PostgreSQL 0.964495（p99 1.031322），编译 1.007918，Redis SET/GET 0.996952/0.964708；
  - Native 2396（11-23，e30fbbb2b6；`paired-native-2396` 第 19、38 行）：nginx 0.981927（p99 0.876086）、Redis SET 2.268684、GET 2.569753，PostgreSQL 0.948201。两臂 vCPU 运行队列等待中位 347.8 s 对 49.8 s，差别来自主机争用。
- ext4 AOT 同一次启动 2471（956f7976ff）：HTTP 吞吐 0.956，PostgreSQL 0.968，PostgreSQL p99 1.036，Redis 1.02。
- 两个 cgroup 同时跑不同组合：
  - Native 2385（todo 第 1 项）：单窗口，selected/peer 3021.9/3029.6 RPS；
  - AOT 2400（scoped-aot-2400，d54572b111）：selected cgroup 13 跑上游 ext4，peer cgroup 28 跑镜像 ext4；nginx PID 101 在 ext4_file_read_iter（program 236）上有硬件命中；4000 个键 0 错。

还缺：
- ~~测出的差别全在主机争用范围内…目前没有一个"换实现带来可测差别"的结果。~~ **11-28 有两个**：virtio-net 整驱动在线换上 2235 在同一 boot 的 11 个交替窗口里把选中 HTTP p99 压低 **−0.482290 ms（−4.61%）**、吞吐抬高 **+4.36%**（152d7924d0）；高频切换 2273/2274 的 101 段 / 100 次更新全部 rc 0，括号内最大响应间隔 10.935 / 26.446 / 51.933 ms（min/中位/max，b5d78b99c3）。两者都是 trusted 层、单 boot，且各分析写明不作因果归因之外的外推。
- "真正不同"偏弱：v7.1.8 到 v7.2-rc1 之间，ext4 路径历史里只有 27 条提交记录（24 条普通 + 3 条 merge，后者只是整编依赖的清单）、其中 **14 个运行时候选**（而这 14 个里 4 个与前一版**字节相同**、只有 11 个真正上线），virtio-net 只有 2 条普通提交（`update-stream-20261124/analysis.md` 第 23、165、400 行）。拥塞控制、调度器的整体替换没有做。case 3 的 sched/time 版本是同源 unroll4 对照，receipt 返回 -1，带 848 条 pipeline findings。
- 所有整组件运行都在 trusted 层；分层运行见第 24 项。
- 调用面不完整：ext4 有 42 个入口没有驻留绑定；virtio 的 3 个 hotplug 回调和 2 个 init 没有替换（2235 记录同样写 5 个 init/hotplug 无驻留绑定）。
- ext4 Native 的同一次启动比较 2472 在回滚后 panic，跳进 int3 填充的已释放代码。见第 8 项和 RQ4。
- ~~两组合运行（2385/2400）是不计时的功能窗口，没有"两个组合同时运行时各自表现"的数字。~~ **11-28 有了（2251，`dual-pg-2251/interpretation.md`，0b26b3fbba）**：两个 PostgreSQL 作用域同时在线，30 s 三窗、各自分别记 TPS 与 p99——第 1 窗 A（上游）541.364003 TPS / 142.917 ms、B（镜像）553.063945 / 132.297 ms。限制同记录原文：**一个作用域演示、不是五对、不作单窗因果判定**；B 不是从 boot 起未处理（两服务在计时前都已初始化，A 的候选在未计时的全局引导期对 B 可见）；第三窗 A 只有保留行（"at least 558.164972"），A/B 的最终统计被截断。

**PostgreSQL 256-client 接续计划（67d6803f55，尚无新运行）**：同一 sched_tick 组件准备复用到 **256 clients / 8 threads、max_connections 288、4 GiB、8 guest CPUs** 的 image/candidate/image 三个 30 s 窗口。host 有 **16 CPUs**，冻结 CONFIG_NR_CPUS=**8**，所以该计划不是 16 核或 96 核扩展结果；先前 **128-client** 的 2925 数字保留。新计划的 TPS/p99、邻居、scope/tier、更新恢复及 host 数值要由实际新运行给出，此发布点无新结果行，不以旧 cohort 填充。

**PostgreSQL 256-client 完整 cohort（3001，448272ae92）**：同一真实 KVM、冻结最大 **8 vCPUs/4 GiB**、**256 clients/8 threads**、simple-update/prepared、max_connections **288**，已有 sched_tick 组件只给 /database，邻居仍为 root/image；image/candidate/image 各 30 s，所有窗保留。

| 服务 | Before req/s | Candidate req/s | After req/s | Before p99 ms | Candidate p99 ms | After p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| postgres/selected | 10902.031723 | 11766.682314 | 10390.961341 | 72.100000 | 52.109000 | 79.076000 |
| http/selected | 1379.239042 | 1481.539260 | 1395.640548 | 8.492045 | 7.865282 | 8.358472 |
| http/peer | 1359.602257 | 1399.352168 | 1365.051806 | 8.577277 | 8.285541 | 8.475765 |
| redis/selected | 1450.925133 | 1452.306046 | 1367.320110 | 12.452127 | 12.094269 | 13.002098 |
| redis-get/selected | 1457.279204 | 1461.359990 | 1383.064806 | 12.375685 | 12.321304 | 13.082550 |

PG 候选 TPS 对前/后分别 **+7.931096%/+13.239593%**，两个比较共用候选窗，不是独立重复。共 **1,012,576 transactions/0 failed**，窗内 **994,277**、窗外 **18,299**；pgbench/amcheck/controller **0/0/0**，**8,000** Redis keys 一致、HTTP continuity/client errors **0**、**35,937** 个 late network completions 保留。实际 PG cgroup/database、邻居 root，rule cgroup **13**；**1 trusted/0 verified、发布恢复1/1/错误0、两次更新3.131498/13.060276 ms、detach0**。该 tick lazy-to-immediate 特化不是完整 PREEMPT_NONE 或 16 核/96 核 scaling。

每窗 **8/8** vCPU 可读，runqueue wait **0.733400/0.688625/0.473066 s**，load1 max **9.26/9.59/10.13**；whole-run 末尾缺 **8** 个 vCPU samples，wait **3.278945 s** 只覆盖 **109.481938 s** 最后可读区间，而非 **115.474442 s** 全程。原 **5 s** warmup 处理 **0 transactions/0 failed（NaN percentage）**，未建立有效预热；**6** 条 missing proc-children 诊断保留。PG 按 guest realtime 的事务完成时刻分窗，网络按 host issue time/UART 边界；Native/BPF、主机变化、没有 hardware entry witness 的限制均在。DATA 重读全部 **1,012,576** 条 pgbench 原日志，重新分窗并复算三项 TPS/p99，与提交 CSV 一致；**15** 个服务窗口与 raw segments.csv、发布恢复回执也相符。448272ae92 发布点的独立结果复核仍 pending；随后 2b57a39bdf 已完成，复算8份PG日志和16个network arrays（536,714 observations），15窗与计数/比值一致，database stop0、BUG/Oops/panic/OOM0。97次program观察中79次含sched_tick，但run_cnt/run_time_ns均0，仍无硬件入口执行证明。

**11-30 上游 NEXT_BUDDY 决策函数的整机/作用域比较（2932 producer、2936，1f32d1e873）**：`experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`。同一四 vCPU / 8,192 MiB guest 中 nginx（200 连接）与只读 PostgreSQL（scale 1、250 clients）并发，每阶段预热 5 s、计时 20 s；三个阶段各两项命令与 controller 全返回 0，socket/HTTP/事务错误 0。global-on 和 nginx-only 各加载 trusted 1、发布恢复 1/1、findings 0；服务与客户端均记录在对应 cgroup。下面六项应用观测都保留；同次启动有阶段顺序与共享调度状态，主机 load1 max 6.9、vCPU runnable wait 49,930.784506 ms，日志 OOM/WARNING/BUG/Oops 0。

| 2936 设置 | nginx req/s | nginx p99 ms | PostgreSQL TPS | 平均延迟 ms |
|---|---:|---:|---:|---:|
| global-off（原版） | 15,379.62 | 98.630 | 51,286.705400 | 4.875 |
| global-on | 16,235.99 | 52.910 | 54,286.696209 | 4.605 |
| nginx-on / PostgreSQL-off | 9,001.65 | 98.690 | 24,978.404606 | 10.009 |

global-on 两负载吞吐均高于 default；作用域阶段两者吞吐均低。该本地组未复现上游 Arm 报告中负载方向相反的现象，所有六项观测及其运行条件均报告。

**11-30 NI_RANDOM 的整机/作用域比较（2944，e5f0e0d7dd）**：`experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md`、`newidle-results.csv`。同一四 vCPU guest，每阶段 nginx 200 连接与 CockroachDB v26.3.6 内置 kv（128 workers、60% reads）并发，预热 5 s、计时 20 s。以下是三个顺序窗口的六项观测；CockroachDB 的吞吐单位是 operations/s，不是 SQL TPS。

| NI_RANDOM 设置 | nginx req/s | nginx p99 ms | CockroachDB ops/s | CockroachDB p99 ms | ops/errors |
|---|---:|---:|---:|---:|---:|
| global-on | 18897.15 | 80.72 | 1736.2 | 486.5 | 34749/0 |
| global-off | 20972.18 | 51.02 | 1561.7 | 352.3 | 31240/0 |
| nginx-on-cockroach-off | 20201.48 | 45.04 | 1654.5 | 318.8 | 33093/0 |

六个计时命令、六个 warmup、三个 controller 全 rc 0；nginx 379,865/421,209/405,839 请求，CockroachDB 34,749/31,240/33,093 operations（共 99,082），所有应用错误 0。global-off 和 split 各实际加载 trusted 1 / verified 0，发布恢复 1/1、错误 0；原版 global-on 无 publisher。global-off 相对 global-on 提高 nginx 吞吐、降低 CockroachDB 吞吐；split 两服务 p99 都低于两个整机窗口。split 对 default：nginx 吞吐 +6.902%、p99 −44.202%，CockroachDB 吞吐 −4.706%、p99 −34.471%；对 global-off 分别 −3.675%/−11.721%、+5.942%/−9.509%。

这是同次启动的顺序观测，包含数据库演进、共享 runqueue 与主机争用；发布与成员关系不证明每个 idle CPU 选中的函数体，trusted 执行不提供 verifier 证明。host load1 max 19.77、81 个样本、vCPU runnable wait 89,420.135437 ms / 93.51618857 s，内核 OOM/WARNING/BUG/Oops 0。此前 2939 投影路径错误 rc 1 / 0.488 s、2941 无独立符号的零 entry 结果 rc 0 / 7.078 s 均保留；2943 选择原有 resident caller 后产出 1 entry、rc 0 / 18.224 s（514e385049、e5f0e0d7dd）。

**11-30 PostgreSQL 的作用域 tick preemption（2920 producer / 2925，047562b547、3cb3b5248e）**：`experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`。同次启动 **8 个在线 guest CPU**、pgbench -N / 128 clients / 8 threads；image/candidate/image 各 30 s，HTTP/Redis 客户端连续运行。候选仅特化 sched_tick 的 lazy-to-immediate 分支，保留其他 reschedule 路径；这是每作用域的 tick 语义，不是完整 PREEMPT_NONE 或另一套 scheduler。PostgreSQL 位于 /database，nginx/Redis master 留 root；下表 selected/peer 是原客户端标签。

| 服务 / 客户端标签 | image-before rate | candidate rate | image-after rate | p99 before ms | p99 candidate ms | p99 after ms |
|---|---:|---:|---:|---:|---:|---:|
| postgres/selected | 6168.250397 | 6533.066471 | 6415.870977 | 82.118000 | 66.205000 | 61.995000 |
| http/selected | 1358.388434 | 1576.490510 | 1410.530345 | 13.940332 | 13.779749 | 13.096075 |
| http/peer | 871.136780 | 927.639265 | 859.076942 | 18.260893 | 17.473187 | 16.698400 |
| redis/selected | 1091.591945 | 780.321945 | 1050.626289 | 24.225098 | 35.231429 | 25.673359 |
| redis-get/selected | 1095.531625 | 781.777585 | 1060.826545 | 23.774178 | 35.295420 | 25.882332 |

PostgreSQL rate 单位 TPS，其余为 req/s。候选/前后 image 的 PG TPS 比 **1.059144/1.018266**（两个相邻比较的描述中位 **1.038705**），p99 比 **0.806218/1.067909**；Redis SET p99 比 **1.454336/1.372295**、GET **1.484612/1.363688**，HTTP selected **0.988481/1.052204**。该窗口中 PG 吞吐更高，Redis 吞吐更低、尾延迟更高；各负载数字同时报告。

实际 1 个 trusted 根、0 operations、2 policy loads、2 次成功更新，cgroup 13、policy IDs 20/21/20，最终 detach 成功；更新耗时 **3.192214/8.437666 ms**。612,079 总事务、失败 0，573,784 位于计时窗、38,295 在窗外；pgbench/amcheck/controller rc 0、parser errors 0、8,000 Redis key 比较一致、HTTP continuity failures 0。网络仍留 53,658 个 late completions，controller stderr 留 6 个 /proc task children 观测错误；98 条 program 观测里 78 条关联 sched_tick id 6，但 run_cnt/run_time_ns 全 0，未采集硬件入口 witness。

host load1 12.70–14.22，8 个 vCPU 每个 30 s 窗口合计 runnable wait 59.01–61.04 s；候选为 trusted eBPF、image 为 Native，执行层与共享 CPU 影响并存。两个相邻比较共用 candidate 窗口，不是独立重复；PG 按完成的 guest realtime 归窗，网络按请求发起的 host time 与 UART 边界归窗。2925 job rc 0、167.251 s；2920 producer rc 0、20.64 s、1 entry，package 5 文件 / 55,047 B。独立结果复算与原日志相符；原始失败和诊断仍在，未因混合数字重复运行。

**11-30 socket-backlog 与 Neper 的准备结果（2976/2977，2aea4db1c2）**：`experiments/usecases/uc1-specialized/backlog-regression-20261130/analysis.md`、`results.csv`。2976 producer rc **0**、产出 **1 个 __release_sock entry**；2977 官方 Neper tcp_stream 准备 rc **0**，保留 static getaddrinfo warning。冻结配置为 CONFIG_PREEMPTION=y、PREEMPT_DYNAMIC/DEBUG_ATOMIC_SLEEP 未启用，源码/configuration 复核显示 _cond_resched 为 return 0、__might_resched 为空，预期的上游 yield 行为在这里不参与。**未启动 guest 比较，throughput/p99 未测**；这两项准备记录不提供原上游 stall 的本地复现或修复收益。实现 lane 下一项采用 post-v7.1.8 stable ext4 overwrite 修复 a11dedb18cd0，尚无运行结果。

**11-30 完整 CUBIC 组件与 host workload 准备（2973，a7bfb293e4）**：`experiments/perf/tcp-congestion-20261130/analysis.md`。已有 producer 编译 upstream v6.12 的整套 6 callbacks 与私有 helpers；2973 rc **0**、**13.400233362 s**，产出 **6/6** 请求 callbacks。prepared metadata 的 image_build/guest/publication 均为 false，保持原 Native entry ABI 与 field facts。下面是 packaged .o 文件字节数，属于 host 产物。

| Callback | .o 文件 | 字节 |
|---|---|---:|
| `cubictcp_init` | `object-0.o` | 11,376 |
| `cubictcp_cwnd_event_tx_start` | `object-1.o` | 23,856 |
| `cubictcp_cong_avoid` | `object-2.o` | 55,296 |
| `cubictcp_recalc_ssthresh` | `object-3.o` | 24,008 |
| `cubictcp_state` | `object-4.o` | 10,832 |
| `cubictcp_acked` | `object-5.o` | 29,480 |
| 合计 | 6 .o 文件 | 154,848 |

host readelf 记录没有从镜像导入 private CUBIC algorithm body，保留 shared configuration/data 与 generic TCP helpers。默认/bulk scoped 两份生成脚本 **8,598/8,791 B**，busybox sh -n 均通过；reducer 诊断 **12 行**，保留 candidate 窗口内发起、**34 s** 才完成的响应，按 **30 s** 分母统计两种 Redis 操作。这些是 host 检查，**TCP guest 0 次、实际 throughput/p99 未测、verifier/publication 未测**。

计划的 **20 ms / 25 Mbit/s / 0.1% loss** netem 尚未落在实际 guest TCP packet path。冻结 CONFIG_NET_SCHED 未启用，Workspace unshare/tc 报权限不足；现有 QEMU usernet 终止 TCP，host-forwarded loopback shaping 未建立 guest ACK 的该延迟。实际包路径 shaping 由协调侧提供，当前记录不构成已执行 netem 实验；nginx/Redis image/upstream/restored 三窗仍是准备计划。

**11-30 发布的 release-probe 诊断（8bc1524a7e、ffb64db59d、03d5b0c953）**：`experiments/final-real-applications/component-within-boot-20261123/` 中 2498 完成 11 segments / 10 updates、8,000 Redis keys / 0 mismatch / 0 connection error、41 builds / 0 invalid ELF；探针错误 5、release events 0，该次未复现 Native2472 panic。无替换组件的三个 30 s 控制中，2501 的 location/register-fetch 各 5/5 错误；2502 的 10/10 EINVAL 都记在 register 阶段，但该阶段包含 Python append open；2503 改为直接 append fd 后，两类各 5/5 enabled、错误 0。三控制各 4,000 keys / 0 mismatch / 0 client error，四运行 frozen CC/LD/AR 均 0。DATA 核对保留的 registration JSON：错误条数依次 5/10/10/0，最后一次 10 条 stage=enabled。此处确立观察器的文件写入修正，Native2472 的回调释放问题仍未解决，2503 没有加载 upstream 包。

同目录 `retention-2499-2500` 的两个保留作业结果也分别报告（03d5b0c953）：2499 为 123 files、329,594,151→16,624,411 B，卷 available 53,919,031,296→54,252,691,456 B；2500 为 115 files、263,276,096→12,247,906 B，available 54,086,946,816→54,482,767,872 B；两记录 volume total 均 539,980,652,544 B。这些是该目录的压缩/卷观察，不与 update-stream 中同号 2499 的另一记录合并，不新增应用性能结论。

**同次启动的 callback/cleanup 观察（2504、reader 2505，49839ef9d5）**：冻结 Native2470 包、4 vCPU/2 GiB，完成 11 segments / 10 updates；实际 842 trusted/0 verified，800/800 entries、36/36 maps 发布恢复，8,000 keys/0 mismatch/0 client error，44 builds/0 ELF 或 validation error，loader/build-loop/pgbench/amcheck 全 0；10 probes enabled/0 error、panic/Oops 0/0，CC/LD/AR 0/0/0。保留表给出 prog_free **894**、jit_free **15,943**、entry_release/free 各 **38**、code_put **36**，private metadata **164** 行、地址 joins **84** 行，DATA 对摘要和两份逐行表复核一致；reader 2505 rc 0、缺少请求附件 0。metadata 将私有 `ext4_end_io_rsv_work`（4096 B）接到 program 158/ext4_alloc_inode；CPU1 的 bpf_prog_free 在 **937.279393 s**、root jit_free 在 **937.279412 s**、callback 地址的 jit_free 在 **937.279505 s**（serial line **44121**）。这是同 boot 的函数入口与地址对应，未观测释放后执行，缺 per-CPU trace-loss 与 entry-set ownership journal，不能据此证明物理页已经回收或 Native2472 已修复。诊断开销下不作性能结论；arena compat 提供隔离而非验证。

**inode callback witness 的启动前记录（2506，977bc74137）**：shell dry-run 通过，staging libcomponent.so 在 guest 启动前因本地 `.build/toolchain` alias 缺失返回 **1**；guest_started **false**、CC/LD/AR **0/0/0**。实现 lane 用 symlink 接回唯一保留 toolchain，未构建或复制库；该次没有 callback outcome，不把准备失败当作 guest 故障。

**CUBIC RTT 准备的当前观测（2997，d3bec3453a）**：协调员已将待测 packet path 从 tc/netem 改为 QEMU filter-buffer/queue=all 的周期批量 flush；它不代表恒定 delay/rate/loss。计划读回 **5,000/10,000/20,000 µs** 并各 ping **20** 次。首个真实 preflight 到达 TCP_DELAY_SET marker，但 QOM-setting records **0**、completed RTT cells **0**，该 source 未列 terminal rc；原因是 callback 接收 serial chunks，reader 却按整行处理，修正后 host shell dry-run 通过。该条未产生实际 RTT 或应用比较，也不宣称 **25 Mbit/s / 0.1% loss**；六回调 producer 的原计数和无 TCP cohort 的状态分别保留。

**QEMU RTT 与 TCP 算法准备（9ca60fc34e）**：2997 最终 rc **1**、**185.561461887 s**，first marker **1**、QOM settings/RTT cells/application measurements **0/0/0**；原失败保留。3000 rc **0**、**10.483148745 s**，4 vCPU/4,096 MiB、QEMU **8.2.2（Debian1:8.2.2+ds-0ubuntu1.18）**，QOM readback 与各请求 interval 相符：

| Buffer interval µs | sent/received/samples | mean RTT ms | min ms | max/p99 ms | ping rc |
|---|---:|---:|---:|---:|---:|
| 5000 | 20/20/20 | 3.82305 | 0.651 | 10.052 | 0 |
| 10000 | 20/20/20 | 7.1886 | 0.582 | 10.542 | 0 |
| 20000 | 20/20/20 | 13.94275 | 8.345 | 19.635 | 0 |

这些是 gateway ICMP RTT，不是带载服务 TCP RTT、吞吐或恒定 20 ms delay。3002 rc **0**，Components.discover 的 operations:cubictcp 为 **6 members/6 automatic field bindings/0 text entry bindings**；全 discovery **20,304 components/101,415,550 B**。3004 rc **0**，复用已生成对象和 compiler component，package-operations 为 **6 table entries/6 operations rows（442 B）**，未重新 emit 算法。3007 rc **0**、**8.396773995 s**，BBR **9/9 callbacks、9 standalone entries/266,208 unbound object B**；因镜像没有 BBR，全部 text_target=false。以上 rc 与保留 receipt 一致；编译和打包没有建立 resident BBR target、load、state transition 或 socket 执行。冻结 PTVIEW/AUTOBIND=y、PLT 未启用，普通服务 socket 如何取得 candidate operations map 的路径仍未建立；未作 CUBIC/BBR 应用性能归因，未改 image/内核配置或加手工 socket hook。

**loader 退出后的 callback 观察（2507、reader2508，3162a51a7e）**：冻结 Native2470 包、4 vCPU/2 GiB，11个30s segments/10 updates；实际 **842trusted/0verified、800/800 entries、36/36 maps**，8,000 Redis keys/0 mismatch/0 client error、44 builds/0 build/ELF/validation error，loader/build-loop/pgbench/amcheck均0、CC/LD/AR0/0/0。见证保留 **10 file FDs**，不持有 BPF program references；loader/controller退出后完成 **100 writes/409,600 B**。

全部 **1,830** captured stock queue/start/end triples配对，其中 **100** 个在保守post-loader marker上界 **843.480000s** 之后排队并完成；**1** 个排队事件来自见证PID **21532** 且在一条记录的write区间内，另 **99** 个的queue PID与见证PID不同；异步I/O完成可在其他任务或中断上下文排队，尚无对象字段将这99个归给见证写入或其他应用（87c09f8742）。因此“100 completed triples”不等于“100 witness writes各自执行callback”。missing queue/start/end pairs **0**；release probe errors **0**、callback probe errors **2**，constructor kretprobe与process_one_work探针报EINVAL，__queue_work及三个过滤stock workqueue events已启用。host reader2508 rc0、请求附件缺失0。

同boot JIT/BTF metadata将私有 ext4_end_io_rsv_work 接到program **158**；最后一次观测完成在 **844.610063s**，该地址的bpf_jit_free入口为 **909.408379s**，晚 **64.798316s**。该次无panic、未观测cleanup入口后的callback执行；函数入口事件不证明物理页已回收，trace silence不证明完整无事件。四个per-CPU rollback snapshots在约 **854.24s** 的overrun/commit-overrun/dropped-event均0，覆盖已完成post-loader见证窗，**不覆盖后来的909.408379s清理或capture结束**。trace打印的work IDs经过hash，成功queue probe尚无inode字段；现有PID/时间相关性弱于直接inode/work-pointer关联，没有constructor归属或完整退役证明，Native2472仍未解决。DATA复核100条post-loader CSV、1条write匹配、marker/时钟与四CPU统计；诊断开销下不作应用性能结论，trusted arena compat仍只提供隔离。

**BBR operations 编译与表标注准备（3010，2b2f1474d0）**：rc **0**、**20.338909301s**，经已有 projection/Source/target-binding/discovery 生成 **9 callback programs**、**17-member compiler component**、**9 table bindings/9 operations rows（414 B）**，bound objects共 **266,552 B**。ELF未定义名只有共享的 `__SCT__WARN_trap`、`get_random_u8`、`jiffies_64`、`minmax_running_max`；私有BBR算法体来自本Source组件，未从image导入。original unchecked field facts保持关闭。该记录确立完整表准备，尚无verifier verdict、BBR socket执行、fresh-state/lifecycle或性能比较；计划的empty-cgroup load preflight尚未给出结果，不把源码准备当作执行。

**CUBIC 的 task-view 接续计划（926eb77864，尚无新增运行数字）**：原object-only条件是lane选择，接续采用既有nginx task/cgroup view和完整六字段表，计划三个30s窗、20,000µs周期buffer，计时请求完成或带错误结束后再用既有硬件observer看callback/socket。该范围只承诺报告被观测的callback/端口及泄漏，未采样者unknown，不证明全部六callback或所有socket归属。它不解决BBR私有状态初始化；此前编译/打包与RTT数值仍各自保留，image/kernel无新改动。

**CUBIC/BBR 的实际加载与应用窗口（3017/3018，74b0afb82f）**：CUBIC3017 worker rc **1**、**170.217014345s**，三个请求窗口、四类operation共 **12** 行全部保留。第二列 requested upstream 表示意图；它没有建立成功替换。

| Operation | Image rps | Requested upstream rps | Restored rps | Image p99 ms | Requested upstream p99 ms | Restored p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| nginx | 19.466666667 | 19.800000000 | 19.728074661 | 719.396532 | 435.701306 | 413.902747 |
| redis | 113.800000000 | 118.400000000 | 118.868314723 | 108.346433 | 73.291100 | 71.770668 |
| redis-set | 56.666666667 | 59.200000000 | 59.450819587 | 115.278205 | 73.083586 | 72.708148 |
| redis-get | 57.133333333 | 59.200000000 | 59.417495136 | 93.820303 | 73.340171 | 71.562454 |

对应请求数依次：nginx **584/594/592**，Redis combined **3,414/3,552/3,567**、SET **1,700/1,776/1,784**、GET **1,714/1,776/1,783**；窗口时长 **30/30/30.00799673423171s**。HTTP continuity errors **0**；Redis WAIT acknowledgement failures **4**，**512** checked keys中writer-key mismatches **256**，replication sync deltas **0**，host late_completions **16**。errors列是whole-connection lifetime，不能每窗或combined/SET重复求和，更不能归因到某个替换窗。

CUBIC实际 **0verified/6trusted**，operations **target/root0、map0、population_error−22、map_info_error−9、linked/restored0**，transaction rc **−22**，publication/restoration_error字段各 **0**；requested升级并未执行（raw passed=false、upgrade_executed=false）。function_counts.verified=**6** 是标注，不是实际trusted层。硬件观察 **1** 份、candidate hit **false**；primary drain **10526422.783140052** 早于witness arming **10526422.974984005**。该记录保留计时，不把这些服务差值称为CUBIC替换收益。

BBR3018为load-only，worker rc **0**、**4.455794021s**，controller **1**、transaction **−22**；实际 **0verified/9trusted**，target/root/map **0**、population **−22**、map_info **−9**、linked/restored **0**，publication/restoration_error字段 **0/0**。metadata function_counts.verified=**17** 亦不是实际执行tier；没有BBR socket或性能观察。

独立复核已重算 **12/12** 行，并核出metadata-only packages的实际operations maps为 **CUBIC0/6 objects、BBR0/9**：旧 **6/9** 条TSV annotations不会生成 `.maps/__ops_*`，image_link未备table root/fd，root0 lookup返回EINVAL。前述3004/3010的entry/row/byte数全部保留，补充其“标注存在/真实maps为0”的区别。修复3020仍属后续具名packaging修正，当前记录没有其新结果。runner的report-only仅从保留数据生成summary后返回1，没有新guest或计时；correctness/table failures保持可见。DATA对照原host JSON的全部12个窗口、错误/键计数、两份transaction及worker receipts，数值一致。

**实际 operations map 的后续产物（3020/3026，eb4cf32d2b）**：3020整体rc **1**、**2.936769008s**，其中CUBIC为 **6 entries/6 operations rows、0 native/producer failures**，1个对象 **122,264 B**，现有实际 `.maps/__ops_cubictcp` 定义。BBR该次 **0 entries/1 compose failure**，缺member unit `bbr_check_probe_rtt_done`；旧9-callback units漏了全组件linker需要的 **8** 个private members。整体失败码与两个不同结果分别保留。

3026将全部 **17 BBR members** 交给同一Source producer与已有full component/linker/packager/binding路径，rc **0**、**11.117079924s**，产出 **9 callback entries/9 operations rows、0 native或producer failures**；1个bound object **331,576 B**、实际operations map **1**。DATA以readelf核对两个object实际大小与__ops_cubictcp对象符号；先前metadata-only和失败产物的entry/row/byte数仍各自保留。这一条是map定义发射证据，尚未替代加载/发布/socket证据。

3025 CUBIC/3027 BBR的4-vCPU/4,096-MiB load/publish/restore checks已排队，目标为空cgroup，不在socket上执行算法；两份host dry scripts分别 **2,205/2,201 B**，shell syntax与各 **6** 条文件路径检查通过。此发布点actual loaded tier、populated root/map、link/restore仍未知，没有新timed cohort。BBR另外仍有语义前提：冻结operations.c在supplied FD0时继承原callback，单9-field overlay仍保留CUBIC cong_avoid/pkts_acked；fresh state初始化、obsolete slots语义及socket绑定尚未建立，不将现有CUBIC私有状态解释成BBR状态。算法C、Native/kernel/verifier/budget未改，未引入original unchecked field authority。

**正确map产物的加载、UAPI诊断与已批准bootstrap（3025/3027/3029/3030/3031/3034，7cbb20740d）**：3025 CUBIC为worker/controller **1/1**、transaction **−1**，loaded **0verified/0trusted**、entries/operations linked-restored **0**、pipeline-bug inventory entries **6**；3027 BBR同为worker/controller **1/1**、transaction **−1**，loaded/link/restore **0**、inventory entries **17**。两份raw回执均publication_attempted=false、refused0、target/map0、population_error0、map_info_error−9；错误发生在map创建、未到population或verifier，不把这6/17行算成不同verifier拒绝。

3029 trace worker **1**，记录MAP_CREATE的type **35**、key **4 B**、value **192 B**、max_entries **1**、typeID **105828**、VAR **77704** 返回EPERM，尽管CAP_BPF/SYS_ADMIN/SYS_RAWIO在、seccomp **0**。早先host按enum行计成 **37**；两条deprecated aliases不递增，实际 **clang++-18** 对冻结 `kernel/tools/include/uapi/linux/bpf.h` 为 **OPERATIONS35/ARENA33**。这个错误诊断数字与正确读数并列保留，不据37称ABI缺陷。helper refresh3030 rc **0**、CUBIC recomposition3031 rc **0** / **6 entries/6 rows**，map type仍35，未因此改算法/内核源码。

冻结map_create的privileged supported-type switch缺OPERATIONS，在map_alloc前走unsupported/EPERM。该问题复用已批准 **1963** 的single-component map_create Native包和既有with_map_create_version wrapper；不是新改镜像、verifier、预算或泛化权限。3034为真实 **4 vCPU/4,096 MiB** load，bootstrap保持到VM退出：worker/controller/transaction **0/0/0**，CUBIC实际 **6trusted/0verified**，populated=true、target/VAR **77704** / map **5**，raw entries linked/restored **6/6**、operations **1/1**；publication/restoration/pipeline/refused与map错误 **0**。DATA核对两份失败transaction、这份成功transaction、六份worker receipts及UAPI JSON；这只是加载和发布依赖证据，没有socket执行或新timing结果。Trusted arena compat隔离不是验证。

后续CUBIC计划把同一已批准Native bootstrap固定覆盖image/requested-upstream/restored三个30s窗，保留20ms buffering、payload/data检查、deadline及post-drain witness；不能将该baseline说成没有bootstrap的镜像。BBR在 **3018无map/population−22→3020缺private units→3027完整map创建EPERM** 三个不同blockers后已报告coordinator，source未再添加BBR运行。共享permission diagnosis没有解决BBR fresh-state、socket绑定或继承旧CUBIC callbacks的问题；本条不提供BBR性能数据。

**CUBIC v6.12 的nginx task-view实测（3035，a08e297386）**：一个4-vCPU/4,096-MiB真实KVM，两个NIC均为20ms QEMU periodic buffer，保持相同payload/commands/deadlines；不是netem恒定rate/loss。三计时窗全部完成，但job rc **1** / **162.406202155s**，端到端数据contract失败。已批准map_create bootstrap固定贯穿全部phase：实际 **1trusted、1global entry linked、restored0**，link持有到VM shutdown，不声称bootstrap rollback。baseline是带此bootstrap的image-CUBIC，随后v6.12 task view，再恢复image-CUBIC。

| Operation | Image-CUBIC rps | v6.12 task view rps | Restored rps | Image p99 ms | v6.12 p99 ms | Restored p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| nginx | 19.700000000 | 19.366666667 | 19.758939697 | 608.677301 | 709.923847 | 458.124660 |
| redis | 116.533333333 | 116.200000000 | 118.586958483 | 111.078278 | 113.174161 | 74.040185 |
| redis-set | 57.933333333 | 58.066666667 | 59.410100302 | 113.257124 | 115.269165 | 73.584046 |
| redis-get | 58.600000000 | 58.133333333 | 59.176858181 | 102.130785 | 103.864800 | 75.146079 |

请求数依次：nginx **591/581/593**，Redis combined **3,496/3,486/3,559**、SET **1,738/1,742/1,783**、GET **1,758/1,744/1,776**；issue-time窗口时长 **30/30/30.01173185929656s**。每phase保留 **8 HTTP + 8 Redis** 个跨结束边界的迟完成，p99按nearest-rank、issue时刻半开区间计算。对first image的描述变化为nginx RPS **−1.692047377%** / p99 **+16.633862612%**，Redis combined **−0.286041190%/+1.886852261%**；restored p99低于两个先前窗。固定顺序、cache/startup、周期batch与共享host条件保留，不作独立因果或性能优越结论。

candidate raw receipt实际 **6trusted/0verified**，entries linked/restored **6/6**、operations **1/1**、target VAR **77704** / map **21** populated=true，transaction/publication/restoration/refusal/pipeline errors **0**。这是实际替换与回滚结果，与另一个bootstrap回执分开。function_counts.verified=6是inventory标注，arena compat隔离不提供验证。outer result upgrade_executed=true、passed=false；host-only client report的upgrade_executed=false是client模板字段（a08e297386的network.py），不作为publication判定。

硬件observer在候选 **cubictcp_cong_avoid/program61** 的JIT内命中，task **nginx/PID115**；RDI解出 **AF_INET/family2、local8080/peer58614**，匹配持续连接的selected HTTP **worker2**。alternate RDI-pointee decode为ValueError，保留为诊断失败，不当第二个socket hit。最后primary completion **10530058.957990885** < drain **10530058.959174728** < witness start **10530059.216713317** < hit **10530059.382895380**；停止CPU的观察不延迟这些primary请求。这证明一个callback/socket被观测到执行，不证明全部6callbacks、全部socket归属、Redis/softirq immunity或语义等价。

HTTP continuity/payload errors **0**，Redis GET payload errors **0**；**4** 个SET workers在restored窗后WAIT1/10000失败。512键中 **256 writer keys** 的aggregate master-or-replica比较失败、**256 read keys** 通过；未保留per-end值，不能把全部mismatch归给replica。full/partial sync deltas0、link up不证明最后writes已正确复制；CSV错误列为whole-connection lifetime，不按phase/combined和SET重复求和。端到端失败与source/body激活、计时数据分别保留。

host load1 max **1.72**、**128 samples/145.521600485s**；guest steal0和缺少vCPU wait不证明无争用。独立结果review完成，DATA另从16份原latency文件复算 **12/12** counts/rates/p99及迟完成，核对candidate/bootstrap回执、socket/worker关联、时序和host错误计数；全部匹配。3035与失败3017的各窗口并列，不以这一次替换命中或吞吐方向宣称verifier安全、全面socket隔离或performance gain；未新增unchanged replay。

### 2. 五个 case study 各自的决定性数字 —— 部分（case 3、case 5 缺漏洞/作用域臂）

见第二节。

### 3. 原版 Linux 基线和真实应用 —— 部分

已有证据：
- 真实应用表（numbers.tex；1950–1952、2094，e01ae929b6 和 f66439a2ea）。Native/AOT 吞吐代价：nginx 1.142、PostgreSQL 1.058、Redis GET 1.014、SET 1.067、编译 1.030。p99 代价：0.877、1.016、0.950、1.219。主机负载 6.69–13.35。这些在共享主机 phobos-vt 上测得。
- 原版 Linux 首看 1395（stock-linux-20261124/results-1395，309f2d6670）。Ubuntu 主线预编译 7.1.8-070108-generic，共 40 臂（四个负载各 10 臂），在 will 上运行。**每个中位数是它自己那 10 臂的中位，括号内是这 10 臂的 min–max**（`three-way-20261128.md` 原文 "Each cell is a median across the ten arms"）；40 臂全部返回 0、0 条 OOM/BUG/Oops、nginx 错误计数全 0：nginx 43,550.24 req/s（40,998.08–50,959.11）、p99 3.835 ms（3.26–5.41）；PostgreSQL 3,469.48 TPS（3,153.18–3,836.69）、p99 22.4435 ms（20.475–25.345）；Redis GET 37,343.395（35,038.54–38,426.07）、SET 31,577.1（30,491.52–33,018.56）req/s；libbpf 编译 6.2060187345 s（5.939136494–6.428600747）。和 AOT verifier 重放 1331 重叠到 16:26:32（记录原文 "not a quiet-host cohort"），load1 峰值 4.23–14.8。

operator 2026-11-29 ~01:57：「原版 Linux 三方对照表  Native/AOT 的原始数据不在 Workspace 上，表还没算出来 并不需要.」→ 协调员据此：**三方对照表不做，本行只保留 1395 stock 表**，不再寻找 1950–1952 的原始数据（`docs/user-instruction.md`，9b5c5edd3b）。

还缺（按上面这条指令，三方比较已不再是缺口）：
- ×（不需要）同一主机、同一时段的 stock/Native/AOT 三臂比较。若仍要引用，只有 quiet-host 120 臂（读 105、排除 15，3fc22b9429，nginx Native/stock 0.7803、AOT/stock 0.6275）**作为旁证**，不是本行的基线。
- ×（不需要）把 phobos 的 Native/AOT 表与 will 的 stock 1395 相除。事实仍成立：两批主机与轮次不同，**不能相除**（stock libbpf 6.21 s 对 phobos Native 4.26 s）；1950–1952 的原始数据在 phobos，不在 Workspace。
- stock 和 c642 的配置差 724 项（第 22 项记录），抢占模式没有读到。

### 4. verify 节的数字是现行的（66–70%，不是 9.6%）—— 完成，带一处旧镜像问题

eval.tex "What Keeps the Rest from Verifying" 用的是 numbers.tex 的宏：02-network 70.0%、03-filesystems 66.8%、04-isolation 66.2%、01-minimal 69.9%。9.6% 只出现在"Early in the work"一句里，是历史对照。四个份额与各自计数逐一对得上：15,540/22,217 = 69.946%、18,794/26,867 = 69.952%、20,539/30,738 = 66.820%、20,980/31,692 = 66.200%（`draft/numbers.tex` 第 13/22/31/41 行）。

问题：
- 01-minimal 和 02-network 的值来自内核 7538567c23（2026-11-18）。它比 c642 早 **101 个提交**（`kernel` 里 `rev-list --count 7538567c23..c6426300d8` = 101，已核），numbers.tex 文件头注释却称这批为 "Final values"。摘要里"66.2% 到 70.0%"的上端就是这个旧内核的数。04 与 03 的表头写 sweep cut d7eaa641dc（比 c642 早 1 个提交），行注释写 c642——同一文件里两处不一致，这是论文侧的，本 lane 不改。
- numbers.tex 的 `\RfourTrusted{10,712}` 是 compiled−verified（31,692−20,980），而记录的分层表是 trusted 8,165 / unknown 2,547；两者相加正好 10,712，所以不是矛盾，是两个不同的"trusted"口径。
- 这些份额是下界。普通普查为 verified **20,980**、已分类拒绝 **8,165**、unknown **2,547**（`experiments/measure/rungs/04-isolation/2026-11-20/analysis.md` 第 76 行）；四配置的类别数和份额见 §十。保留 reader 1954（`experiments/verifier/census1802-trusted-remainder-20261122/analysis.md`，05812a534f）已将 2,547 分成 **354 个显式 60 s budget、2,039 个 worker-ended signal 9、133 个无完整终止诊断的返回错误、21 个截断日志**（354 + 2,193 incomplete，后者为 2,039 + 133 + 21）。signal 9 的成因未由该记录确立，133 个返回错误和 21 个截断记录也保持 incomplete；原 measure 分层记录的 **1,967 retired_init_text / 21 aot_outside_core_text / 6 runtime_hang** 与 **10,711 缺记录诊断**属于另一个 placement/diagnostic 表，分别报告。

### 5. 最终镜像上的 LTP/kselftest —— 完成（范围有限）

- LTP：1975/1987（e345a1a264，correctness/ltp/final-20261122），214/214 结果一致。
- kselftest：1976/2016（f65ca35e26），125/125 一致。
- 两者都在 c642 的 04-isolation 上运行。

限制：
- "一致"包括共同失败：LTP 214 个里 200 个退出 0，其余 14 个为 1×1、1×139、5×2、7×32；kselftest 125 个里 70 个退出 0，其余 55 个为 36×1、6×4、1×134、9×143、3×139（`final-20261122/analysis.md` 第 11 行，两镜像逐码相同）。
- 只覆盖一个配置。
- 只比 Native 和 AOT，没有和原版 Linux 比。
- 没有在换上上游组件的状态下运行。
- 原始归档在 phobos-vt。

### 6. 执行计数（bpf_stats）超过"running" —— 部分

- bpf_stats 两臂都启用，但登记程序名为 0。这个接口不覆盖静态 AOT 定义，所以执行总数记为 unknown。
- 宿主 perf kvm 作业 2303（restore-wait-20261123/item7，10c8e95a68）：95.71302034 s 内 1,599,204 条 guest RIP（698,780 条落在 ELF 函数范围内、900,424 条在外），映射到 996 个不同函数起址。这是偏向 VM exit 的下界，和 **31,691 个从 boot 运行的定义**（`running_ebpf_from_boot`，`measure/rungs/04-isolation/2026-11-20/analysis.md`）相比约 3.14%——注意 31,692 是**定义总数**，两者差 1，我先前把这一句的 31,691 误改成 31,692，已改回。

11-26 补充（`retirement-20261125.md` §4，b6d4eaf4eb）：**最终 AOT 镜像上按负载的计数已有**——QMP `info registers -a` 停全部 vCPU 采样，nginx 10 轮 13,048 样本 / 495 个不同定义，Redis 14,640 / 254，PostgreSQL 14,640 / 200，ROS 2 单臂 744 / 24；三者并集 614，加 ROS 2 的 pollwake 共 615。与 2303 的 996 起址并集 **1,286 个不同入口，其中 1,165 个属于镜像的 31,692 个定义（3.68%）**。记录同时写明取样偏置：停 vCPU 读寄存器会把等锁方的自旋慢路径算进采样（nginx cycle 1 的 `queued_spin_lock_slowpath` 占 in-definition 样本 53.1%），所以**集合可用、频率有偏**。

还缺：LTP、kselftest 运行期间的执行计数；换组件后各组件实际执行过的函数数。phobos 时期的那批原始数据仍在 phobos-vt。

### 7. 零检查：普通调用、绑定调用、规则数的代价 —— 部分，接近缺失

已有证据：
- 静态反汇编 1961（6a5e88c459）：ext4_file_write_iter 24 个直接调用、0 个间接调用；tcp_sendmsg 3/0；系统调用经 per-task 表有一个间接调用。
- 规则数 0/1/16 的真实应用（rule-cost-20261122，59bd8d1644）：
  - 每秒 bin 的平均 HTTP 完成数（0/1/16 条规则；记录叫 "HTTP completions/bin"，每个完整 1 秒 bin 的完成数再平均）Native 2891.800/3250.167/3257.364；
  - AOT 2986.333/3124.167/3061.231。
  - 都是单次运行，六臂的 **vCPU 运行队列延迟全部未记录**（results.csv 留空），load1 最大 8.25–11.01；**两侧用的窗口也不一样：0 规则臂取全部 60 个基线窗口，1/16 规则臂只取稳定在线窗口（Native 12/11、AOT 12/13）**，所以 2,891.8 与 3,250.2 不是同一窗口数的两个中位；0 条规则反而最慢，记录明说"不从非零规则的更高吞吐推断更低开销"。所以这组只能证明"能携带指定规则数并跑完真实应用"，不能作逐调用代价。
- case 4 的绑定进出（56/46 µs）测的是 cgroup 移动，不是调用代价。
- 10 月的按文件命名函数代价是旧镜像上的数，todo 要求在冻结镜像上重测，尚未做。

还缺：c642 上一个可归因的测量，比较普通直接调用、经规则分派的绑定调用、规则数 1/16/更多三者的逐调用代价。摘要"zero run-time checks on ordinary calls"现在只有静态证据。

### 8. 最终镜像上的切换延迟和应用可见停顿 —— 部分

已有证据：
- M10 1812（m10-1812-timing-reclamation，2ed81a3d1a）：
  - 发布 8.74–15.86 ms，中位 13.30；
  - 卸下 34.617–125.578 µs（n=16，中位 56.4055）；
  - 应用最大间隔 1.221022–111.023905 ms（n=16，中位 6.250119）；无发布基线最大 1.131164–3.011228 ms（**只有 2 个基线窗口，一轮一个**，8 个阶段各复用其中一个，不是 16 个独立对照；记录明写"subtracting a baseline maximum would not isolate a causal switch cost"）。
- virtio 10 对（acd954a799）：
  - 发布 link-create 中位 Native 17,765 ms，AOT 52.6 ms；
  - HTTP 最大完成间隔 237.9/219.4 ms，包含冷准备时间。
- 预备策略更新的系统调用耗时：
  - virtio Native 0.032686/0.036433 ms，AOT 0.036842/0.038954 ms（中位/最大；图已加载，不是冷 attach）；
  - ext4 AOT 2471：0.044866/0.059486 ms（中位/最大）。
- 第 8 项高频切换的选择调用（每次发布的控制调用，两版本各 2,000 次；`will-native-switch-1372/analysis.md:46-47`、`will-aot-switch-1374/analysis.md:32-33`）：Native 中位 232/233 µs、最大 17.343/10.560 ms；AOT 中位 229.5/234 µs、最大 21.493/18.275 ms。两臂各 4,000 次更新、0 次失败；这些是并发主机上的控制延迟，不是全 CPU 停顿。

11-28 补充（`upstream-live-20261128`，152d7924d0；吞吐结论另算：virtio 2235 p99 −4.61% / 吞吐 +4.36%、ext4 2259 中位 −32.625 TPS，但停顿是同一 boot 的独立量）：
- **ext4 整组件 2259 有停顿观测**，补上 2396/2397（11-23 十对）"没有停顿观测"的缺口：10 次更新的控制调用 wall 0.054031–0.871327 ms（本人由表中十值算中位 0.251954 ms），guest 标记 0.298466–5.487930 ms；应用侧每窗最大间隔——PG 107.054–1,115.719 ms（十值中位 291.422）、HTTP 选中 9.220–29.923 ms、peer 9.427–29.084 ms、Redis SET 9.440–128.656 ms、GET 9.323–128.554 ms（`ext4-2259/interpretation.md` 表）。
- **virtio 2235 的高频段**：100 次更新，控制 `BPF_LINK_UPDATE` 0.029231–0.511061 ms（中位 0.051081），16 个客户端逐次最大响应间隔 min 10.934954 / 中位 26.4463795 / max 51.932598 ms（`virtio-high-frequency-2273/interpretation.md`，b5d78b99c3）；整段 100 次更新后 **段尾采样**的 MemAvailable 由 1,325,404 KiB 到 1,319,584 KiB（−5,820 KiB），记录自限：它随负载波动，既不是孤立的保留代码代价、也不证明单调增长。
- 冷发布仍是"整个 loader"而非原子切换：virtio 2235 的冷发布接收括号 **141,238.470492 ms**、其间最大响应间隔 825.662420 ms；ext4 2259 的冷发布接收括号 **1,034,938.868012 ms**，网络最大完成间隔 1,263.197665 ms，记录明写"不能当原子切换"（`ext4-2259/interpretation.md:66`、`upstream-live-20261128/analysis.md:36,51`）。

还缺：
- **没有任何一次"全 CPU 停顿"的独立测量**。所有数都是按客户端/服务端观测的最大间隔，或 loader 的控制操作 wall time；2273 明写它那三个括号量"都不是全 CPU 静默测量"。
- 冷发布括号的构成已说明、但没分解到单个阶段：virtio 十对记录写明 17,765.3215 ms 的 link-create 含**入口准备与 Native 栈扫描**、且其它任务在继续，所以 17.8 s **不是全 CPU 停顿**（`virtio-ten-pairs-20261123/analysis.md`，acd954a799）；ext4 2259 的 1,034,938.868012 ms 记录只说是"整个 cold loader、不是原子切换"。

### 9. 体积和运行时内存 —— 部分

已有证据：
- 最终镜像体积（final-image-footprint，2ed81a3d1a；体积表第 17 行）：04 的 bzImage 从 5,006,336 B 到 6,685,696 B（1.335447 倍），vmlinux 从 153,108,960 B 到 176,860,424 B（1.155128 倍）；03 是 4,842,496 → 6,484,992（1.339184）、02 是 4,146,176 → 5,436,416（1.311188）。**04 用的是 job 1877 的首个 Native/AOT 分叉对启动**，早期那次 6,538,240 B 镜像的差分启动**不重标**到新的 6,685,696 B；**01 只有后来的文件观测、记录把比值留空**（历史那次没写 image-inputs，不拿后来的数顶替）。早期启动可用内存少 17,152 KiB。
- 真实应用 MemTotal（`nginx-1950/meminfo.csv`，十臂每臂都是这个值，不是中位）：Native 2,039,836 KiB，AOT 2,024,708 KiB，差 15,128 KiB。
- **启动后内存有记录（nginx-1950 / meminfo.csv，22c261a3be，每镜像十臂中位，KiB）**：Native 运行前 MemAvailable 1,928,278 / Slab 6,122，运行后 1,944,076 / 7,388；AOT 运行前 1,911,230 / 6,142，运行后 1,926,620 / 7,310。（`final-image-footprint/analysis.md` 第 41 行把 04-isolation 的启动后 MemAvailable 记为 "unrecorded"、只给早期启动的 `Memory: available` 行；这组 nginx 十臂端点采样补的正是那一格。）所以"AOT 比 Native 多吃内存"在**同一负载、同一轮次**的这组数里只有 17,456 KiB（约 17.0 MiB）的 MemAvailable 差、Slab 差 78 KiB——这是共享主机上的观测，不是隔离测量。
- 组件内存：
  - ext4 842 个程序：JIT 24,425,202 B，程序 memlock 14,872,576 B，maps 6,415,880 B，holder RSS 约 15 MB（1303）；
  - virtio：JIT 2,968,980 B（1338）。
- M10 回收（`m10-1812-timing-reclamation/analysis.md` 第 30–37 行）：加载器释放引用后立刻 16/16 仍可查到；**等 3 s 再查，8/16 已 ENOENT、8/16 仍可查到**；16 个阶段里 **12 个**在更晚那次 vmalloc 读回 **24,576 B**、**4 个回 0**（就是两轮里的 `loop_add` 左右阶段，它们的 ID 在 3 s 时也都还在）；**最后匹配到的 vmalloc 面积 98,304 B（96 KiB）**。记录明说这两次读是两个观测时刻、不是精确回收延迟，"在更早那次查询仍存在、而更晚的面积读数已下降"的情况也有。
- 01/02 的体积来自**内核** 7538567c23（`kernel` 子模块里的内核提交，不是本仓库提交；`final-image-footprint/analysis.md:8`）。
- **2 GiB guest 里的四点采样（1721，stored-address holder 臂，`retirement-20261125.md` §1，b6d4eaf4eb）**：

| 时刻 | MemAvailable | Slab（全不可回收） | Unevictable |
|---|---:|---:|---:|
| 应用启动前 | 1,546,832 KiB | 10,032 KiB | 415,476 KiB |
| loader 发布 842 个图后 | 87,380 KiB | — | 696,344 KiB |
| 应用起来、释放 461 个后 | 499,160 KiB | 608,964 KiB | 750,712 KiB |
| 第 10 段末 | 6,796 KiB | — | — |

  同一记录给出的对照：整版本 holder（`native-held-01`）slab 803,076 KiB，只保留 381 个后 608,964 KiB，**约还回 194,112 KiB**（记录原文写"about 194 MiB"，但 803,076−608,964 = 194,112 KiB = **189.6 MiB**，差 4.4 MiB；194,112 这个数的千位读起来像 194 MB，是记录里的单位笔误，数字本身对得上）；剩的 381 程序 memlock 只有 9.5 MB，说明大部分 slab 是共享 maps、BTF 和分配器开销，**不与保留程序数成比例**。holder 自身 RSS 15,523,840 B。这条臂最后仍被 `cc1` OOM 杀掉（第 9 段，MemAvailable 6.8 MiB），所以"减持有者"不解决发布图集带来的内存压力。

还缺：
- 三个版本（AOT/Native/stock）启动后**同一负载下**的 Slab 与 MemAvailable **三方**汇总——现有 AOT/Native 两方各十臂中位（上一段），stock 侧没有同一张 meminfo 表，所以还差第三方；
- 每多一个组合、多一个作用域的内存；
- holder 保留旧版本以后的**跨 boot 累计**内存（现在只有单 boot 峰值）。

### 10. A–F 选项统计 —— 部分

- 04-log15（8e06b96e1e）：在 20,980 个 verified 中每十个抽一个，共 2,098 个；2,089 份完整日志、9 份日志 ENOSPC（`log15-plan.json:53`）。
- 按程序计（记录第 10 行 "Named use anywhere in its loaded program" 一列，含私有子程序）：A 306、B 829、C 1,529、D 1,529、E 247；370 个程序没有 A–E 记录（1,719 个至少有一条）。
- 冻结 verifier 没有 F 的记录点，F 记为 unknown。

还缺：F；全体数量（普查日志是统计级，全体 unknown）；反事实，即关掉某个选项后接受数降多少。

### 11. 并发压力：负载下高频切换，没有操作混用两个版本 —— 完成（有限观测）

第 8 项（6593519d32、54a1cc0114；`high-frequency-20261123/analysis.md` 第 133–135 行）：
- Native 切换臂：4000 次更新成功，816,749 个完整双函数操作，混用 0，peer 入口 0；其中 **288 个操作跨越一次更新**、**5,807 段 cross-update 作用域工作**；
- AOT 切换臂：4000 次更新，656,769 个操作，混用 0，跨更新 281、cross-update 作用域 5,980；
- 两臂四 CPU 的采集丢失计数**全为 0**；A/B 两个标签都出现在每个切换分母里；所有 A/B 加载实为 trusted 2 / verified 0、每标签 2 个入口发布并恢复、错误 0。
- 固定版本对照（不再切换版本的臂）：Native 1364 是 **774,870** 个到达两个函数的完整操作、AOT 1373 是 **630,265** 个且全在 version 1（`will-native-fixed-1364/analysis.md`、`will-aot-fixed-1373/analysis.md`）。**这两个数不等于上面切换臂的 816,749/656,769**，早先的版本把两者写成同一对，已改正。
- 11-28 的固定版本更新流 2324（79 个提交 / 103 个函数，同一 boot 内 81 个 30 s 窗口）：**34/79（43.04%）至少有 1 个新 text entry 被选中，32（40.51%）全部产出 text entry 被选中，31（39.24%）全部加载无失败**；不相交划分是 31 干净、1 个 text 集完整但 table-only 兄弟失败、2 个部分、26 个无任何新 text entry 可用、1 个只加载 table-only、18 个无包；44 次 trusted / 0 verified 加载、跨 35 个已 staged 版本、**在最终累积图里 41 个不同目标**（`stream-entries.csv` 的 42 个已加载目标里，唯一 table-only 的 `__sched_fork` 不计；`continuous-20261128/analysis.md:67`，f79647c6ac）。
- 2317 点名的失败已进入修复队列（`named-repair-20261128/plan.md`，cd8ab7a5b0）：record01 的 `_raw_spin_lock` Source 类型对应、record04 的 `__ext4_error_inode` Native varargs、fast-commit 的 `ext4_fc_range_cachep`/`__do_trace_contention_begin` 数据/provider 导入、`dirhash` 的 `.str`。修复后用 2354（唯一具名故障 guest，1795900753666485109，11-28 23:45:48→11-29 00:18:11，reader 2355 同一 run）重跑，**结果是一次回退**：同一 12 个记录的窗口里，**至少 1 个 live text entry 只有 2/12（2317 是 11/12）、全部产出上线 0/12（2317 是 4/12）**，最终累积 text 目标 25（2317 是 4）；stages 01–16 没有选中的 text entry，只有 17/18 各选中 25/28。记录自述：这是"记录适用性回退"，逐对象加载许多兄弟成功（首 stage 90 个 load / 14 失败），但"成功不等于发布"，12 个 loader 回执全部 returncode 1；成因（缺字面符号、不支持的变参调用如 `__ext4_error_inode`，以及 `init_once.20843` 提取根缺失、buffer API 断层）尚未完全确定。应用结局照旧通过（PostgreSQL 578,429 行、8,000 键 0 不符、无 HTTP 中断），但记录明说"**produced-text 完整不等于完整补丁或 Source 前缀应用**"，且不作性能结论（`named-repair-20261128/analysis.md`，b105d63eae）。所以上面的 91.67% / 43.04% 是**修复前**的数；修复后的同一窗口是 2/12、0/12。**11-29 03:10–03:22 三份 host 刷新全做完、270 个 lowered root 全 0 失败**（2400：12 条 manifest 全取；2452 六个版本的 fast_commit 各 35 root；2456 十七/十八版的 inode 97、namei 50、extents 56、fast_commit 35、hash 3、super 114、ialloc 13；2457/2458 修回 08/09/10 的 98/98/100 条 entry；2460 修回 11/13/14/16 的 114 root 与 `init_once.20843`），重组命令的 host dry-run 返回 0——**但全部是 host 产出，还没有一个 guest 装上新组件**，所以上面 2/12 的 guest 结果仍是最近一次实际执行（`named-repair-20261128/analysis.md`，08387a971c、92585f3313）。
- 观察到进行中的操作在更新后仍保持旧决定：Native 1372 的具名例子是 PID 115 在 A 入窗（56.266054 s，早于严格窗口 56.266696 s）、跨更新后 inner/outer 仍记 A（56.270213 / 56.270215 s），下一个操作记 B（56.271245 / 56.271247 / 56.271250 s）；该前缀操作留在 816,749 之外另计、检查器保留其边界 orphan 计数而不改写。记录原话："labels alone are not a per-program hardware witness"——所以 0 混用是**有限窗口内的插桩结果**，不是每个程序的硬件见证。

边界：
- 只有 filemap_splice_read 到 splice_folio_into_pipe 两个函数，trusted 层；
- 4000 次是预载策略之间的切换，不是冷加载；
- 未完成的选中工作：**Native 1372 是 96 项、AOT 1374 是 118 项**（两臂各自的计数，不是"96/118"这个分数；`high-frequency-20261123/will-native-switch-1372/analysis.md`、`will-aot-switch-1374/analysis.md`，对应完整双函数操作 816,749 / 656,769）。回调版本继承和全 CPU 停顿仍 open。

### 12. verifier 在 103 对真实修复上抓 bug 的能力 —— 结论为负（11-29 最后一次重放 85 对加载完整且已成判定、18 对未定；原始判定对 87，其中 pair 64/94 在指令检查前就 −22 故不计；六次重放的 `fully_decided` 依次 45、80、84、85、84、85，第四次另有 complete-input 口径 83；第七次 sysfs-runner 判定不变、只把 5 槽改记 `GUEST_OOM`；唯一的"拒→过"不作检出证据）

- 最终普查 1942/1972（final-isolation-20261122，751766b3f0）：206 个版本位中 22 verified、63 拒绝、66 基础设施错误、11 未完成、44 无保留对象（记录同时称这 44 个为 "unrecorded slots"）；有保留输入的是 162 个槽，因一个槽可挂多个历史 TU 包，展开成 **168 个 entry 变体**（记录原文 "a slot can have multiple historical translation-unit packages"）。11 对前后都通过，没有一对"修复前拒、修复后收"（**这是 11-22 的普查结果；11-29 的重放把其中 50 对补上判定（43 对两端都拒、6 对两端都过、1 对拒→过即 60 `__check_buffer_access`），到第七次后本源仍是 69 双拒 / 17 双过，见下一条**）。分析原文："not a defect-selective catch rate"。
- 位点溯源检查器（batched-review-1135，41ddf9dc73）：1 对观察到零变化（"zero emitted note changes"），102 对 open；修复后的 84 个变体为 0 接受、48 拒、36 open（`analysis.md:52`），其中 26 个直接拒、20 个控制拒、**2 个新前提发现**（pair 87 的 entry-domain/relaxation 契约要求、pair 96 的 `sched_entity.rel_deadline` 字段权威要求；`analysis.md:57-58,65-74`），记录明写这两个前提发现都不指认上游功能 bug。
- 11-28 重核（defect-pairs-20261128，11398c714f）分两套分母：**103 对**里两端都拒 **26**、两端都过 **11**、**0 个"拒→过"**、其余 66 对至少一侧未定（基础设施/基础设施 28、无记录 22、不完整 5、**拒/基础设施 9**、基础设施/拒 1、不完整/拒 1——后三类是"一侧已拒、另一侧未定"，不是基础设施对）。**11-29 起连续六次重放，后一次取代前一次**：`mapped-evidence-20261129`（b8105f82eb）先得 34 / 11 / 58——8 对原先记成基础设施或无记录、其实两端都已读到拒绝（如 101 `bpf_bprintf_prepare` 两端 load_error −13、61 号指令），`verdict-summary.json` 记 fully_decided 45；**`batch-evidence-20261129`（41c2b9fabd，guest 2455/2470 重放；2455 的 11 个 load 里 2 个返回 137）再判 36 对，给出 62 双拒 / 17 双过 / 1 个"拒→过" / 23 未定，fully_decided 80**，相对 mapped 没有一对失去判定（35 对补上判定：28 对两端拒、6 对两端过、1 对拒→过；另 1 对→load_infrastructure、1 对→incomplete）；**`offline-evidence-20261129`（cf5f3beebd，job 2488 一次读全部七个保留 replay）再补 4 对（27 `adjust_reg_min_max_vals`、40 `do_thaw_all_callback`、41 `filesystems_freeze_callback`、42 `filesystems_thaw_callback`，都是两端 −13/−22 的拒），给出 66 双拒 / 17 双过 / 1 个"拒→过" / 19 未定、fully_decided 84、correspondence_open 36**；第四次 `native-formals-evidence-20261129`（job 2659 作输入、2660 判 pair 95）把 pair 95 `copy_process` 从两端基础设施错误补成两端 −13 的拒，给出 **67 双拒 / 17 双过 / 1 个"拒→过" / 18 未定、fully_decided 85、对应关系未闭 36**（当日 14:33 的 `native-provider-evidence-20261129`，c4f33c0668，再扣掉 pair 64/94 这对"指令检查前就 −22"的加载，加载完整且已判定降为 **83**、未定升为 20，原始判定对仍是 85），四次之间没有任何一对失去判定；**那 1 个"拒→过"是 60 `__check_buffer_access`（旧 −13 第 8 条指令、新 0），在 103 对内部**——两个对象哈希不同、`verifier.c` 新版给它加了 `u32 *access_end` 参数，但记录仍标 `correspondence=FILE_UNCHANGED`、`changed_hunk=0`，所以是**观察到的一次判定差**、记录不作检出证据；**（四次重放时）18 对未定 = 输入缺失 14、基础设施 3（pair 28 `regex_match_full`、91 `internal_create_group` 两臂仍 guest OOM（11-29 用 `sysfs-oom-replay-config.json` 的单请求回放 `2799` 复现：old/new 各一次、每次 3 次 OOM kill、1 个版本、1 个 load_infrastructure、0 个 rejected，gap 码由 `GUEST_EXIT_137` 改写为 `REQUEST_BATCH1_GUEST_OOM_REPRODUCED`，判仍是 `load_infrastructure`，故 85/87/24/7 与 132 槽分布不变）；97 `mbox_controller_register` 两臂 −2 Native 数据缺，见下）、基础设施/不完整 1（pair 49；2471 的 load-007 只留 failed-load）**；pair 97 `mbox_controller_register` 原来两臂 −2 Native 数据缺，**2749 用真实 Native 存储重放后两臂都完整加载并拒绝**（−13、`pointer_provenance`，旧臂第 55 条、新臂第 57 条指令，`R1 invalid mem access 'scalar'`；`source-native-storage-20261129.csv` 记 `LOAD_COMPLETE_BOTH_REJECTED`）——即这对已从基础设施变成**双拒**，已并入第五次 `source-native-storage-evidence-20261129` 的新计数（`fully_decided` 84、`verdict_pairs` 86、`correspondence_open` 24、`program_level_refusals` 7；分布 68 双拒 / 17 双过 / 1 拒→过 / 14 输入缺失 / 2 基础设施 / 1 基础设施→不完整）；**第六次 `component-frontend-evidence-20261129`（0eeb7bb40c，2796）再把 pair 100 判成双拒**，得 `fully_decided` 85、`verdict_pairs` 87、分布 69 双拒 / 17 双过 / 1 拒→过 / 13 输入缺失 / 2 基础设施 / 1 基础设施→不完整；27 由单对重放 2469 判成两端 −13、40/41/42 也已在第七个 replay 里读成两端拒；**206 个版本槽（=103 对 × 2）**：87 对判定 ⇒ **174 个槽判定**（按加载完整口径 85 对 ⇒ 170 槽）；16 个未定对（输入缺失 13 + 基础设施 2 + 基础设施/不完整 1）⇒ **32 个槽未定**（11-28 原记 63 拒 / 22 verified / 66 基础设施 / 44 无记录 / 11 未完成 = 121 无终局判定）。重放本身只覆盖 **132 个槽（66 对 × 2）**，其中 96 判定、36 未定——132 与 206 是两个分母。两套数不可互换（记录原文 "these denominators are not interchangeable"），第三套 **168 个 entry 变体**（52 pointer-provenance 拒、6 call-structure 拒、memory-bounds/offset-bounds/stack/other 各 2、22 接受、69 基础设施、11 不完整）也不能代槽；11-29 又按"每个未定槽为什么未定"给出成因清单：**138 个 entry 变体、分属 132 个槽**（`load-gap-counts.csv`、`load-gaps.csv`，8cd30bf7b2；两列在本表里都记，槽列合计 132）：**44 无版本记录（NO_VERSION_RECORD）、38 缺字面量（STRING_LITERAL）、17 无加载诊断（LOAD_DIAGNOSTIC_MISSING）、11 无缺口（NONE，即状态本身就是终局）、11 Native/Provider 符号（NATIVE_OR_PROVIDER_SYMBOL）、11 加载未完成（LOAD_INCOMPLETE），按槽合计 132**（按 entry 变体则是 44 / 41 / 17 / 14 / 11 / 11 = 138，两个数取自同表的 `version_slots` 与 `entry_variants` 两列），覆盖 66 个"至少一侧未定"的对；这是**成因分解，不与上面 206 槽/168 变体两套分母互换**。11-29 01:05 起为这 66 对把每个版本对到其**上游历史源码切片**（`producer-pairs.csv`，66 行，全部 `historical-source`，指向 `inputs/real-fixes/<commit>/`），loader 2415 返回 0；随后**把 132 个版本槽（66 对 × old/new）都编了一遍**（`producer-versions.csv`、记录第 49–56 行）：**104 PRODUCED、24 PRODUCER_ERROR、2 NO_EMITTED_ENTRY、2 CODEGEN_ERROR**（记录第 49–56 行，逐次在涨：90→100→104）；`NATIVE_ABSENT_GAPS` 26 个版本、`CONFIG_FROZEN` 五个配置项（`CONFIG_FUNCTION_TRACER`、`CONFIG_UPROBES`、`CONFIG_ACPI_CPPC_LIB`、`CONFIG_X86_INTEL_PSTATE`、`CONFIG_PROC_PAGE_MONITOR`）。2424/2425 修了 16 对 / 13 组的输入（各返回 0，`copy_process`、`map_kptr_match_type` 的 old/new 现为 PRODUCED），2426 只 prepare（108 条选中路径、24 条缺记录、4 条 stale package 路径），**但这几批都是 `VERIFIER_REPLAY_NOT_RUN`、`HUNK_MAP_NOT_RECORDED`**。**所以这 66 对仍无终局判定**（baf3eb50a7、2bd6b57ed3、9285600e28）。11-29 01:53 起也按 coordinator 01:50 的规则走：`host-checks.csv` 逐行写"这次相对上次改了什么"——`host-prepare-2440` vs 2433 = `SOURCE_OVERLAY_PATHS_22_PAIRS_44_VERSIONS`，既有 `--prepare-only` 返回 0、104 条目、28 条缺记录，过了才提交 2441（首个实际 guest 尝试，104 条目 / 52 对，28 条缺记录保留生产者结果）；2440 vs 2425 是同样的 22 对 / 44 版本 / 19 组（4466dcfc97、9c5b6d0aaf）。40 对上游内存安全修复集是 32 双拒 / 4 双过 / 1 基础设施 / 1 拒·producer_failure / 1 双 producer_failure / 1 拒·过，其中只有 **1 对"旧拒新过"（MS010 tcp_sk_exit_batch，上游 647b81ddef）**，且记录写明缺陷位置不是那次并发 use-after-free（观察到的可空读取源于 R1 由 `trusted_ptr_list_head` 变成 `mem(sz=16)` 的入口抽象差异），所以**不构成对修复的针对性检出**（292a673a6e）。所以口径从"103 对里 0 抓到"变成"按槽位 0 个翻转，另有一对内存安全项翻转"，但仍没有一个"抓到了真实 bug 而普通验证错过"的正面计数。

还缺：任何"能抓到真实 bug"的正面数字。44 个版本位没有对象，66–69 个缺符号；**七次重放后 132 个版本身份里 100 个有终局判定（87 拒 / 13 过）、32 个没有**（`version-load-gaps.csv`；`component-frontend-evidence-20261129/verdict-summary.json` 记 pair 级 fully_decided 85（`verdict_pairs` 87，pair 64/94 在指令检查前 −22）、changed_hunk_pairs 1；**14:19 的子程序重放 `subprogram-evidence-20261129`（d32b290eba、2682–2684，pairs 13/14/20/34/70 按归一化的已加载指令区间重判）把 5 对 hunk 不匹配对应闭合，未闭对应由 54 降到 49**（31 处拒绝位置未闭 + 18 对判定未定：26 条旧日志原始路径缺失、4 条拒指令序号不可得、1 条源码行号 0）；**14:57 的 `retained-scope-evidence-20261129`（4f3ff84557，2696 legacy 重放）再把 program 级拒绝单列：1 匹配 / 36 不匹配 / **7 program 级拒绝**（pairs 0/18/19/23/63 `CALL_GRAPH_RECURSION`、64/94 `KERNEL_NATIVE_PROVIDER_ABSENT`）/ 24 位置不可得，合计 44 对仍带未闭的加载或指令位置对应**（23 条指令轨迹不可得、pair 21 `DEBUG_LINE_ZERO`、20 对输入不完整）；offline 一次是 84、batch 一次是 80、mapped 一次是 45。206 是 11-28 普查的版本位总数，与重放覆盖的 132 个不是同一个分母）。**分子仍是 1**：103 对里唯一的"拒→过"是 60 `__check_buffer_access`，而它连 hunk 对应都没建立（`FILE_UNCHANGED`、`changed_hunk=0`），所以既不能算检出，也不能算对应关系闭合。**最新末端是 `component-frontend-evidence-20261129`（0eeb7bb40c）**：`pre-fix-hunk-count.csv` 汇总行 103 对 = 旧拒 70 / 旧过 17 / 旧判定未闭 16、**确认 hunk 匹配 1 / 确认不匹配 60 / 位置未定 2**、保留日志缺 **0**、指令序号缺 0、源位置缺 1、**未解决 20**（`final_count_available=0`、`final_count_scope=CONFIRMED_MATCHES_ONLY`：只统计**已确认**的匹配，故只给已确认数、不给总数）、raw verdict 87、加载完整 85、加载不完整 18、provider 缺口 2、程序级 7；上一版汇总行（`0f32a03b47` 之前）是 不匹配 38 / 位置未定 24 / 保留日志缺 23 / 未解决 42，差别来自 `recover.py` 把 `changed_hunk` 的空串不再算“确认不匹配”（现 1 匹配 / 60 不匹配 / 42 空），`open-correspondences.csv` 因此从 42 行降到 **20 行**（`TYPE_CORRESPONDENCE` 13、`GUEST_OOM` 3、`NATIVE_OR_PROVIDER_SYMBOL` 2、`NO_INSTRUCTION_LOCATION` 1、`SOURCE_ENTRY` 1）；**`retained-log-evidence-20261129`（0f32a03b47）是这次重算的独立产物，它自己的 `verdict-summary.json` 仍是 85/87/2/7**；`491538e878` 再把仅剩的 2 条未闭对应点名（`CORRESPONDENCE_LIMITS`）：pair 21 `trace_event_update_all` 第 18 条指令 `DEBUG_LINE_ZERO`、pair 85 `rb_iter_reset` 第 1 条指令 `PROJECTION_INSERT`（历史跨 5281,0 → 投影 5421,5）；加载未闭 18 条拆成 **冻结配置 13 / 冻结 Native provider 2 / guest OOM 3**；`d7c9b3ddc0` 再把 3 条 OOM 归到 **verifier 状态分配**（`oom-state-allocation-evidence-20261129.csv`）：pairs 28 `regex_match_full`（第 35 条指令首次捕获）、49 `__trace_probe_log_err`（108）、91 `internal_create_group`（249），**6144 MiB guest 下每臂 3 次 OOM**，内核日志栈是 `bpf_copy_verifier_state+0x15f` / `push_stack+0x7b` / `bpf_check+0x1176`，被杀的是 guest 内的 `python3.12`（loader，pid 68）与 `image_export`，code `VERIFIER_STATE_ALLOCATION_OOM`；pair 49 的槽由 `load_infrastructure` 改记 `incomplete`（load-006 那次没有 verdict 目录），另两条仍是 `load_infrastructure`，13 行 `TYPE_CORRESPONDENCE` 里含 pair 85 `rb_iter_reset`（`kernel/trace/ring_buffer.c:5422`、只给 `PC1`）与 7/8/9/10 `ftrace_*`、29 `hprobe_expire`、33/35 `cppc_*`、45–48 `ftrace_graph/regex_*`、83 `hwp_get_cpu_scaling` 等；确认匹配仍只有 1 条（`HUNK_MATCH=1`）；；132 槽 87 拒 / 13 过 / 26 输入缺失 / 5 基础设施 / 1 不完整。唯一对级变化是 **pair 100 `arena_alloc_pages` 由双输入缺失变成双拒**（−13、第 4 条指令、`kernel/bpf/arena.c` 编译 560 / 旧 553、hunk 未定；前端类型对应修好后重新加载）。**输入侧的版本对应也修了一处**（`retained-version-correspondence.csv`，e5ce0d47a2，46 行 / 23 对）：保留包目录里 `old`/`new` 前缀与源码切片版本的对应有 40 行正向（`FWD_FILE_DELTA`）、**6 行对调（`REV_FILE_DELTA`，pairs 1 `futex_private_hash_put`、3 `futex_hash_allocate`、12 `setattr_prepare`）**，每行包 delta 块数与源码 delta 块数都相等；`real-bugs/recover.py` 现在按该表把记录的 `version` 换成真实 `source_version` 再判。**这只修输入对应，判定计数与已加载产物的判定不变**。**第七次重放是 `sysfs-runner-evidence-20261129`（d553535dbb）**：103 对与 132 槽的判定分布与 component-frontend 全同，只有 5 个槽的 gap 由 `LOAD_DIAGNOSTIC_OTHER` 重编码为 `GUEST_OOM`（2799 单请求复现，每臂 3 次 OOM kill），所以 pair 91 等仍算加载基础设施、`fully_decided` 仍是 85。

---

## 二、五个 case study（计划里的决定性数字取自 eval.tex 各段的 "The deciding number"）

### Case 1 按进程的内核配置

**应用结果概述**：固定local DNS/TCP五对candidate/control官方completed queries/s中位 **8.012075倍（+701.207506%，范围6.020009–10.438653）**，mean latency paired delta **−0.216ms**；root HTTP peer吞吐中位 **−3.596641%**，两对p99分别+24.25/+51.05ms，总1个DNS query丢失，actual2trusted/0verified（3079，800d6e2ccf）。这些是同一Native Unbound配置与其scoped组件比较，不扩为通用DNS排名；Apache 固定对象 GET 五对吞吐差中位 **+622.1143%（7.221143 倍）**、p99 −6.76 ms，原策略 nginx peer 同时 +97.7139%（2937，5e9fdf0f4d）；同类按服务发布在 Memcached 为 **+115.056840%（2.150568 倍）**、p99 −0.368 ms，peer +11.555370%（2984，ecc5e7fd3e）。其余应用观察包括 Redis GET +144.9%（2144）、nginx 静态 GET +473.2%（2159）、在线切换三段 nginx 27,437.886/216,307.230/31,922.590 req/s、Redis 28,535.866/19,956.482/28,854.650 GET/s，以及已建立的 32 个连接接管（2187/2188）；配置功能为选中进程 page-0 映射 7/7、peer 0/7，绑定 PostgreSQL 中位 Native/AOT 1414.718661/1669.156579 TPS（2023/2030），调试 nginx 比值 0.959/1.018、Wine64 16,384 值一致。各项 job、记录与提交在下文和 §九逐项列出；大幅吞吐观察来自固定协议/对象的 trusted 组件，peer 收益及 host 变化仍在，arena 隔离不提供 verifier 证明。 新增 ext4/libMicro 的三窗为 0.253/0.263/0.253 µs/call，修正窗成本 +3.952569%，原策略邻居窗口全部保留（2998，20b0afadbb、8636bb854a）。 256-client PostgreSQL 作用域 tick 的候选窗为 11,766.682314 TPS、p99 52.109 ms，对前/后 TPS +7.931096%/+13.239593%，全部邻居数见 §一（3001，448272ae92）。 UDP reconnect官方reported send-attempt pps三窗123,555/608,958.5/171,212，修正对前后image描述比4.928643×/3.556751×，邻居相对前窗改善/后窗成本并列（3015，64842d2dbb）。 Mutable Memcached预检278比较0不符、实际3trusted/发布恢复3/3，首次SET后invalid1且后续返回新值；1s客户端86,880.58ops/s/p991.079ms只作setup（3021，31f4613bf3）。 Mutable完整30臂中1:99/1:9/1:1的Total配对中位变化为−3.612468%/−16.307677%/−5.860952%；请求回到userspace而三入口组件保留，故报告fallback成本与有限写后读观察（3022–3024，883480240b、c193478258）。 Slab bounded zeroing3073的PG global/scoped为11,203.873633/10,842.923945TPS，scoped/global−3.221651%，五类吞吐均低于global；实际2trusted/0verified，无per-object erasure见证、warmup0tx及固定顺序保留（41b6766afd）。

计划的决定性数字：
- 其他进程相对各自最佳整机配置的吞吐和延迟；
- 调试时只由被检查进程承担的代价；
- 机器不停时抓到错误。

已有证据：
- c642 上 1910–1921（final-20261122）：选中进程映射 page 0 在 7/7 次启动中成功，peer 0/7，两镜像都是，trusted 层。
- PostgreSQL 绑定臂中位 **Native 1414.718661 / AOT 1669.156579 TPS**（2023 / 2030，各三次启动、10 s 预热 + 30 s 测量、发布/恢复错误 0、receipt 记 verified 0 / trusted 1；**六次启动各自的数都在记录里，离散很大**：Native 1414.718661 / 1207.107806 / 1703.980046、AOT 1718.222051 / 1642.116313 / 1669.156579，所以这两个中位不是稳定值；AOT 的 2030 还是修掉"90 s readiness 轮询超时"之后才完成的（原 2024 三次都超时、loader 其实已在起服务）——`final-current-20261123/analysis.md`）。整机臂 1417.98/1521.63 TPS 来自更早的另一批共享主机窗口，记录原文"these observations support successful bound application execution, **not a paired causal speedup**"；同文件还限定：这一臂只特化 socket 分配路径上的 `sk_alloc`，**不测** page-cache 分配策略，也不代表 PostgreSQL 的每一次分配。
- 调试：nginx 原版/调试版吞吐 0.959（Native）和 1.018（AOT），都是单窗口，主机峰值 11.35/36.22。Native 2209（nginx PID 109）和 AOT 2216（PID 100）都是注入的 `prev->next` 损坏被**镜像里 Linux 自己的 `__list_del_entry_valid_or_report`（BTF 函数 565）**接住、内核打出 `list_del corruption` WARNING 且检查器返回 false。但**"机器继续运行"是 debugger 做的**：它恢复 8 字节链接并把返回寄存器强制改成 true，同一 guest 才跑完 nginx/PG/Redis 与完整性检查。记录原话 "Detection comes from the Linux checker; the repair is the debugger's"——两件事不能合成一句（`debug-20261123/analysis.md`、`summary.md` 第 58–64 行）。同一记录还限定：入口命中只证明该组件执行了，不证明每个内部检查器都跑了；shmem list-add 路径依赖透明大页，此镜像关闭 THP。
- Wine64 共 16,384 个值全部一致。
- 汇总在 summary.md（1b94a0d705）。
- 11-27/28 之后新增（都在同一 c642/最终镜像上，明细见本文 11-27/28 节）：
  - 静态路径两种应用都远超对照：Redis GET +50,327.46 req/s（+144.9%，2144）、nginx 静态 GET +60,099.85 req/s（+473.2%，2159），各自按预写中位规则计入收益（+144.9% / +473.2%）；
  - 运行中切换：nginx 三段 27,437.886 / 216,307.230 / 31,922.590 req/s，Redis 28,535.866 / 19,956.482 / 28,854.650 GET/s；
  - 同 guest 双实例（`live-combinations-20261128/analysis.md` 第 28–29 行）：6379 已发布 24,035.345 GET/s、p99 12.755 ms，6380 未发布 5,378.495 / 13.639 ms；**共享 CPU，不是配对速度比**，且 6380 侧"未选中作用域"是按其原始 callback 字段 0 推断、再用原生 GET 计数核对，不是直接断言；
  - 已建立连接接管（`redis-tcp-20261127/live-takeover/analysis.md` 第 5、19 行）：2187 的 32 个客户端源端口全部匹配 `origin=established_receive`、确认是发布前已有的负载连接，共 405,780 次内核回复，其中 7 条因 cache_miss、25 条因 withdrawal 交回 Redis；2188 则 32 个负载端口最终**全部**因 cache_miss 委派，1,776,168 次内核回复，4 种 miss 键都不在实际安装的 99,997 键缓存里（原生快照 100,001 项）。

还缺：c642 上 peer 相对整机配置的配对数字。现有 peer 对照来自 2026-11-17 的旧镜像，且**是两个不同的量，不能并成一句**：①指针追逐（`init_on_alloc` 关/开）peer ns/op 中位 machine-off 48.6（IQR 45.0–67.6）、process-on 59.5（47.0–67.7）、process-on-cgroup 59.9（49.1–62.8）——**不是 1.038 倍**（59.9/48.6 = 1.233，区间重叠）；②**1.038 倍是 PostgreSQL 写 tmpfs 页缓存的吞吐比**：绑定臂 1279.82 TPS 对整机臂 1233.60 TPS（区间 1206.61–1335.57 与 1209.62–1296.77 重叠），记录只说"在此负载的 run-to-run 散布之下没显出第二遍清零"。早先我把这两个数写成一个括号，已拆开（`case1-per-process-config/analysis.md` 第 39–101 行）。调试代价只有单窗口。11-27/28 的收益结论是"候选 vs 对照"的静态/在线比，**不是**"bound vs machine configuration"的 peer 数字。

**11-30 Apache 与原策略 nginx 并发（2937，5e9fdf0f4d）**：`experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`。复用原 HTTP receive 组件（inet_accept/tcp_close），同一冻结 Native/c642、四 vCPU / 2,048 MiB、Apache 2.4.58 event MPM；Apache 在 /apache，8081 端口 nginx 留原策略。每服务 wrk 四线程 / 32 连接 / 30 s；Apache 预热 5 s，nginx 两臂均不预热。测的是固定 40 B GET 与不可变 4,096 B 对象。五对十臂各完成一次，所有数字保留。

| Pair | Apache 原版/候选 req/s | Apache 原版/候选 p99 ms | nginx 原版/候选 req/s | nginx 原版/候选 p99 ms |
|---|---:|---:|---:|---:|
| 0 | 8461.94/99101.37 | 50.47/2.85 | 9860.68/23723.41 | 47.94/4.84 |
| 1 | 13562.92/97071.03 | 8.71/2.57 | 11941.39/23049.70 | 9.35/4.74 |
| 2 | 13799.46/99647.87 | 9.27/3.08 | 12155.98/24034.06 | 9.68/5.06 |
| 3 | 14158.94/95879.72 | 9.11/2.35 | 11099.02/22869.68 | 10.35/4.89 |
| 4 | 10851.66/96899.32 | 17.88/2.28 | 16761.05/22828.63 | 6.91/4.99 |

**配对差的中位数**：Apache **+85,848.41 req/s（+622.1143%，7.221143 倍）**、p99 **−6.76 ms（−74.2042%）**；原策略 nginx **+11,770.66 req/s（+97.7139%）**、p99 **−4.62 ms（−49.3048%）**。五个候选各实际加载 trusted 2 / verified 0、发布恢复 2/2、错误 0；十臂文件字节不符 0、20 次服务器响应比较均匹配 4,302 B，正常关闭 rc 0，结束后 Apache 进程 / socket 均 0。两服务 wrk 错误行 0，内核 WARNING/BUG/Oops/panic 0；trusted 执行不提供 verifier 证明。

候选客户端完成 14,699,748 请求，内核排队 14,699,889 回复（多 141，逐臂 23–32）；两计数停止边界不同，不能作为精确的已完成请求快捷路径比例。host load1 max 4.96–10.05、vCPU runnable wait 15.244–36,550.160 ms；pair 0 原版/候选为 36,550.160/15.244 ms，其余原版 35.887–106.391、候选 16.768–22.040 ms。所有臂保留，host 变化与未换策略 peer 的收益不支持把完整倍数归因于隔离；guest CPU 计数缺失。

前置记录同样保留：2929 rc 1、template oracle ConnectionReset104，原版预热 1 请求/5.01 s（0.20 req/s）、39 read errors / 1 timeout，无时延样本；2931 无组件诊断 rc 1、0 请求/5.01 s、81 read errors，31 UID 查找失败 / 31 child abort / 31 缺 unwind 库；修复运行依赖后 2935 rc 0，2 个实际 fast GET / 8,604 B，7 类 fallback 与 fragmented input 匹配，完整性 0 错、trusted 2 / 发布恢复 2/2、正常关闭 0 / 进程 socket 0。2935 的 leader-ID wakeup 0 只覆盖 7 个 leader，未完整覆盖 event-MPM worker TID；其预热 68,029 请求/5.10 s、13,340.72 req/s、p99 13.92 ms 是准备观测，不能代替 cohort 计时或说明零 worker wakeup。

**11-30 Memcached 的准备记录（2969 / host，2bbd07fd9c）**：`experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`。2969 官方包暂存 rc **0**，包版本 memcached **1.6.24-1ubuntu0.3** 与 memtier **2.6.1**；随后 host 的 client --version rc **127**，缺 libevent core/extra/pthreads/openssl 四项运行依赖，原诊断保留，同一 package staging 已补这些依赖。该阶段 guest、吞吐和 p99 观测均未产生；结果 CSV 的这两行是准备/诊断。计划的 immutable key:1 / 256 B GET 与原策略 nginx 对照尚未成为运行结果（91298fb080）。

**Memcached 后续依赖与 host 准备（2972 / host，bad62b714f）**：2972 暂存四项 libevent 包 rc **0**；host loader 随后仍报缺 `libevent-core-2.1.so.7`、client rc **127**，其传递依赖已加入同一 staging。组件 host dry-run rc **0**；同一 receive 实现按该服务特化 port **11211** / 不生成 HTTP Date，HTTP 默认仍为 **8080** / Date 开启。此时仍无 guest 与吞吐/p99 观测；两次 client rc 127 是独立保留的准备诊断。

**Memcached 的运行依赖、组件与 KVM preflight（2978/2979/2982，dcb62ce905、b9869f66a7）**：2978 运行依赖 staging rc **0**，host client 已可加载；2979 producer rc **0**、产出 inet_accept/tcp_close **2 entries**。host pycompile 与独立 prepare-only 均 rc **0**，seed 在真实 11211 连接可用后才写入，修正的是 daemonize/listen 的准备竞态。

2982 KVM preflight rc **0**：**2 个实际 fast GET / 564 B**，五种替代形式、fragment 和发布前后响应与原版匹配，完整性不符 **0**。官方 memtier **1 s** setup load 完成 **234,986 GET、234,931.97 ops/s、p99 0.551 ms、misses 0**；kernel queued **234,986 回复 / 66,266,052 B**。实际 **2 trusted / 0 verified、发布恢复 2/2、错误 0**；shutdown **0**、drain **0.101455 s**、结束进程/socket **0/0**，nginx peer 在 root cgroup。wakeup **0** 只覆盖记录的 leader IDs。这是一秒准备观测，不提供候选相对原版的性能比或 verifier 证明；后续 2984 五对结果见下。

**11-30 Memcached 五对 cohort（2984，ecc5e7fd3e、cae6269ccd）**：同一 immutable 256 B / flags 0 / TTL 0 ASCII GET key，官方 memtier 4 threads × 8 clients、pipeline 1，原策略 nginx 并发；五对十个 30 s 臂各完成一次、job rc **0**。作用域外 peer 始终保留 root/image 策略。

| Pair | Image GET/s | Scoped GET/s | Image p99 ms | Scoped p99 ms | nginx image/scoped req/s | nginx image/scoped p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 48294.28 | 103950.31 | 2.927 | 2.511 | 20407.12/22605.75 | 6.59/5.91 |
| 1 | 48314.52 | 103903.68 | 2.879 | 2.511 | 20593.87/22603.58 | 6.19/4.80 |
| 2 | 47941.14 | 106210.02 | 2.927 | 2.623 | 20116.76/23166.28 | 5.90/5.04 |
| 3 | 46776.17 | 100561.12 | 2.975 | 2.639 | 20534.57/23208.69 | 5.92/4.85 |
| 4 | 49924.92 | 104234.26 | 2.815 | 2.431 | 20602.11/22982.76 | 5.92/4.86 |

**逐对差的中位数**：Memcached **+55,589.16 GET/s、+115.056840%（2.150568×）**，p99 **−0.368 ms / −12.782216%**；原策略 nginx **+2,380.65 req/s / +11.555370%**，p99 **−1.06 ms / −17.905405%**。邻居保留策略的同时性能改善，减少 server 工作带来的共享资源释放是可能因素，未单独分离其因果贡献。

全部 **22,803,635 GET** 完成，其中 candidate **15,565,978**；候选每臂的 queued counter 等于官方 Count、每回复 **282 B**，queued bytes 合计 **4,389,605,796 B**。这是本组计数一致的观察。所有臂 misses **0**、client commands rc **0**、before/after **20** 次字节比较相同、integrity **0**；五候选各 **2 trusted / 0 verified、发布恢复 2/2、错误 0**。in-guest shutdown **0**，结束进程/socket **0/0**，drain **0.052633–0.893935 s**。trusted/arena compat 的隔离结果不提供 verifier 证明；expiry、LRU/hit statistics 或可变 key 语义未由该 immutable GET 组建立。

原始诊断同时保留：十臂各有 **1** 条 missing pidfile 与 **1** 条 kill-without-PID，合计 **10+10** 条，出现在成功的 in-guest shutdown/drain 已移除 pidfile 之后；属于 post-timing 冗余 cleanup，未删除任何臂。host load1 max **3.30–6.26**，可读 runqueue wait **14.75672–28.43456 ms**；pair **1/control、3/control** 缺全部 4 个 final vCPU samples（共 **8** 个缺失观察），其值只覆盖最后可读区间，不能当作精确全窗总值。Native/BPF 与共享主机效应仍在；wakeup 观察仍限于先前记录的 leader IDs。

DATA 从十份原 run-output.tar.gz 的官方 memcached.json / nginx-peer.txt 重读，20 项服务 rate/p99 与 results.csv 全相同；实际 publication 的 trusted 计数、发布/恢复与最后 drain 也已核对。上述百分比均为五个逐对百分比的中位数。 后续 8e137a7b88 的独立结果复核亦重读十臂 vendor JSON/text、peer wrk、QEMU 输入、cgroup、字节文件、stderr 和 host samples，复算统计与计数一致；总计数吻合不构成每个请求一一归因的证明。

**11-30 ext4 cached overwrite 准备（8e137a7b88、0562f0a5d2）**：已提交 CSV 的四项准备结果均为 rc **0**：host component dry-run 为 **1** requested root；guest-launch dry-run 为 **3** planned windows，配置 **4 vCPU / 2 GiB**、snapshot ext4；job **2985** 生成 **1** 个官方 libMicro pwrite 静态程序（固定 revision f5dbb6e036398048f079c989e214a6d72aaa9aba）；job **2986** 为 stable a11dedb18cd0 的完整 `ext4_block_write_begin` 生成 **1 entry**，package present，不重建 image。该 CSV 发布点尚无 guest 性能或 folio-order 观测；analysis 中的 queued 文字早于这两个已提交完成行。planned image/fixed/image 三个 30 s 窗口不是执行结果，masked PFN/nonpresent mapping 的 folio order 保留为 unknown。

**ext4 finite preflight 的实际记录（2988/2995/2996，91e7e48196）**：2988 rc **0**，三个 **3 s** image/fixed/image 窗口的 contained official libMicro invocations **1,177/994/1,043**，usecs/call 中位各 **0.273/0.273/0.273**；负的 individual timer-adjusted medians 也留在 raw。实际 **1 trusted/0 verified、发布恢复1/1、两次 update0/detach0**。folio observer 因冻结 PROC_PAGE_MONITOR 接口不存在报 FileNotFound，order 为 unknown。2995 rc **0**，正常完成三窗/发布恢复1/1，observer 为 tracefs EINVAL，未发布每窗数值；2996 rc **1**，仍有 observer EINVAL，并发生 driver NameError(target)，本地 adapter 随后修正（4efe8368c1）。这三次按序保留，均非完整 30 s cohort；folio order 没有可用观测，不能由准备完成推断 large-folio 回归已被触发。

**ext4 修正体的一次完整 cohort（2998，20b0afadbb、8636bb854a）**：冻结 c642/Native、4 vCPU/2 GiB、同一次真实 KVM 的 image/fixed/image 三个 30 s 窗口；完整 stable a11dedb18cd0 的 `ext4_block_write_begin` 只发布给 /libmicro，网络邻居保留 image。官方 libMicro pwrite_u1k、每 invocation 200 samples、1,024 B pwrite，报告 invocation medians 的中位数：

| 窗口 | usecs/call 中位 | 完整落窗 invocations | invocation 中位最小/最大 usecs/call |
|---|---:|---:|---:|
| image before | 0.253 | 9,075 | −5.055 / 0.793 |
| scoped fixed | 0.263 | 9,942 | −2.388 / 0.573 |
| image after | 0.253 | 9,680 | −5.683 / 0.563 |

修正窗比前后两个 image 窗均 **+0.010 µs/call（+3.952569%）**；计时越低越好，这一观察是成本。未将其倒数称为吞吐。全部 **28,971** 次 invocation rc **0**，**225** 个负的 timer-adjusted vendor medians 与 **1** 个零值保留；**268** 次窗外、**6** 次跨界分别保留时钟和 overlap，不整次归进某窗。短 invocation、默认 batch、计时量化和开销修正均影响解释。

| 原策略邻居 | Before req/s | Fixed req/s | After req/s | Before p99 ms | Fixed p99 ms | After p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| http/selected | 774.313336 | 785.121934 | 790.363398 | 15.752054 | 15.350876 | 15.945498 |
| http/peer | 782.737416 | 792.700718 | 783.136524 | 15.644802 | 15.356816 | 16.416007 |
| redis/selected | 787.885465 | 840.644037 | 820.013845 | 18.808747 | 16.056220 | 17.951860 |
| redis-get/selected | 780.564539 | 829.559649 | 821.297122 | 18.561082 | 16.530530 | 17.668794 |

实际 **1 trusted/0 verified、发布恢复1/1、两次 policy update0（0.575652/0.091762 ms）、detach0**，official loop/loader 均 **0**；**8,000** Redis keys 一致、HTTP continuity/client errors **0**、kernel BUG/Oops/panic/WARNING **0**。窗口 host load1 max **9.27/8.72/9.77**，各 4/4 vCPU 可读、runqueue wait **22.159198/21.192530/21.708660 s**。全程末尾缺 **4** 个 vCPU samples，整运行 wait **71.369001 s** 只覆盖最后可读 **105.561 s**，不是完整 **116.378 s**；与窗口值分开报告。controller 保留 **6** 条 missing /proc/*/task/*/children；逐 invocation stderr 全为官方 Running duration 提示。

folio observer 仍为 tracefs **EINVAL/define**、order **unknown**；没有 per-entry hardware witness。program **6** 被观测 **87** 次，但 run_cnt/run_time_ns 均 **0**，两者都不能推断执行与否。libMicro 的实际 self-cgroup 未导出，已有证据是 startup echo0、exec/fork 继承与 rule cgroup **13**，邻居 after/rollback 的 cgroup 文件实际为 root。pwrite 只检查返回 **1024**，**没有 file-content oracle**。因此这条是具名官方负载上的 scoped repair 比较，尚未证实大 folio 回归被重现或消除，也未分离 0.010 µs 的因果来源；arena compat 隔离不提供验证或安全证明。独立结果复核已完成（8636bb854a）；DATA 重读原 archive 的 **28,971** 份 vendor median/sample/size 与 stderr、重算全部 invocation 时钟归属及三个窗口，并核对 **12** 个邻居窗口/host 字段与提交 CSV 一致。

**UDP reconnect 修正的准备计划（f931623810，运行结果0行）**：`udp-reconnect-regression-20261130/results.csv` 在该计划发布点仅表头。计划把完整 `udp_lib_hash4` 修正和作者发布的单文件 benchmark 交给既有 producer/runner，官方协议为 **500 sockets/200,000 次64 B send attempts**；这是 offered send/lookup cost，接收队列刻意不 drain，不代表成功交付吞吐。4 vCPU/2 GiB、三个30s窗和原策略 nginx/Redis 邻居尚为计划，没有本地 pps、功能或 tier 数字；不把上游结果当成本机观察。

**UDP reconnect 准备与有限预检（3008/3009/3012，ef417f4663、f62974b941）**：3008 rc0、1个作者原始C静态程序；3009 rc0、1个完整 udp_lib_hash4 entry/package；host launch dry-run0、3 planned windows，scope/publisher/controller 同为 /udp-hash4。3012真实KVM preflight rc0，三个短窗的官方 reported send-attempt pps 为 **205,673.5/668,581/201,920**，完整落窗 **2/6/2**；共 **15** invocations、非零exit **0**、非空stderr **0**，实际context /udp-hash4、**1trusted/0verified、发布恢复1/1/错误0、loop0/controller0**。这是一组setup观察，尚非30s cohort；官方code可能提前send break仍以声明200,000/elapsed报pps，rc0本身不证明实际send/lookup次数或成功交付，arena隔离不提供验证。邻居短窗同样保留：

| 原策略邻居 | Before req/s | Fixed req/s | After req/s | Before p99 ms | Fixed p99 ms | After p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| http/selected | 1060.830932 | 858.235070 | 897.627544 | 11.410576 | 14.495519 | 12.860245 |
| http/peer | 1046.259079 | 966.672978 | 865.776244 | 12.003047 | 12.969107 | 12.711642 |
| redis/selected | 1178.134353 | 821.780161 | 977.979687 | 11.366634 | 19.421290 | 16.235104 |
| redis-get/selected | 1182.505909 | 836.918216 | 978.703580 | 11.604150 | 19.559103 | 15.423997 |

**UDP reconnect 完整 cohort（3015，64842d2dbb）**：4 vCPU/2 GiB、冻结 Native/c642、同一次真实 KVM 的 image/fixed/image 三个30s窗，官方 buggy 500 200000 协议。reported send-attempt pps 中位为 **123,555/608,958.5/171,212**，修正窗对前/后 image 的描述比为 **4.928643×/3.556751×（+392.864311%/+255.675128%）**；完整落窗 **13/72/24**，最小 **62,240/423,508/124,748**、最大 **225,237/744,115/210,448 pps**。全部 **113** 次 invocation rc0/stderr空；**109** 次完整落窗、**4** 次partial/crossing（inv0/14/87/112）分开保留，wholly outside **0**。官方reported attempts不代表成功交付或已确认lookup次数；ENOBUFS不计数且接收队列刻意不drain，rc0不提供全包成功结论。

| 原策略邻居 | Before req/s | Fixed req/s | After req/s | Before p99 ms | Fixed p99 ms | After p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| http/selected | 754.539539 | 909.522197 | 943.752889 | 18.683994 | 14.950468 | 13.027698 |
| http/peer | 833.765521 | 913.921499 | 974.132894 | 17.597733 | 14.797125 | 12.602899 |
| redis/selected | 536.458719 | 893.691379 | 929.286220 | 33.019201 | 20.934891 | 20.393280 |
| redis-get/selected | 544.632562 | 887.692332 | 937.045615 | 32.308106 | 20.723107 | 19.893010 |

邻居相对 first image 吞吐更高/p99更低，相对 last image 吞吐更低/p99更高，两个方向均保留。实际 benchmark context /udp-hash4、邻居root；**1trusted/0verified、发布恢复1/1/errors0、更新3.165147/1.137474ms、detach0**。8,000 Redis keys一致、HTTP continuity/clienterrors0，20,339 late completions保留，kernel BUG/Oops/panic/WARNING0。6条proc-children缺失及tail早于log创建的诊断均保留，log随后出现并被follow。窗口host load1 max **8.41/8.61/8.00**、四vCPU wait **44.022543/19.023994/20.422555s**；whole-run缺4个final samples，97.590686s wait只覆盖最后可读104.543166s，而非105.355044s全程。首窗wait更高，完整倍数未被单独归因于修正。

独立结果复核已重算113份输出与16份邻居数组（312,794 observations）；DATA另重读全部113份vendor pps、按时钟重算109次归属及4次partial、三个中位/min/max，12个邻居窗口/host字段与CSV、发布恢复回执吻合。93次program观察中82次含id5，runstats均0，仍无硬件入口执行见证，也无UDP交付内容oracle。该结果支持具名负载的scoped repair描述，Native/BPF/shared-host/单cohort的因果限制保留；arena compat隔离不提供验证或安全证明。

**Memcached 可变key的准备计划（f9d14995b2发布点，结果CSV仅表头）**：先前immutable GET五对2.150568倍数字保持不变。新计划由真实Memcached负责SET，固定副本在受控idle点初始化一次，任何首次write/fallback使invalid word从0到1，此后服务请求由原Memcached userspace处理，三个component根仍保持发布，不自动refill/rearm。有限预检要先见两个fast GET，再经已delegated连接的SET、fragment/pipeline/noreply及写后读比较验证最新256B值；目前这些仍为计划，没有执行结果或coherence证明。后续矩阵计划SET:GET **1:99、1:9、1:1** 各五对、官方memtier4threads×8clients/pipeline1、30s、4vCPU/2GiB，root nginx并发；report所有gain/cost。无新producer/guest/ops/p99观测，不将不可变结果推广到持续可变缓存；arena compat仍为隔离而非验证。

**Mutable Memcached host 准备与adapter复核（6963c4690d、aa11c4e269）**：mix **1:9** 的control prepare-only rc **0**（shell syntax/pycompile0）；candidate在producer **3019** 产物尚未出现时 prepare-only rc **1**，缺 package/files.json。这是pending product依赖，guest尚未提交，没有ops/p99或真实SET/GET结果。候选完整host dry-run及加载/正确性需实际产物后给出。

独立adapter follow-up已完成，保留实际观测边界：oracle计划读 **pad0 before SET / pad1 after STORED**，before-userspace-parse次序来自源码，不由ACK前后采样单独证明。fresh GET batch是 **32请求/8workers**，不是32个同时读；官方 --random-data令timed SET改变256B内容，fast_path_share诊断分母是Totals（GET+SET），不是completed GET count。review没有新增baseline/matrix，也没有把代码复核当作KVM正确性；原三mix各五对的负载计划与immutable2.150568倍记录分别保留。

**Mutable Memcached 实际包与写后读预检（3019/3021，ec5f9c9edb、31f4613bf3）**：producer3019 rc **0**，实际package **3 entries：inet_accept/tcp_recvmsg/tcp_close**；产物出现后的candidate prepare-only **0**。先前candidate缺package的host rc1独立保留。真实KVM preflight3021 rc **0**：先有 **2 actual cached GET/564 B**，legacy SET之前pad **0**，STORED之后pad **1**；**8** 次不同值变化以及fragment/pipeline/noreply路径，**278** 次比较/不符 **0**。32 fresh GET经8 workers安排，连同old/writer读取保留实际响应，不把这组当作32个同时读或完整coherence证明。

DATA重读原 mutable-oracle.json 的 **278** 条wire记录：每条actual都是 **282 B**，包住各自 **256 B** expected value；逐字节与完整VALUE/END响应一致，所有equal字段为true。8条SET ACK均为STORED，invalid_after_writes为 **8个1**，two_get_stats_delta实际为hits **2**/bytes **564**。这是采样的SET前/ACK后状态，before-userparse的次序仍由源码建立，而不是ACK前后采样单独证明。

官方memtier的 **1 s、SET:GET=1:9** setup统计如下；不是完整matrix或候选/对照性能比：

| 官方JSON项 | Count | Ops/s | p99 ms | Misses/s | Connection errors |
|---|---:|---:|---:|---:|---:|
| Totals | 86,942 | 86,880.58 | 1.079 | 0.0 | 0 |
| Gets | 78,234 | 78,178.73 | 1.071 | 0.0 | 0 |
| Sets | 8,708 | 8,701.85 | 1.087 | 0.0 | 0 |

实际 **3trusted/0verified、发布恢复3/3/errors0、final invalid1**，launch/controller/shutdown均 **0**，结束pids/sockets **0/0**、drain **0.104558616 s**。最后drain记录为空进程/socket0；publication与vendor JSON均由原archive核对。Arena compat隔离不提供verifier证明，mutable路径在首次失效后将请求交给原Memcached userspace，三个替换根（含tcp_recvmsg wrapper）仍保持发布，没有以这次正确性预检宣称持续mutable-cache加速。三种mix的control/candidate共 **6** 个真实包host cohort plans全部 **0**，各比率完整矩阵已排队；31f4613bf3发布点没有matrix计时行，不填入假设吞吐。

**Mutable Memcached 三种mix的完整矩阵（3022/3023/3024，883480240b、c193478258）**：每种mix五对、共 **30** 个4-vCPU/2GiB真实KVM臂，每臂30s，均只运行一次、全部保留。**15** 个候选最后invalid=1，timed kernel GET hits/bytes均 **0/0**。失效后原Memcached userspace服务请求，但 **3个已发布根仍安装，包括tcp_recvmsg replacement/wrapper**；不是component detachment或整个kernel恢复Native。这里测得的是单调失效后的fallback成本，不能沿用immutable2.150568倍作为持续mutable加速。

下面的百分比是五个逐对百分比的中位数，delta是candidate−control；原CSV保留每个臂、每对差和vendor精度。

| SET:GET | Application | Δ ops/s | Median paired % | Δ p99 ms |
|---|---|---:|---:|---:|
| 1:99 | Totals | -922.46 | -3.612468 | -0.128 |
| 1:99 | Gets | -913.14 | -3.612176 | -0.128 |
| 1:99 | Sets | -9.33 | -3.645243 | -1.088 |
| 1:99 | nginx-original | -471.80 | -3.763681 | -2.720 |
| 1:9 | Totals | -4116.60 | -16.307677 | +1.792 |
| 1:9 | Gets | -3704.82 | -16.308408 | +1.920 |
| 1:9 | Sets | -411.78 | -16.301100 | +1.280 |
| 1:9 | nginx-original | -1181.41 | -9.769710 | +1.040 |
| 1:1 | Totals | -2895.71 | -5.860952 | +0.080 |
| 1:1 | Gets | -1447.84 | -5.860958 | +0.080 |
| 1:1 | Sets | -1447.88 | -5.860984 | +0.080 |
| 1:1 | nginx-original | -723.95 | -3.564319 | +0.070 |

| Requested SET:GET | Completed Total | GET | SET |
|---|---:|---:|---:|
| 1:99 | 7,539,872 | 7,464,312 | 75,560 |
| 1:9 | 7,419,679 | 6,677,562 | 742,117 |
| 1:1 | 14,043,394 | 7,021,613 | 7,021,781 |

合计 **29,002,945 ops = 21,163,487 GET + 7,839,458 SET**，nginx邻居完成 **13,403,148 requests**。30臂最终Native值均相同于读取值且不同于初始template，misses/ConnectionErrors/client errors/最终integrity mismatches均0；没有启用vendor data_verify，**并未逐一检查timed values**。3021的278个finite comparisons是 **3个首次write前/275个mutation后**，与这里的30个最终值检查分别报告；不推广为无限并发coherence、LRU/statistics等价或安全证明。Trusted arena compat提供隔离而非验证。

**逐臂 SET:GET 1:99**（Total/GET/SET为ops/s，nginx为req/s，p99均ms）：

| Pair | Arm | Total ops/s | Total p99 | GET ops/s | GET p99 | SET ops/s | SET p99 | nginx req/s | nginx p99 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | control | 21171.22 | 16.639 | 20958.98 | 16.639 | 212.24 | 15.807 | 11031.26 | 30.290 |
| 0 | candidate | 21313.43 | 15.679 | 21099.82 | 15.679 | 213.61 | 14.719 | 11497.44 | 24.120 |
| 1 | candidate | 24560.54 | 13.503 | 24314.33 | 13.503 | 246.22 | 13.759 | 12700.00 | 22.720 |
| 1 | control | 29099.63 | 11.903 | 28808.13 | 11.903 | 291.50 | 11.903 | 13426.66 | 21.220 |
| 2 | control | 28834.47 | 12.607 | 28545.55 | 12.543 | 288.92 | 13.823 | 14529.13 | 25.490 |
| 2 | candidate | 26256.42 | 12.479 | 25993.26 | 12.479 | 263.15 | 12.415 | 13682.63 | 22.770 |
| 3 | candidate | 24612.99 | 13.247 | 24366.36 | 13.247 | 246.62 | 12.671 | 12318.78 | 22.770 |
| 3 | control | 25535.45 | 14.143 | 25279.50 | 14.143 | 255.95 | 14.079 | 12386.26 | 31.550 |
| 4 | control | 24881.43 | 14.271 | 24632.18 | 14.271 | 249.25 | 14.527 | 12535.60 | 22.810 |
| 4 | candidate | 25038.45 | 14.143 | 24787.50 | 14.143 | 250.94 | 15.551 | 12063.80 | 26.410 |

**逐臂 SET:GET 1:9**（Total/GET/SET为ops/s，nginx为req/s，p99均ms）：

| Pair | Arm | Total ops/s | Total p99 | GET ops/s | GET p99 | SET ops/s | SET p99 | nginx req/s | nginx p99 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | control | 23275.92 | 15.743 | 20947.88 | 15.743 | 2328.04 | 15.807 | 11983.05 | 38.650 |
| 0 | candidate | 24404.59 | 14.463 | 21963.58 | 14.463 | 2441.02 | 14.463 | 12329.01 | 22.140 |
| 1 | candidate | 24618.44 | 14.591 | 22156.01 | 14.527 | 2462.43 | 15.103 | 12556.93 | 25.550 |
| 1 | control | 29415.41 | 12.031 | 26473.40 | 12.031 | 2942.01 | 12.095 | 14065.88 | 19.620 |
| 2 | control | 25896.18 | 13.567 | 23306.01 | 13.567 | 2590.17 | 13.823 | 12453.84 | 25.080 |
| 2 | candidate | 21255.83 | 15.615 | 19129.85 | 15.551 | 2125.97 | 15.807 | 11017.44 | 26.120 |
| 3 | candidate | 20244.95 | 15.999 | 18220.01 | 15.999 | 2024.95 | 15.999 | 10911.17 | 27.010 |
| 3 | control | 24361.55 | 14.207 | 21924.83 | 14.079 | 2436.73 | 14.719 | 12092.58 | 21.740 |
| 4 | control | 26809.71 | 12.671 | 24128.18 | 12.607 | 2681.53 | 12.927 | 13050.31 | 22.260 |
| 4 | candidate | 27002.05 | 12.479 | 24301.45 | 12.479 | 2700.59 | 12.863 | 13511.40 | 22.490 |

**逐臂 SET:GET 1:1**（Total/GET/SET为ops/s，nginx为req/s，p99均ms）：

| Pair | Arm | Total ops/s | Total p99 | GET ops/s | GET p99 | SET ops/s | SET p99 | nginx req/s | nginx p99 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | control | 42629.02 | 4.927 | 21314.27 | 4.895 | 21314.74 | 4.927 | 17797.14 | 14.230 |
| 0 | candidate | 46042.44 | 2.975 | 23020.95 | 2.959 | 23021.49 | 2.991 | 19554.14 | 5.700 |
| 1 | candidate | 45613.40 | 2.991 | 22806.37 | 2.991 | 22807.04 | 3.007 | 19362.61 | 5.930 |
| 1 | control | 49237.72 | 2.911 | 24618.51 | 2.911 | 24619.21 | 2.927 | 20145.63 | 5.660 |
| 2 | control | 48478.59 | 2.847 | 24239.01 | 2.831 | 24239.58 | 2.847 | 20311.03 | 5.640 |
| 2 | candidate | 45789.74 | 2.927 | 22894.65 | 2.927 | 22895.09 | 2.943 | 19587.08 | 5.710 |
| 3 | candidate | 44825.04 | 3.119 | 22412.24 | 3.119 | 22412.80 | 3.119 | 19084.44 | 6.270 |
| 3 | control | 49570.17 | 2.943 | 24784.80 | 2.943 | 24785.37 | 2.943 | 19816.46 | 6.190 |
| 4 | control | 49406.82 | 2.975 | 24703.13 | 2.975 | 24703.70 | 2.991 | 20340.36 | 6.160 |
| 4 | candidate | 46511.11 | 3.023 | 23255.29 | 3.007 | 23255.82 | 3.023 | 19711.22 | 6.200 |

矩阵的15个候选均实际 **3trusted/0verified、发布恢复3/3/errors0**，30臂shutdown rc0、pids/socket0/0、drain **0.051367–1.037615s**；这只是被观测的正常shutdown/rollback，不是普遍lifetime safety。3022/3023在host0–3上重叠，3024在3022结束后启动、首个control仍叠到3023尾部，**不同mix绝对rate不能隔离ratio效应**。1:99/1:9的host load1 max联合范围 **6.02–8.68**，1:1为 **5.16–7.95**；四vCPU observed runqueue wait范围分别 **35.252–59.483s、38.192–56.950s、0.014628–12.089s**。

全部 **20** 个缺失final-vCPU observations保留：1:99的pair1/control、pair3/candidate以及1:1的pair0/3/4 control，各缺4个；这些wait只覆盖最后可读区间。30个read-only warmup都实际完成GET，镜像/vmlinux/服务与客户端输入一致；host变化、Native/BPF差异、保留的receive wrapper及single cohorts均限制因果归因。

独立结果review已完成；DATA另重读30份原archive，核对 **120项** vendor/wrk rate+p99与Count、**60个**逐对变化、**12个**中位数、30个最终值、15份publication/invalid/counters与最后drain。原始记录保留 **345** 条libbpf skipping、**45** 条legacy-stack notices，kernel BUG/Oops/panic/WARNING/OOM观察0。tcp_close/tcp_recvmsg/inet_accept分别被观测 **392/391/389** 次，runstats全0；**389** 个scope_query有 **388** 个positive samples，这是policy query，不是replacement-entry执行见证。finite写后读与所测fallback成本是该组范围，未建立持续mutable加速或普遍coherence。

### Case 2 agent 以普通用户改自己的内核

**应用结果概述**：提案 1875 的 LLVMCore 五对构建时间差中位 **−40.947779 s（−4.9%）**（2026，4e5f4d5fd6），整内核五对 **−1.573127 s（0.84%）**（2011，e63071434f），npm 完整五对 **+19.159 s**（2064，4bed2cc9fa）；按负载发布据此让 Linux/LLVM 选该函数、npm 保留原函数。其余完整 libbpf 组含 1875 的 −16.950225115 s，两个 verified 全内核候选分别 +19.257882332/+7.360024626 s，冷读/匿名映射候选 +32.286604292/+32.878661572 s，brk 四个完整配对另逐项保留。单次启动 2923 的 Linux/LLVM/npm 原版→split 为 315.402338→173.177773、435.891125→290.693888、211.059170→103.026302 s（a7bd215386、40cf9aeac6）；未换函数的 npm 也快 51.186%，次序、无 cache flush 与共享主机条件随数值报告。这些应用时间与普通/站点诊断各自列在下文和 §九，verified 与 trusted 发布均有实测。

计划的决定性数字：
- 任务时间；
- 每个注入版本在运行前得到的结论；
- 旁边服务的尾延迟和数据完整性。

已有证据：
- 五个注入版本：普通 verifier 接受 4 个、拒绝 1 个（帧溢出：报出的局部栈深 **8,784 B**、合并尺寸 **8,808 B** 是它的第一条限制拒绝，`final-verdicts-20261122/analysis.md` 第 11/15 行）；位点溯源检查器在两个镜像上 10/10 拒绝（8 个契约发现加 2 个普通拒绝）。**但记录自己限定**（`site-provenance-20261123/analysis.md`）：这 10 条是"包/镜像比较"结果，不是 5 类独立被检出的缺陷；五个变体共用一个已经先于 `xas_reload` 就把 `folio_try_get` 挪过的 agent base，所以那条协议发现**不能算作对"未初始化读"的检出**；uninit-slot 实际只读 `[-32,-25]`、`[-56,-49]`、`[-38,-38]` 三段栈，全部已初始化。
- 合法改动的结果是 12 接受、11 拒绝、5 open（`site-provenance-20261123/review-next-handoff.md`、`corrected-0900/analysis.md`）。但记录**不把这 11 个都叫误拒**：9 个是普通 verifier 的 stock 拒绝（记录原文 "the nine stock refusals … are not evidence of nine newly discovered source bugs"），2 个是源协议发现（M10 filemap_get_entry 的 acquire-before-reload 次序，记录说这是"retained agent base 里已经存在的真实改动"，另加 alloc_pid 的命名空间前提）；后者是**发现**，不是误拒。所以"误拒 11/28"这个说法只在把两类都算作 lane 侧问题时才成立，本文按记录分开写：**9 个 stock 拒绝 + 2 个源协议发现 + 5 个 open**。原函数自比较 2,098/2,098 通过。
- agent 闭环在 will 上（will-agent-20261124，d06a80de48；todo 第 5 行）：
  - 第一个版本被检查器拒绝；
  - stat 配对 1527 的 libbpf 编译从 28.537634144 s 到 29.655555685 s（+1.117921541 s、+3.917358865%），没有收益（该候选实际加载 verified 1 / trusted 0；`analysis.md:568-572`）；
  - nginx p99 8.23→8.64 ms，PostgreSQL p99 79.647→84.921 ms。
- 编译加服务对照：30.13/30.10 s 对 30.29/30.41 s（e041b5c002）。

11-27/28 更新（改写了上面的"没有收益/没有第一次保留"）：
- 按操作员记录 9b2312e512 重判 30 次构建提交，**5 组完整计时的任务时间中位差为负**：1794（−1.708308873 s）、1860（−0.652358035 s）、1875（−16.950225115 s）、1921（−0.176892355 s），加 1623；首个完整较短任务时间组为 1623，自 producer 1452 起 25,777.788270558 s（`case2-result.md`，78289b0587）。
- 服务侧 tcp_poll 中位 −87.8 ms（五对差 +390 / −981.28 / −370 / −87.8 / +218.26），但 **trusted 1 / verified 0**：候选的普通验证走 **100 条指令**后对 R1 `rcu_untrusted_ptr_or_null_` 判 −13；记录另写原始日志的 socket_wq 悬空点在**第 137 条指令**（站点报 PC132），两个数是不同对象、别混读（1903，4bb9b583b4；`verify-service-tcp-poll-20261126/analysis.md:36-38,80`）。
- 全内核构建环的候选走的是**另一层**：2060 的五个候选、2069 的 word8 五臂、2073、以及 1921 的五个候选**实际加载 verified 1 / trusted 0**，发布/恢复 1 个入口、错误 0（`linux-kernel-agent-20261127/analysis.md`）。所以 case 2 既有 verified 层发布，也有 trusted 层发布，两者并存；verified 层本身没带来更好结果（2060 中位 +19.257882332 s、word8 +7.360024626 s，两处候选侧都更慢）。
- 全内核构建环：7 个新提案 5 拒、2 个候选更慢（memset 中位 +19.257882332 s、word8 +7.360024626 s），首个全内核五对（复用 1508/1510 的 clockevents 包，两臂普通/对照 verified 0、候选站点 OPEN46）准备就绪、**未计时**（b86656c76d）。
- 11-28 20:40 又准备了一个（`build-wide-20261128/plan.md`）：走 Native `handle_mm_fault` 入口替换 `do_read_fault` 的冷读填充，复用既有 runner 与 `case2-keep-rule.json` 的五对中位规则。**11-29 已生产、已开五对队列**：producer 2356 返回 0 并产出真实 `handle_mm_fault` 入口，五对 cohort **job 2397 / trial 1795912306126658332**（11-29 的 2397；11-23 的 ext4 AOT 十对也叫 2397，同号不同日）00:31:46–01:27:39 跑完十臂，collector 2402 收 compact 观测；**中位 +32.286604292 s（逐对候选÷对照的比值中位 1.132944195；本次它恰好也等于两组中位之比），候选侧更慢**——五对逐对 +32.286604292 / −34.052256456 / −37.856368296 / +68.365829837 / +75.207504826 s（两对更快未改判定），十臂全部返回 0、六类完整性全过，候选 trusted 1 / verified 0、发布恢复 1/1；对照侧 nginx 62 次超时、候选 0 次。记录限定：保留的 2,085 个样本覆盖全部 vCPU 与并发服务，不是纯构建的内核时间拆分，2049 只是不完整前缀，**所以这是"一致的故障路径假设"，且"发布并成功构建"不确立每条新 fault-around 分支都执行**（3a15573aa1）。**11-29 的 2434 补上了"构建自己的 cgroup 里有哪些内核热点"这一层**（`build-task-profile-20261129/analysis.md`）：冻结镜像上一次诊断、不发布组件，2,604 轮寄存器采样 / 10,416 个全 vCPU 样本、2,348 个带 cgroup 关联，其中**build cgroup 73 占 903 个**，`kernel_init_pages` 297、`cc1` 的 `prep_new_page → kernel_init_pages` 285；但这 143.85 s 观测开销使**它不能与 2085 或 2397 的计时相比**，所以仍是诊断而非收益数字（1d2cd9c678）。另有普通对照 2401（两个保留对象的直接 syscall 重放）与 review 2404：原版与候选都**被拒**，加载 −22，首个诊断分别 `invalid func unknown#3216` / `unknown#3480`，各 1 个失败、1,497 / 1,457 条前提未定——记录明说这是**直接 syscall 重放观测，不是组件发布或执行结果，也不决定发布**，Source 调用/操作重定位对应关系仍待查（`build-wide-20261128/controls-summary.json`，8a998c5075）。
- 11-29 02:01 起第三个全内核提案（**普通可写私有匿名映射的选择性填充**，走真实 `vm_mmap_pgoff` 入口）开了五对 cohort 2443（1795917707541631684），collector 2445 跟随；**10 个臂已跑满、全 0**，中位差 **+32.878661572 s**、逐对**候选÷对照**比值中位 1.174666882（对照÷候选是 0.851305），按预写的"中位差 < 0 才计收益"规则，候选侧更慢（`analysis.md` 已发布）。配套普通/站点对照 2444/2446 返回 0：原版 entry verified，候选 -13 拒、`R2 invalid mem access 'ptr_or_null_'`，站点报告 1 个失败 / 83 条待定，**对照不决定发布**（`anon-map-populate-20261129/controls-summary.json`，70e0c887e8）。
- 11-29 03:05 起第四个全内核提案（**`__x64_sys_brk` 入口在堆成功增长后置 populate 标志**，用保留包里真实的 `object-0_2329.o`、由 `SYSCALL_DEFINE1` 生成的入口，不是手写 stub）开了五对 cohort 2464（1795921551583289621，03:05:52→03:56:28，返回 Failed 1），预写规则同样是"中位差 < 0 才计收益"。**十臂各只尝试一次，九臂有完整观测；对照 `pair-03-image` 没有 build、服务 p99、CPU 记账或完整性记录，保留串口只有 SeaBIOS/iPXE 前缀**（`tools/kvm_guest/memory.py:142` 的 QMP 读超时，发生在 `pin_vcpus`、guest 未起），所以记录判 **INCOMPLETE**：四对完整不足以给五对中位，`decision.json` 的 `median_delta_seconds` / `median_ratio` 都是 null，`all_integrity_pass` false，**缺失的对照不拿 0 或另一次运行顶替**（发布/恢复 1/1、0 错误仍在）。记录给的逐对表（对照 / 候选 / 差，秒）：0 → 224.498912675 / 357.863767889 / **+133.364855214**；1 → 247.967877289 / 357.748975934 / **+109.781098645**；2 → 233.376465977 / 234.853792642 / **+1.477326665**；3 → 缺失 / 223.398804897 / 缺失；4 → 242.825459761 / 224.025902828 / **−18.799556933**，即三个为正、一个为负。记录明说主机争用与完成时间不齐都可见，这些有限观测**不支持更大的收益结论、也不支持一般因果结论**。九臂 build/ELF/负载校验与 16 项状态全 0，五个候选 trusted 1 / verified 0；nginx 超时对照 0（四臂）/ 候选 28。普通重放 2465：原版 verified、候选 −13 `R6 invalid mem access 'ptr_or_null_'`、站点 2 失败 / 189 待定。记录结论：**"大收益"的 case 2 任务仍未达成**，与已完成的冷读、匿名映射两次候选结论（+32.286604292 / +32.878661572 s）一起看，路线没留下 build 级收益；下一步需要更强的"可避免内核工作"归因（`brk-populate-20261129/analysis.md`，fe977d0c09）。

还缺：
- 真实 agent 在 LLVM、npm 上的任务时间。已跑 Linux tools/lib/api、libbpf，以及 11-27 起的全内核构建环。**11-29 三个提案各有结论、都不是收益**：冷读填充五对跑满、候选中位 +32.286604292 s、匿名映射五对跑满、候选中位 +32.878661572 s（`anon-map-populate-20261129/analysis.md`）、`__x64_sys_brk` 五对因对照一臂 QMP 超时成为 **INCOMPLETE**（`brk-populate-20261129/analysis.md`）。记录据此写"路线没留下 build 级收益、下一步要更强的可避免内核工作归因"。**同一内核提案在不同编译负载上方向不同**：整内核构建上候选快 1.573 s（0.84%，2011）、LLVM 上快 40.9 s（4.9%），npm 上慢 19.2 s；按作用域发布即按负载分别报这三个数，整内核构建与 LLVM 保留该提案，npm 上原实现不动。
- 和 BPF token、microVM 的对照。

**11-30 同一次启动的按负载组合（2923，a7bd215386）**：`experiments/usecases/uc2-agent-self-change/will-agent-20261124/scope-1875-analysis.md`。四 vCPU / 12,288 MiB，原版与 split 各阶段同时启动 Linux、LLVM、npm；Linux/LLVM 用提案 1875，npm 留原函数。Linux 时间 **315.402338 → 173.177773 s（−142.224565 s，−45.093%）**，LLVM **435.891125 → 290.693888（−145.197237，−33.310%）**，npm **211.059170 → 103.026302（−108.032868，−51.186%）**。两个 build/ELF 校验均 0，产物分别 3,056,784/9,835,288 B；两个 publisher 各 trusted 1、发布恢复 1/1、0 错。npm 两阶段均 107 suites（1 failed / 105 passed / 1 skip）、4,210 asserts（1 failed / 4,207 passed / 2 skip），test status 1，wrapper 0；cgroup inode 13/28/43。未换函数的 npm 也变快 51.186%，因此一次原版→split 的次序、缓存和争用都可能影响数字，不能把全部差值归因于组件。host load1 max 16.26、vCPU runnable wait 234,050.816898 ms，日志 OOM/WARNING/BUG/Oops 0；与早先分负载五对中位数分别报告。

**2923 的缓存与输出条件补充（40cf9aeac6，未新增运行）**：原版先跑、split 后跑，两阶段使用同三块只读 workload disk、相同 cgroup 路径和各自新建的独立 writable overlay/build output；**未执行 cache flush**，第二阶段可复用前阶段读入的 guest page cache / executable pages，host cache residency 未测。原版产物留在第一组 overlay，未作为 split 的构建产物复用。其原版/后跑次序、213.99/103.54 s 三负载重叠、npm 未换函数仍快 51.186% 等条件与原有六项 wall time 一并保留。

### Case 3 实时控制环和通用负载并存

**应用结果概述**：packed AOT 的作用域臂相对同镜像 workloads 臂，配对 PostgreSQL TPS 中位比 **1.276766（+27.68%）**、控制环完成间隔 p99 比 **0.764823（−23.52%）**，执行 p99 比 1.195978（+19.60%）；Native 对应 TPS 1.061280、完成间隔 p99 0.905062（2780/2905，4147d24737）。source-export 的 Native 执行 p99 比 0.912700、TPS 1.047597，AOT 完成间隔 p99 比 0.614015、TPS 0.941760（2492/2508，ae28257fe7）。这些配对值与全部绝对值并列：packed 39 份 metrics、1 臂缺失；旧 ROS2 十对 19/20 到位（2153），2650 的 36 份导出均有 OOM 且 workloads 臂缺计时。历史整机组件超期 20/15,394（0.130%）与 PREEMPT_RT 20/18,555（0.108%）、Native 143/18,849（0.759%）分别来自单次非配对运行（1704/2009/1725，4c0229a235）；执行 p99/TPS、故障和缺失值一并列在下文，case 3 按现有数字收尾。 TTWU normal-mode3085另有两actual发布各1verified/0trusted，PG三窗60,946.603862/78,708.952529/84,943.903391TPS、nginx p99106.35/609.07/36.67ms；原3056trusted数值保留，current-waker作用域、warm0tx/固定顺序/shared state限界分别列出（4481c10fe6）。

计划的决定性数字：控制环的最坏和尾部延迟相对周期；通用负载的吞吐。

已有证据：ROS2 作用域 10 对（2153；ros2-scoped-20261123，10c8e95a68）：
- 19/20 次回到目标位置；
- 最大日志超限比（AOT/Native）1.662；
- PostgreSQL 吞吐代价 1.109；
- 每臂 receipt -1、`pipeline_bugs` 848——按 `restore-wait-20261123/case3/analysis.md` 的加载台账，这 848 是**失败函数台账行**（696 EPERM-only + 29 ENOENT-only + 123 两者跨副本 = 848，`failed-functions.csv`），归到 **52 个 EPERM + 7 个 ENOENT 加载对象（共 59 个对象）**，其中 517 条另有成功副本，所以不是 848 个不同问题；
  每臂发布/恢复 514/514，实际加载 681 trusted / 0 verified（metadata 的 verified=907 不是实际执行层）。
- 候选是同源 unroll4，不是另一种实时实现。

11-27 的 PREEMPT_RT 对照（2009，`will-20261127/preempt-rt.md`，4c0229a235）：官方 7.1.8 RT 构建上控制环超期 **20/18,555（0.108%）**、执行 p99 **190 µs**（Native 对照 874 µs）；Native 对照 143/18,849（0.759%）、Native 全局组件臂 20/15,394（0.130%）；load1 3.41 / 7.60 / 6.96。三次运行主机负载与内核都不同，记录自己写明只作参照，**不是配对**。

还缺：
- 共享和作用域的对比：**2152（全局共享臂）在 manager 启动前就撞上既有的 90 秒控制台无输出上限**，不是"跑得慢"（`restore-wait-20261123/case3/analysis.md` 第 33–35 行），且该记录写明**全局发布本身是一条"明确不同、未获得资格"的路线**，已准备的 cohort 改为复用 `collect_ros2` 的每镜像十对共享/作用域交替、40 个串行臂、计时期间无其他 guest；同一记录里诊断 2232 停在同一发布阶段——1 个 vCPU 的 RIP 在 `entry_call_scan_range`、3 个在 `default_idle`，无采样错误，**定位到静默的 native text 扫描**，但记录明说一次快照"不能证明死锁、不能定锁主、不能给出扫描总时长"；
- 完整的延迟分布；
- 作用域臂：本镜像上的 per-process 臂最初被 `ebpfos_ptview_bind` 发布故障阻塞（fe05ea8655）。11-29 该发布故障已修（2389/2390 把 `ptview_bind`、`mm_retain` 作为定义打进调用方，调用方只留一对 `down_write/up_write`），2391 执行到 Native `__rmqueue_pcplist+0x7eb` 仍摘除 poison 节点，见 §八 3。11-28 又试一次（2329/trial1795894854031481624，19:40:54→19:48:21 UTC，446.240 s，返回 1）仍是同一处：guest 在 `__rmqueue_pcplist+0x7eb` 经 `copy_table+0x4c` → `ebpfos_ptview_bind+0x1ea` → `ebpfos_rule_bind_view+0xac` 故障；3,841 行串口、1,021 个已加载定义、无完成或计时标记，loop publication 793,197,919 ns。**2435（带 head 摘除修复）也仍失败**：469.697 s 返回 1，panic 在 `__get_pfnblock_flags_mask+0x44`，栈为 RCU softirq 里排空一个被 RCU 释放的表页（`free_pcppages_bulk+0xe2` → `free_frozen_page_commit+0x1e3` → `__free_frozen_pages+0x1bd` → `tlb_remove_table_rcu+0x6f`），无计时（f6ce31f7bb）。**11-29 02:14 把这个故障定位到具体身份**：冻结 Native 的 `pgd_list` 在 `0xffffffff8201ee10`，故障时 R12 正是该地址、RBP = `0xffffffff8201ee08`（恰是排空所选 `list_last_entry` 节点减 8），`free_pcppages_bulk+0xc4/+0xc7/+0xe2` 依次取尾节点、减 8、调 `__get_pfnblock_flags_mask`——**所以那个非页描述符是 `pgd_list` 减 8，不是另一个 PCP head**；`pgd_alloc+0x155..0x16b` 把页描述符插入 `pgd_list`、`pgd_free+0x58..0x7c` 摘除并 poison 同一节点，`struct ptdesc.pt_list` 与 `struct page.pcp_list` 在偏移 8 处重叠。**这命名了被卷入的页目录成员关系，但不确立哪个页越过了所有权、是否漏了 PGD 析构、或最初的破坏性写入**（cca5c07be1）。**11-29 02:42 的 2453 重犯了同一故障**（666.812 s、返回 1、峰值 PSS 1,968,619,520 B 未超 8 GiB 参考；只尝试 `00-native-workloads` 一个臂、无一完成，514 个 linked loop entry / 686.529759 ms 发布后仍在 `__get_pfnblock_flags_mask+0x44`，两组保留的寄存器再次把 `pgd_list` 选为节点，被打断的上下文是 `default_idle+0x12`）。而**机器码层面查明了"只换 helper 文本"为何修不到**：`CONFIG_LTO_CLANG_FULL` 开着，Native `bpf_operations_visit_changes+0x48..0x6b` 直接构造数据槽地址、设 visitor size 8 并调 visitor 寄存器，**根本不调用 `ebpfos_ptview_pointer_change`——其旧函数体已被内联**，所以替换该 helper 的文本入口改不到这个调用者；相对地 `bpf_kernel_rule_link_create` 仍直接调 `bpf_operations_visit_changes` 符号，把该 visitor 作为同一组件的另一个根、并把 pointer_change 导入其中才补上这个已证明的 LTO 调用者缺口。数据页别名本身的发现仍在，但 2453 不确立其修正被执行（a59eb675f2）。按这个缺口做的修复已作为组件第八个根备好：`operation-text.c` 把同一 operation visitor 体作为第四个源单元交给既有 producer（选择循环、program 归属、错误传播都没变，provider importer 把 pointer helper 导入该根），**不重建 Native、不加第二条编译路径**；2470（在 7600fa3ac3 上）的八根/四源单元 dry-run 通过、producer 2462 于 02:46:43 排队，**11-29 04:33-04:38 已实际发出该闭包并跑了一次**（2487，40 臂只跑 1 臂）：发布仍 −EFAULT(−14)、1,020 次 trusted load、pipeline_bugs 150，把未改动的 task visitor 编进组件没有清掉 CPA 故障（17bbb3c8aa）；随后 2491 把 visitor 改成从 `component.entry/` 解析稳定源地址（`original_table_slot_reread=false`；**2491 返回 0、10.664 s**，operation visitor 65 条指令，0x4b8/0x4e8/0x500 调既有 BTF resolver、0x548 把解析出的源地址栈槽交给既有 pointer encoder，原 collector/link/task visitor/pointer helper 仍 120/290/25/24 条——**编译闭包事实，不是发布成功**），2492 的 scoped 40 臂 05:05 起陆续落盘、05:40:12 以返回 1 结束（3,150.096 s、peak PSS 2,516,856,832 B，8 GiB 内），只有 6 个臂完成、第七臂 `01-native-process` 在 host `pin_vcpus`/QMP 读时超时（264 B 串口八行、无应用或计时标记），其余 33 臂因单次基础设施异常退出整个作用域循环而未尝试（aa3de8fa08），**已完成的每个窗口都是 `publication.returncode=-2`、150 pipeline bugs、函数层 1,605 verified / 程序层 1,020 trusted / 0 verified、853 entry 与 53 表全 linked 与 restored、`timing_usable=false`**，即"发布/启动失败"已越过但**`timing_usable` 列为假**。**这是 2492 中断时的记录；2508 续接后的配对数字见下方 11-30 汇总**；2330/2331 是基础设施未完成（`verifications.json` 缺失），不算接受或拒绝（`ros2-qualify-native-r3-fault.md`，8fd6f48cfc）。
  同一记录还给出一条普查遗漏：现有每 CPU 的 PCP head perf 监视只在**所属 CPU** 上跑，看不到别的 CPU 写同一地址；记录里已有"CPU0 分配、CPU3 畸形 unlink、中间无送达的 free"。这是观察器修正，不是跨 CPU 写入者已被找到的证据。11-28 21:00 后又补了一串（2334/2336/2338/2341/2358/2360，`ros2-qualify-native-r3-fault.md`，2f3823bea6、a156ed86d2）：2358 在 555.262 s 后返回 1，串口 6,926 行仍是 `__rmqueue_pcplist+0x7eb`，八份 decision RAW 打开、八个 head seed 打印，但 unlink 探针注册数 0、无 free 探针、无 ready 标记，**观察器在分配器故障前没建立起种子覆盖**；2359 在保留输入上 0.707 s 返回 0，3,160 字节全解出 10 次 decision 分配、0 次 free、0 个 unlink 样本，记录明说"零样本是覆盖失败，不是畸形队列消失"。2360 还查出一条**读者遗漏**：原 2255 文本读者只在 `next` 为空或 `prev==LIST_POISON2` 时才算畸形 unlink，所以 `prev` 非 poison 或 self-next 的**第一次畸形摘除可能被漏掉**（a156ed86d2 已按 perf 读者同样的首节点判据改）。所以此前那些"早期畸形 unlink"的报告都可能少记一次；这不产生新的写入者证据，也不改变"没有跨 CPU 写入者已被找到"。11-29 00:05 的 2388（601.040 s，返回 1）把这条臂的阻塞推进到机制层：快照里两个用户任务睡在 `rwsem_down_write_slowpath`，栈中含 Native `down_write` / `ebpfos_ptview_bind`；记录的成因是调用方自取 `mmap_lock` 后又经外部 `.ksyms` 声明调进仍自取 `mmap_lock` 的冻结 Native bind，**同一非递归 rwsem 被递归获取**，分别发布根没关上这个边界（`ros2-qualify-native-r3-fault.md`，e33efb7787）。这是与快照一致的具体缺陷，**仍不是** PCP 写入者或修复成功的证据。2391（00:19:02，438.407 s，返回 1）已把修复后的组件闭包真正执行到故障点：故障栈里出现编译后的 `ptview_bind+0x2a6` 与编译后的 `rule_bind_view+0x154`（经 `task_rule_resolve+0x94`），**越过了先前的 Native 递归锁阻塞**，但分配仍在 Native `__rmqueue_pcplist+0x7eb` 摘除一个 poison 节点；1,020 条 JIT 定义、514 个 entry 的 loop 发布 528,352,011 ns，0 个完成臂、无最终 bootstrap 回执。记录自限：这是组件闭包被执行，**不等于**分配器修复，loop 发布窗口不是延迟/执行 p99/TPS 测量（`linked-scoped-run-2391/summary.json`，252709800f）。因此"作用域臂被发布故障阻塞"这一读法已过期：现在阻塞点是被执行的闭包里**仍未消除的 PCP 畸形摘除**。2393 的 0 个已交付畸形事件不等于故障点处没有——collector 停止时记录可能留在 guest perf ring；记录已把"读停下来的 ring 看未交付尾部"作为观测扩展（每个 mmap 地址及其 PID 随正常 perf 注册上报，故障触发停止时由同一 RSP 观测器经 Native BTF 走页表读 ring，保留完整 ring/head/tail/错误，不改 guest head/tail、不改分配器、不增加断点或计时），并明说"**实际读到的停止 ring 和缺失的故障样本仍需 KVM 证据，这是观测扩展，不是修复**"（`ros2-qualify-native-r3-fault.md`，555b9b5f5f）。**2403 已跑且这次 ring 读取失败**：547.150 s、返回 1，串口 4,327 行 / 312,351 B、0 完成标记，RIP 落在 `__get_pfnblock_flags_mask+0x44`（2 次）与 `default_idle+0x12`（1 次）；停下来的快照 CPU0 在串口输出、三个核空转；**按 PID 查 ring 走了 72 个进程 leader 也没找到被报 PID 78 的 owner，20 个 ring 全部在页表读取前失败，恢复 0 个 pending 字节**——记录明说这**不能区分 PID 空间错配与观测者已退出/已 unlink，也不指认更早的破坏者**，空产物上不做尾部分析。同次 reader 2409 解 785,672 B、0 丢失、42 分配、0 free、**refill before 与 after 各 1,534**（`ptview_refill_before` 与 `ptview_refill_after` 两个计数各为 1,534）、0 个已交付畸形 unlink。下一步记录写成"保留真实 task 身份、用显式命名的观测进程解析其 mm，而不是把缺失 PID 当空 ring 证据"（`stopped-rings-run-2403/summary.json`，a14af9b1bf、b68146c9e2）。**修复后的八根闭包 2467（11-29 03:25:29，返回 1，660.939 s，peak PSS 1,787,028,480 B，未超 8 GiB 参考）第一次拿到 bootstrap 回执**：八根全部 trusted 加载并 text 发布，返回 0、linked 8 / restored 0、发布与恢复错误 0、pipeline bug 0，ready 子进程与全局 holder 一直活到 guest 关机——**分配器故障在这一步之前没有出现**。随后 loop 加载 1,020 个 trusted 程序，**发布返回 −EFAULT(−14)、linked 0 / operations 0、pipeline_bugs 150**，无控制器、无负载启动，报告因此停在缺失的 `controller-manager.txt.gz`，本轮没有新的 deadline/执行/间隔/TPS 数。内核日志 297 行 / 16,604 B，无 BUG/Oops，一条 `__cpa_process_fault+0x503`（RIP+0x50c）经 `ebpfos_ptview_prepare+0x1c5` 的 CPA 告警，对非规范地址报 zero PTE；记录明说 PCP/PGD 分配器故障在这份日志里**缺席不等于消失**（预期负载没跑），下一步从保留输出与源码诊断这个发布地址缺陷，不重复同一臂（`callback-visitor-scoped-run-2467/summary.json`，dec7e96eff；2468 普通/站点独立）。

11-27 补充（`will-20261127/preempt-rt.md`，4c0229a235）：**PREEMPT_RT 对照已跑**（作业 2009，Debian 官方 7.1.8+deb13-rt）。超期 20/18,555（0.108%）对 Native 对照 143/18,849（0.759%）、Native 全局组件臂 20/15,394（0.130%）；执行 p99 189.99 / 873.79 / 258.29 µs；最坏完成间隔 130.785 ms（一次 129.9 ms 日志超限）、缺失尝试 4,074 / 2,981 / 88；pgbench 962.42 / 265.19 / 748.83 TPS。三次运行主机负载不同（load1 3.41 / 7.60 / 6.96，run-queue wait 1,685 / 13,386 / 1,674 ms），内核也不止抢占模型不同，故**不是可归因对照**。
11-29 的 sleeper 组件 cohort（2643 producer + 2650，`experiments/perf/realtime/scoped-sleeper-20261129/analysis.md`、`raw/realtime/20261129-verify-ros2-scopes-sleeper-expiry/scope-windows.csv`）：producer 2643 返回 0 / 14.603 s、峰值 PSS 876,554,240 B、提交前 23 GiB 可用；两个 text 根 `hrtimer_nanosleep`（135 条 BPF 指令）与 `do_nanosleep`（80 条）都含提议的 876 条 sleeper helper，根到 helper 的重定位 0x1d0、0xa0，helper 的 expiry-time `ktime_get` 重定位 0xa48，两个目标都 `text_target=true`；合并包 1026 条 entry，其余目标/程序/tier 计划字段与既有控制相同。

**2650 cohort：40 臂全试、36 臂导出**（scope-windows 里 36 行 `publication_rc=0`、`infrastructure_error` 空、`linked 852`/`linked_operations 52`/`trusted 1019`/`pipeline_findings 152`），两个提议根都 trusted 发布；**但 36 臂 kernel log 全有 OOM**——18 个 workloads 日志里 image-link 在计时开始前被杀，18 个 process 日志里 1,732 次 `stress-ng-vm` 被杀，2,424,275 B / 28,037 行日志零 WARNING/BUG/Oops/CPA 头。18 个 process manager 全返回 **137**，其余命令状态 0、位置 [1.0]；18 个 workloads 臂缺命令/计时/TPS 观测，只留 15 个 spawner 0 状态；**没有一行 `timing_usable` 为真**。

汇总（记录第 146–147 行，按臂中位、completion max 取组最大，不是合并分位数）：**2650 Native process（受 OOM 影响）9 臂、397/133,654 次执行超 1000 µs、执行 p99 231.698 µs、completion p99/max 3,213.426/14,336.779 µs、PG 吞吐 699.112896**；**2650 AOT process 9 臂、67/137,017、p99 175.294 µs、1,230.295/7,339.884 µs、695.418576**；2650 workloads 0/18 导出、全缺。对照行同表保留：1725 Native control 143/18,849、p99 873.789 µs、PG 265.190000；2009 Debian PREEMPT_RT 20/18,555、p99 189.990 µs、PG 962.421830。统计共 4,470 次缺失尝试、269,533 个观测到的 completion 间隔；主机 load1 峰 4.27–14.05、vCPU 可运行等待合计 1,646.355–42,362.839 ms，均未扣除或过滤。

**限界（照记录）**：stress 受害者减少了请求的干扰负载，所以 process 端更低的计时**不能确立 timer 改进**；manager 返回 137 的原因单靠这些 stress 受害者定不了；没有完整延迟分布与 workloads 计时。记录另标出一个 producer 缺陷（`--base-package` 调 `image.prepare` 时用了默认未打包传输、缺 Native-BTF 元数据），故 11-29 用 `20261129-verify-ros2-scopes-sleeper-packed` 重做 corrective cohort，原 2650 数据单独保留、不并入修正后的测量。**打包回归的具体量（记录第 150–160 行）**：2650 的 740 个实际控制对象合计 44,128,807 存储字节 / 159,354,752 解码字节（打包器 strip/coalesce/gzip 后），而新包把 **2,543,714,376** 字节未 strip 未压缩对象塞进未变的 4 GiB guest。corrective 用 `component/prepare.py --package-only` 复用已绑的两根对象、走与原控制相同的紧凑运行时打包与 `aot.vmlinux` 元数据路径：**740 个运行时对象 43,951,422 / 158,754,888 字节**（贴近控制），738 条未变源对象路径解码字节与控制相等，两根的可执行段与原绑定对象相等、无 timer 代码重建，527 个操作描述符归一对象名后与控制相等、1026 个 plan 行保留其余 target/program/tier 字段；2776 返回 0 / 25.323 s / 峰值 PSS 292,354,048 B、提交前 25 GiB 可用（纯打包，无源码或镜像编译）。2780 于 17:55:58 在 adeef425d4 起、VERIFY/kvm 8 GiB 参考 + 12 GiB 地址空间、提交前 26 GiB 可用，跑原 40 计划与未变 timer 代码。记录明说打包修复既不产生 guest 恢复证据、也不产生计时收益结论（`scoped-sleeper-20261129/analysis.md`、`packing-summary-2776.json`）。**2780 的 28 个完成臂（`continuation-checkpoint-2780.json`、analysis L205–262）**：28 个 guest 导出全部 rc 0、都有 controller 统计、`observed_joint_positions` 全 `[1.0]`；394,059 B / 7,103 行内核日志里 **0 OOM、0 killed-process、0 WARNING / BUG / Oops / CPA**；每个回执都复原 853 条 entry / 53 张表，发布与复原错误 0，外层仍是 −2 / 150 findings；状态上 **14 个 workloads 臂全部命令 0、14 个 process 臂保留 `controller-manager: 1` 而其余 0**。即 2650 的打包 OOM 已消失，但**原队列仍有 11 个未尝试臂加 1 个尝试未完成臂**（`07-aot-process`：21:00:44 输入、21:00:57 guest 命令、21:17:21 pinning，无指标/导出/串口；21:17Z 节点命中 DiskPressure，与该臂 pinning 同一时刻），**所以还没有结论性计时**。**22:55 的重启另记**：同一请求被再次调用（起 22:55:27、22:57:43 被 Killed；Workspace 约 22:55Z 重启，与该调用的启动同一时刻，故这不是对 17:55 队列的第二次实验），它在 28 个已完成目录的独占 `inputs.json` 写入上撞 `FileExistsError`、只用 10 行空观测重写 `scope-windows.csv`，未启动任何 guest；续跑将 `--resume-after-arm:07-aot-process`，复用 28 份指标、保留失败的第 29 槽、只跑其余 11 臂（自 `07-aot-workloads` 起）；其 host 干跑返回 0、40 个原计划除输出目的地外全等、14 个生成 shell 无解析失败；边界写明"只准备、只有 11 个未尝试臂可启动、不伪造任何缺失指标"（`continuation-preparation.json`，5740a516ca）。**续跑作业 2905 于 23:04:21 起**（`continuation-selection-2905.json`，efbca1c613）：提交前 27 GiB 可用、未变的打包 timer 组件与命令；**开跑前已恢复 29 行 CSV——28 个完成行与原始 worker-log 逐字段相同（全部 −2 / linked 853 / trusted 1,020）、第 29 行记 `retained_incomplete`**，第一条新输入记录属 `07-aot-workloads`；记录原文强调这是"保留前缀的真实恢复，不是再执行一遍"，**其余 11 臂与最终计时比较仍待出**。**第一个新臂（`07-aot-workloads`，23:11）已出数字**：仍是 `publication_rc -2`、150 findings、853-853 / 53 / trusted 1,020，`timing_usable false`、`observed_joint_positions` 空，但**这次采到了 13,847 个执行样本（median 65.201 µs、p99 503.259、max 7,127.303）与 TPS 476.859 / p99 406.92 ms**，两份日志 0 OOM——正是 2650 缺的那类 workload 计时；`controllers` 表为空、`command`/`controllers`/`position` 状态为 1、`state_rate_observer_returncode` 也是 1（相邻恢复臂 `06-aot-workloads` 状态全 0、observer 0），另有 13,694 个 inter-completion 样本（median 1,000.228 µs、p99 3,431.733、max 333,733.712）与 `max_logged_overrun_loop_ms` 754.485，该臂的计时与非零状态均保留。**第二个新臂 `07-native-process` 同一形态**：14,548 个执行样本（median 60.241、p99 537.211、max 7,251.835）、14,348 个 inter-completion、overrun 10.983、双日志 0 OOM，但状态是 `controller-manager 1` 加 `command`/`controllers`/`position` 全 1、observer rc 1（恢复的 `06-native-process` 只有 `controller-manager 1`、其余 0、observer 0）——即续跑这两臂都能采到样本，却都带着同一组非零命令状态与失败的 operator 侧 observer。**11-30 VERIFY 已移除计时筛选并发布原始行的重算结果**（ae28257fe7、4147d24737）。先前 DATA 对进行中 CSV 的 AOT/Native 超限比 9.518、送达间隔比 1.000、PG 成本比 1.108/1.208 保留为当时读数；最终 39 份 metrics 的共享/作用域配对及按臂中位数以下面的正式汇总为准。状态、findings、位置和缺失臂同时报告。

**历史 DATA 进行中读数（重算前，AOT/Native，区别于下表同镜像作用域/共享）**：以每个执行臂已有的 `execution_*`/`inter_completion_*`/`postgres_*` 列直接求值，20 对里 19 对两侧都齐（仅缺 cycle 7 的 AOT process），得 AOT/Native 最大日志超限比中位 **9.518**（0.012–853.5，19 对；2153 同法为 1.662）、状态送达间隔比中位 **1.000**（13 对）、PostgreSQL 成本比中位 **1.108**（workloads 10 对，AOT 中位 377.0 TPS 对 Native 449.6）、**1.208**（process 9 对，343.3 对 401.2）。这些是当时的 AOT/Native 比值；作用域/共享的方向按下表逐镜像报告。逐臂状态：14 个 workloads 臂全零；process 臂 0–6 仅 `controller-manager: 1`（收尾码）；cycle 7–9 的 10 个新臂另带 `command`/`controllers`/`position` 为 1 且 observer rc 1（自 07-aot-workloads 起），这些状态与计时各自保留。

**11-30 保留计时汇总（无新 guest）**：`timing_usable` 已由既有 reducer 删除，状态、findings、位置各自保留。source-export（2492 + 2508，ae28257fe7）40 行中 36 臂有导出，4 臂缺失；packed（2780 + 2905，4147d24737）40 行、39 份 metrics，缺 `07-aot-process`。下面每项都是同一镜像内每对 process/workloads 的比值再取中位，数值小于 1 表示作用域臂较低。

| cohort / 镜像 | 配对数 | 执行 p99 比 | 执行 max 比 | 完成间隔 p99 比 | 完成间隔 max 比 | TPS 比 |
|---|---:|---:|---:|---:|---:|---:|
| source-export / native | 8 | 0.912700 | 1.621073 | 1.023316 | 0.672688 | 1.047597 |
| source-export / aot | 9 | 1.103749 | 2.266645 | 0.614015 | 0.490165 | 0.941760 |
| packed / native | 10 | 1.168191 | 1.442312 | 0.905062 | 1.320262 | 1.061280 |
| packed / aot | 9 | 1.195978 | 1.046753 | 0.764823 | 2.841195 | 1.276766 |

**packed 的四组绝对值**（4147d24737，`packed-summary.json`）：misses/samples 求和，p99/TPS 为逐臂中位，max 为组内观测最大。

| 镜像 / 作用域 | 计时臂 | 超期/执行样本 | 执行 p99 µs | 完成间隔 p99/max µs | PG TPS |
|---|---:|---:|---:|---:|---:|
| native / workloads | 10 | 435/180873 | 479.796 | 2788.043/862140.490 | 449.612316 |
| native / process | 10 | 503/174302 | 480.716 | 2709.462/1461105.933 | 447.370303 |
| aot / workloads | 10 | 550/169913 | 473.295 | 3640.959/1205104.898 | 376.997576 |
| aot / process | 9 | 408/150880 | 514.141 | 2681.387/1740631.841 | 343.253434 |

source-export 的 Native 作用域臂执行 p99 低 8.73%、TPS 高 4.76%；AOT 执行 p99 高 10.37%、完成间隔 p99 低 38.60%、TPS 低 5.82%。packed 的 Native/AOT 完成间隔 p99 低 9.49%/23.52%、TPS 高 6.13%/27.68%，执行 p99 高 16.82%/19.60%。这些同主机配对数字与 1725、2009 的历史参照分别报告；2650 的 OOM 与全部缺失值均保留。case 3 按现有数字收尾。

### Case 4 运行中的应用按文件、按请求切换实现

**应用结果概述**：同一 nginx 的两类 URI 共存时，选中固定 GET 五对吞吐差中位 **+58,616.10 req/s（+296.601756%）**、p99 −1.000 ms，委派原服务的另一类 **+12,645.91 req/s**、p99 −0.070 ms（2303，93d11219ec）；五候选各 trusted 2、发布恢复 2/2、错误 0。其余结果同时保留：整 virtio-net 在线换上使选中 HTTP +4.357115%、p99 −4.608415%（2235，152d7924d0）；较早完整请求代价比 1.672/1.559，其他请求 0.902/0.953，994,872 响应 0 错；按文件 40 句柄/38 次比较 0 错；mballoc 五对 scan/TPS 收益为 −93.107 ms/−18.032753 TPS，候选较慢（2261/2262，693995ca44）。两个 PostgreSQL 组合在 2251 第 1 窗为 541.364003/553.063945 TPS，上游 ext4 五对为 −32.625 TPS（2259）；每项作用域、缺失和性能方向随下文记录保留，固定两类 URI 的共存结果只覆盖该负载。

计划的决定性数字：选中文件和请求上的收益；其他文件和请求上的代价；一次跑通所有切换。

已有证据：
- 按文件：40 个句柄快照、38 次字节比较、0 错（6297fca1af）。
- 按请求：994,872 个响应 0 错。选中请求的完整代价相对基线 1.672/1.559，其他请求 0.902/0.953；相对通用对照 1.101/1.004。8 个硬件观测窗口（两镜像各 4 个 phase）里选中命中 4 个、**其余 4 个不是"其他请求"而是空转 CPU**（`witness.csv` 八行：4 行 Native/AOT phase 2/4 的 `task_comm=nginx`、`hardware_hit=True`；4 行 phase 3/5 是 `swapper/2`（Native）、`swapper/1`、`swapper/0`（AOT），pid 0、`hardware_hit=False`）（request-http-20261123，e041b5c002 和 9a28f482af）。

11-27/28 补充（改写"收益为负"这个说法，但只到"共存"和"整驱动"两层，不完全推翻按请求的完整代价）：
- **上游 virtio-net 在线换上 2235**：同一 boot 内 11 个交替 30 s 窗口，五对互不重叠；选中 HTTP **p99 差中位 −0.482290 ms（−4.608415%）**、吞吐 **+4.357115%**，peer +2.289159%、Redis SET +2.573202%、GET +3.447500%；五对 p99 差 −0.981940 / −0.482290 / +5.479336 / −2.126755 / −0.086871（`upstream-live-20261128/analysis.md`，152d7924d0）。切换：11 次更新事务 0.032801–0.515651 ms，最大响应间隔 8.04–17.94 ms（冷发布 141.2 s 另计）。
- 上游 ext4 **2259**：五对 TPS 差 +234.03 / −32.63 / −99.99 / −3.30 / −35.62，中位 **−32.625 TPS**。
- 两个 PostgreSQL 组合同时跑（2251）：**第 1 窗**（三窗各 30 s）A 上游 541.364003 TPS / 142.917 ms、B 镜像 553.063945 / 132.297 ms；第 0 窗 A 510.761332 / B 454.195256，**第 2 窗 A 只留保留行（"at least 558.164972"）**、A/B 最终统计被截断、两个 pgbench 返回码都是 −2；记录自限：一个作用域演示、不是五对、不作单窗因果判定，B 也不是从 boot 起未处理——**不作因果判定**。
- **按请求的收益第一次为正（2303 / trial，`cohort-2303/analysis.md`，93d11219ec）**：同一 nginx 上固定 GET `/` 走内核、`other.dat` 交给原服务，五对交替，规则在 `case4-plan-20261128.md` 里**先写死**。选中类中位 +58,616.10 req/s（配对百分比中位 +296.601756%）、p99 中位 −1.000 ms；**其他类也涨** +12,645.91 req/s（p99 −0.070 ms，逐对 −0.070 / +1.330 / −0.240 / +0.100 / −0.480），两类都在受益。所以"按请求定制更贵"（2112–2118 的 1.672/1.559）在**同一 URI 的二分类负载**下被推翻，但记录限定这是"固定两类负载下的共存"，不是任意文件/任意请求的加速；记录原文把这一点定成 "coexistence under the fixed two-class load, not an independent acceleration of arbitrary files"；其他类那一侧每个连接都恒定委派，**记录没有把它的增益归给选择**（`cohort-2303/analysis.md`）。五候选 trusted 2 / verified 0，发布恢复 2/2、错误 0，回滚后字节 oracle 全对、PID 与 socket 归 0；内核队列里选中回复比 wrk 完成数多 15–16（测量边界上的未读回复），`fast_path_share>1` 不是分数。

还缺：
- 按请求（2112–2118）上仍然是"完整请求更贵"：1.672/1.559 对 0.902/0.953，这条没被 2235 推翻——2235 是整驱动在线换上，不是按请求定制。**2303 也不是同一件事**：它是同一 nginx 上"固定 GET 走内核、其他 URI 委派"的二分类共存，测的是共存增益，不是 2112–2118 那个"选中请求的完整代价"；两者要分开引。
- 按文件的运行是同一函数体，不说明收益。
- 都在 trusted 层（2235 也是 trusted）。

### Case 5 给不受信容器的 verified 内核视图

**应用结果概述**：verified 视图中的 nginx 为 **5,932.42 req/s**，gVisor 为 **637.83 req/s（相差 9.30 倍）**、Native 视图外为 **8,778.70 req/s**（1622/2008/1618，370426148f）；各臂单次运行，AOT 与 host 负载不同，该倍数是独立绝对观测之比。相同镜像的 1674 三臂里，视图内 nginx 5,084.03 req/s、PostgreSQL 453.55 TPS，相对 aot-out 分别 −10.9%/+3.8%，26/26 程序退出码相同（5dff35bfb0）。功能方面，timestamp 三臂只换修正体便由 rc 1 变 0（2368/2369/2423），clone_mnt 由可复制 rc 0 变 EINVAL/test rc 1（2945/2957）；两次修正视图均 1,368 verified/0 trusted、1,334 发布恢复、错误 0（8412396e79、45ea027319、65d7797dfe）。另有 gVisor/stock-VM/Native 多窗、13 个共享程序、20 项上游 source/test 记录（9/19项阶段保留）及 trusted clone_mnt 臂，数值见下文；3 个 CVE 当前为源码观察/未运行，未赋运行结论。 六个新 host 组件准备为四项各1entry、两项rc1/0entry，该准备阶段尚未新增 guest 比较（2989–2994，bbdc3d2cd7）。 此后idmapped_mounts两臂3005/3006均rc1/TAP0pass6fail，inside确为1,368verified/0trusted；该阶段3对程序比较/2对退出码不同（b2fd705959）。 此后BTF-name两臂3058/3059为rc1→0、2pass1fail→3pass0fail，改变行为的identifier执行trusted；inside为1,368verified/2trusted、1,335发布恢复、错误0。BTF发布点19行表为4对程序比较/3对退出码不同，其中2对verified改变体差异、1对trusted改变体差异（66e795c644）；随后完整上游mount程序使表扩至20行，该准备阶段尚无新pair（02b166e34b）；3065/3066正式两臂为rc1→0、1pass5fail→6pass0fail，clone_mnt实际verified、view1,368verified/0trusted/1,334发布恢复/errors0。当前5对比较/4对退出码不同：3对verified改变体程序覆盖2个unique函数（timestamp_truncate/clone_mnt），另1对为trusted BTF改变体（323f2ec422）。

计划的决定性数字：
- 每个漏洞在视图内的结果；
- 受信服务相对 native 的性能；
- 容器相对 gVisor 和 VM 的开销。

已有证据：
- 静态份额：路径上 2,218 个定义中 1,368 个 verified（61.7%）。
- phobos 上的三臂 2360–2362 功能完成（`view-20261123/analysis.md`）：2,048 MiB、四 vCPU、同一 ext4 数据盘，镜像 c642。选中 nginx 单 30 s 窗口 **51,709.47 / 50,690.56 / 42,350.73 req/s**（Native-out / AOT-out / 视图内），另加可信 peer 与 PostgreSQL；每臂一窗、带队列争用，**不是交替配对**。视图内发布并恢复 1,334 个入口、错误 0，但 **1,368 次加载全部走 trusted**，所以运行时没有 verified 语义，也不证明闭包。
- will 上的视图外臂 1463/1464 完成（cbb9a088a6），视图内 1459 OOM（ddecdcdb79）。
- 复现程序：dev_in_maps、set_layers_via_fds 已编译；3 个 CVE 复现程序"still to prepare"（11-29 补：钉住的内核 `copy_up.c:1152-1154` 已返回 `-EOVERFLOW`，见"还缺"一条）；mremap_vdso 是 SKIP。**11-24 起已运行**：1618（Native 视图外）与 1622（AOT verified 视图）各跑 13 个程序，1622 在这 13 个上都给出与 1618 相同的结果（13/13）（`reproducers-will-20261124/inside-outside-1622.csv`）——**这 13 个都不经过被替换的体，是程序行为相同，不是函数覆盖**；视图**能**改变答案的那个程序是下面 `tstamp`（`RESULT` cleared→kept）；2008 容器在 gVisor 下跑同一组（`gvisor-20261127/analysis.md`）。
- 2008 容器在 gVisor 下：不可信 nginx **637.83 req/s**，相对 Native 视图外 1618（8,778.70）为 **0.073**；同一容器在 verified 视图内 1622 是 5,932.42（0.676），即视图内是 gVisor 的 9.30 倍。可信 peer 在 gVisor 旁反而更快（18,021.86 req/s、755.28 TPS），因为容器同窗口内消耗的请求少得多。三次运行主机负载不同（1618 procs_running 9–10、2008 近空闲 1），**不作配对比**。
- gVisor 下用户态程序：与 Native 相同 **10 个**（dev_in_maps、splice_read、test_mremap_vdso、gup_longterm、mremap_dontunmap、mrelease_test、mlock-random-test、cow、file_stressor（两边都到 40 s 超时）、set_layers_via_fds；`gvisor-20261127/analysis.md:40`）；不同 3 个（mseal_test 0→4 "sealing not supported"、map_populate 0→1、madv_populate 1→4 skip）。
- 4,096 MiB 匹配三臂（job 1674 补齐，`analysis.md` §"All three arms"）：native-out 7,274.26 req/s / PG 486.05 TPS；同镜像视图外 aot-out 5,704.78 / 436.79；视图内 aot-census-view 5,084.03 / 453.55（**1,368 verified、0 trusted**）。**视图本身的代价**是同一 AOT 镜像内 aot-out → 视图内：nginx **−10.9%**（p99 +0.9%）、PostgreSQL **+3.8%**（p99 −1.1%），两服务方向相反。相对 native：视图内 nginx 69.9%、PG 93.3%。26/26 个程序在三臂中退出码完全相同。注意这与 gvisor 记录里 1622 的 5,932.42 是同配置的另一次启动（1622 也是 aot-census-view），两数不合并。
- 7.1.8 后的文件位置回归（2306/2307，`post718-20261128/analysis.md`）：同一上游 selftest 在冻结 AOT 镜像上视图外、视图内各跑一次，**两处都 FAIL**——shared_write 文件大小 98,836 / 116,828 B、shared_read 最终偏移 165,200 / 205,348 B（期望 262,144），TAP 0 pass / 2 fail；视图内实际加载 1,368 verified。所以"verified 视图"不修复缺失的 POSIX 序列化。

- **11-28 23:08 起有了一个"只在视图内外不同"的程序（`tstamp/analysis.md`，8412396e79）**：`timestamp_truncate`（fs/inode.c，row 1284，object-0_3286.o）被 55a0c9100064（"vfs: preserve subsecond timestamps at filesystem time limits"，补丁头自记 2026-11-01、索引为 2026-11-05 合并）改过；**冻结树是 `v7.1.8-1113-gc6426300d`，比标签晚 1,113 个提交却仍是修前体**——`presence.csv` 记它 55a0c910 的两条新增行 0/2、删除行 0/1，所以这里不能按"合并日期晚于标签"来推，要看树上有没有那段代码（`tstamp/analysis.md` 11-29 修订）；冻结体在秒数被 clamp 时总清 `tv_nsec`，修好的体只在 clamp 改变了秒数时清。同一程序在容器 cgroup 内各跑一次：**视图外 2368 报 `max_nsec=0`、`min_nsec=0`、`RESULT=cleared`、rc 1；视图内 2369 报两者都 `123456789`、`RESULT=kept`、rc 0**；两侧 `s_time_max/s_time_min` 与 `mid_nsec`（粒度 1 ns）相同，唯一变化的输入就是发布的那个函数体（视图内 receipt 显示 `timestamp_truncate` 作为自己的 entry 从 `tstamp-timestamp_truncate.o.gz` 载入、`load_error` 0、verified、BTF 106547，1,368 verified / 0 trusted / 1,334 条发布并恢复、错误 0）。**11-29 01:25 起了第三臂作对照（2423，`aot-census-view-frozen`）**：同一组件路径、同一视图，但发布的是镜像**自己的冻结体**（`tstamp/timestamp_truncate.frozen.c` 逐字取自 `kernel/fs/inode.c`，拼接单元与树内文件**去掉注释后逐 token 相同**（新一版把"语句级相同"收紧成这个说法：`diff` 读 7 插入 / 0 删除），**文本上有三处不同、都不在代码**：拼接放在定义上方的五行注释，以及接缝两端各一个空行；producer 2420，CC/LD/AR 0；两臂各 13 份步骤日志、覆盖 frontend/lower/codegen/object arguments/package/source-invariant facts/bound codegen 七类，逐份以 `returncode` 0 结尾，receipt 同为 0——2366 是固定体臂、2420 是冻结体臂（cb831d163e 把这两条与"七步"对齐）；冻结体文件 29 行、每行都是树自己的原文）；它报 `max_nsec=0`、`min_nsec=0`、`RESULT=cleared`、rc 1，**与完全不发布的 2368 一模一样**，两个 inside 臂的机制与 receipt 完全相同（verified、BTF 106547、1,368 verified / 0 trusted / 1,334 发布恢复、错误 0）——**所以"文本是唯一变化输入"现在是三臂对照的直接结论**；**程序的退出码就是判定**（0 kept / 1 cleared / 2 na / 3 error，本组只出现 0 与 1，`na` 与 `error` 未出现）；`body-compare.csv` 把这点落到机器码：冻结体组件与保留视图已发布的对象**逐字节相同（各 280 B）**，修好的组件 264 B、其中 106 B 不同，差别正是"clamp 后的秒数比两个文件系统上限"与"比原值"这两段比较（45ea027319、2ccebedf47）。`verify_fixed_body.py` 再把修好体对着 `55a0c9100064` 的补丁本身核（不是对着转述）：补丁加的行都在、删的行都不在——修好体 2 加 / 1 删 / 0 缺 / 0 残留 / 0 上下文丢失全过，冻结体 2 缺 / 1 残留而失败，**所以这个检查能区分而不是永远同意**（`body-verify.csv`，2ffcd69229）。三臂也都按 coordinator 01:50 的规则做了：每个 guest 前跑 `view.py --dry-run`、过了才提交，`arms.csv` 逐臂写明相对上一臂改了什么（2368 无发布；2369 加 1,368 行视图并把 `timestamp_truncate` 换成 v7.1.8 后的体；2423 同视图同 receipt，只换拼接的定义）——事后复核每个 prepare 都 `syntax: passed` 且新建 `preparation/`、不复用已完成臂的（74bc81dcd5）。**记录自限**：这证明"这一个被替换的定义到达容器内的 `utimensat` 并改变了答案"，**不证明**每个被调用的函数都是 verified（1,334 bound 行对 1,368 请求名，其余被调用者是 native），也不证明冻结镜像其余部分正确。两侧完整性 rc 全 0、视图内 dmesg 0 条 WARNING/BUG/Oops；服务值是绝对观测（aot-out 10,573.31 rps / PG 743.380384 TPS，视图内 9,661.85 / 776.244244），**不是配对吞吐比较**；11-29 修订各列排序：vCPU 等待 27.96（视图内）对 172.46（aot-out）、217.57（冻结文本臂），两个等得最久的臂同时是 nginx p99 最高的两个（冻结文本臂 217.57 ms wait / 12.18 ms p99；aot-out 172.46 / 34.99），但 nginx rps 上这两臂一低一高，其余列也不再一致；冻结文本臂**并非**在所有服务列上都居中（nginx rps、peer rps、PG TPS 最低，PG 记录的 latency_ms、load1 最高），视图两臂彼此每一列都不同、冻结臂却复现 aot-out 的 `cleared`——**这些单臂服务列没有分离 body 效应与 run-to-run 主机变化**，故不归因于视图。而**历史 26 路径索引没有提供能见证这个 timestamp 差异的上游自带测试**：401 个 v7.1.8 后索引修复中，63 个触及 1622 发布的函数名，**这 63 条的 presence.csv 给出抽样行标签（`214897acc8c2` 为 deletion-applied，见下），不是完整补丁普查**，只有 2 个带 `tools/testing/selftests/` 程序，且都是 `set_layers_via_fds.c`——`ca62fc8c6b18`（上游 Linux 提交）那个上游测试确实在这里失败，但它需要的体（`ovl_fill_super`/`ovl_get_upper`/`ovl_get_layers`）在普查里没有行（`all-paths.csv` 0 命中、1,368 个发布名里 0 个），`aaed66fadba2` 的子测试内外已经相等（视图发布的文本相同）（fb3d69ffa5）。11-29 源审又改了 63 条里"修复是否已在镜像里"的读法：按当时抽样的补丁新增行判断是 **45 条样本新增行未匹配、18 条至少匹配部分样本**；45 条里 43 条 `absent`、两条是纯删除（`214897acc8c2` 删除已生效 `deletion-applied`、`077ab8985ee2` 被删文本仍在 `deletion-absent`），18 条里 17 条 `partial`、`a522dd871024` 是 `base-absent`（`presence.csv` 逐条可复算：43/17/1/1/1）——它虽加满 2 行，其 `Fixes:` 基提交 `669bb5af15d4` 本身是 63 条之一、镜像只保留其 1/4，冻结的 `fs/dcache.c` 里根本没有 `inode_notify_dead`，**行匹配只是因为该修复恢复了基提交改动前的旧文本**，**这些 63 条标签按抽样 probe 解释；`214897acc8c2` 的删除样本生效，不推广为完整补丁普查结论**（0c975d6569）。**11-29 源审再改一处**（`tstamp/analysis.md`，36791c6bde）：带补丁自述内嵌复现的已发布名字不是三个而是 **五个**——三个是 race 或需 knob 才可观测（528b383dc35d `__detach_mounts` 需 CAP_SYS_ADMIN、其 sibling 8189ab688f5a 是同一 race 的 refwalk 半、7eb84d54fac5 需 `/sys/kernel/debug/mnt_get_count_delay_ms` 且 `CONFIG_DEBUG_FS` 未开），另两个不是 race：**01cbebb42070**（`__detach_mounts` 与 `cleanup_mnt` 的变更依赖新 `mnt_cover`/`mnt_covers` 字段/helper；`clone_mnt` 是 hunk 上下文名，原记录另查 `knullfs`/`mnt_stuck_children`，补丁给十二行 shell 脚本建 tmpfs+ext4+loop 再 rmdir；冻结树 `fs/mount.h:100` 仍是 `mnt_stuck_children`、`cleanup_mnt` 走它 `fs/namespace.c:1306`、`fs/` 下无 `knullfs`/`mnt_cover`，`presence.csv` 记 absent 0/12、2/11）与 **1ab8904ae61b**（`clone_mnt`，补丁三行、末行由 EINVAL 变 0；`clone_mnt` 只拷 `mnt->mnt.mnt_flags`、`mnt_t_flags` 在 `kernel/fs/namespace.c` 无处写，`presence.csv` 记 absent 0/1、0/0；但跑过的臂发布的是 55a0c9100064 的 `timestamp_truncate` 体，不是这条）。**11-29 再补一处**（`tstamp/analysis.md`，0c0b5ff8e9）：历史 26 路径索引的 401 条并入时间在 v7.1.8 之后的修复里，63 条碰到 1622 发布的名字，其中**只有 2 条带 selftest**，且都改**树里已有**的 `set_layers_via_fds.c`（aaed66fadba2 改其中一个用例、ca62fc8c6b18 是该系列 18/20，17/20 才改写 `/tmp` mountinfo 期望），两者都不新增该文件；aaed66fadba2 另加 501 行 `idmapped_mounts.c`（6 个子测试），需 idmapped overlay 挂载。**五个内嵌复现都不是 selftest、也没进树**；而 `ca62fc8c6b18` 有一个上游测试**真在冻结镜像上失败**（`set_layers_via_fds:set_override_creds_nomknod`，`guest-results-mm-1618.csv`，5/7 通过），其失败所需体在 `ovl_fill_super`/`ovl_get_upper`/`ovl_get_layers`，而普查 `all-paths.csv` 对这三个名字**零行**（覆盖 1,368 个已发布名字、共 2,424 行）。

**11-30 发布源码索引范围（541f3dec16、04e1e17e65）**：`experiments/case5-verified-view/tstamp/analysis.md`。上面 401 commits / 63 条 published-name 命中来自历史 **26 个请求路径**；publication 1622 的 1,368 个 verified 名称实际来自 **315 个不同源文件**。现有 upstream-index 的默认输入改为这 315 个文件，显式记录 cutoff 与 listing cache 日期；host dry-run 为 functions **1,368** / source_files **315** / guest **false** / build **false**，单路径 override 为 source_files **1**。本条没有新增 guest、修复差异或运行结果；timestamp 与 clone_mnt 的已测差异保持原数字。

`presence.csv` 只抽取长度至少 **24** 字符、每文件/每侧最长至多 **4** 行，排除 brace-only/include/comment continuation；**63 条里 22 条漏取了新增行**。43 absent / 17 partial / 2 deletion-only / 1 base-absent（展开为 43/17/1/1/1）是这份样本的标签。匹配与缺失计数保留为逐样本观察，整个 315 源文件集合的修复完整性和新增功能差异仍需各自证据。

**11-30 扩展索引的阶段记录与测试表（4a8625f3e5）**：`experiments/case5-verified-view/tstamp/analysis.md`、`experiments/case5-verified-view/upstream-tests.csv`。2970 因 patch 下载 timeout 返回 **1**，保留 **315 listings / 500 patches**；2975 改用已认证 API 后返回 **0**，得到 **1,297 single-parent commits / 139 个 published-name hunk contexts**，另有 **159 merges**，共 **1,456 listing entries**。2980 因大 merge patch 的 HTTP **422** 返回 **1**，保留 **1,416 patch files**；解析缓存得到 **13,239 distinct member commits / 183 contexts**，**40** 个 listing merges 尚无生成 patch。2981 分页 parent comparison 仍在进行，已观测一个 merge 的 diff **38,480,387 B** 与 comparison **9,815 members**，此记录未给 terminal rc。这些不同阶段的 cache/context 数量保持各自分母，未建立完整 post-v7.1.8 修复集合，也未证明某个上下文名的函数体被改动。

**扩展索引与六个准备的后续记录（32314d8456）**：2981 最终 rc **1**，ff7c73fca793 patch request 非零；当时保留 **2,854 patches / 30 comparison pages**。同一 API 请求随后 rc **0**、**3,265 B**，2987 复用该 cache 接续；中间扫描为 **18,614 member commits / 185 published hunk-context candidates**、**3 inline C / 4 shell** program matches，均是中间 inventory。六个 source proposals 的既有 producer CLI host dry-run 通过，分别排为 **2989/2990/2991/2992/2993/2994**，六版本共请求 **7 entry bodies**；2991 有两个根。提交前可用 **24 GiB**、每请求 memory reference **4 GiB**。此发布点六项 receipt、prepare rc/entry count 均待返回，guest exit-code 单元格未改；仍是 **2** 个已测 changed-component pairs、**2** 个差异，没有把排队当成验证或运行结果。

**六个组件准备回执与索引终局（bbdc3d2cd7）**：上述排队阶段之后，四项 rc 0、每项 preparation.json 含 1 entry 且 bound package 存在；两项 rc 1、0 entries，各自原输入与 raw 都保留：

| 准备 job | 函数 / 版本 | rc | entries | 已发布的准备结果 |
|---|---|---:|---:|---|
| 2989 | __detach_mounts / 528b383dc35d | 0 | 1 | packaged |
| 2990 | step_into_slowpath / 8189ab688f5a | 0 | 1 | packaged |
| 2991 | __legitimize_mnt、mntput_no_expire / 7eb84d54fac5 | 1 | 0 | 20 frontend error diagnostics，冻结 mnt_pcp 缺 mnt_gets/mnt_puts |
| 2992 | __detach_mounts / 01cbebb42070 | 1 | 0 | projection 未产出 new/namespace.c，FileNotFoundError 在 compiler 之前 |
| 2993 | ovl_create_real / 077ab8985ee2 | 0 | 1 | packaged |
| 2994 | ovl_permission / 21b9aa3b8025 | 0 | 1 | packaged |

这些是 host 准备结果，没有 runtime tier/test verdict，guest 比较仍 **2 对/2 差异**。2987 最终 rc **1**、patch request aca39607c173 非零，留下 **4,619 patches/71 comparison pages**；最终 index 仍为较早的 **1,297 records**。中间 patch、member、context、listing 的数量继续按各自阶段和分母保留。

**VIEW partial index 与接续任务（3014/3028，31279acf89）**：3014在8fd2b30d187f的patch API request返回 **1**；persisted partial index为 **6,086 records**、其中 **161** 有published-function hunk contexts。该发布点cache为 **6,169 patches/118 comparison pages**。同一请求随后rc **0**、**6,744 B**；3028复用同一 **315-source** inventory/output目录、cutoff **2026-11-30T23:59:59Z** 接续，trial **1796052947000882312**、laneVIEW/heavy、memory reference **4 GiB**，receipt当时pending。

保留cache的只读scan为 **21,830 member commits/186 hunk-context candidates**。宽泛shell pattern另匹配 **20a6a9ec19e5、75f4197f1e11、ba985ce08471、c206cdfee6c0、eb644ed5c6d9** 五条；各条patch message里的mount/umount/unshare option lines、shell-prompt lines、numbered command lines均 **0/0/0**，尚未建立额外supplied test program。以上partial index、patch cache、member/context数量按各自阶段和分母保留，不称完整post-v7.1.8修复集。九项测试表仍 **3 measured pairs/2 exit-code differences**；这次source记录新增 **0 guest runs/0 component builds/0 runtime outcomes**。

**VIEW3028终局与request工具诊断（1abee121d8）**：3028在e761a88cedeb的patch API请求返回 **1**；cache **6,599 patches/125 comparison pages**，persisted index仍为 **6,086 records/161 published hunk contexts**。同一请求单独重试返回 **0/58,650 B**，与后续retry实现的host诊断分开记。

现有upstream-index对transient HTTP **429/500/502/503/504** 及transport failure采用至多 **4 requests**、**1/2/4s** 延迟；其他HTTP路径保持，含 **422** merge-member fallback。并行patch按submission order收集，每个失败保留，成功请求继续进入persisted index；只要有失败仍返回nonzero，已有index记录继续作为输入。这是现有工具行为的发布记录，未改变runtime/verifier。

**5** 个focused host诊断场景通过：503后success、502用尽重试、422不retry、transport timeout后success，以及parallel collection含 **1 failure/3 retained records（包含1条prior record）**。生产CLI dry-run为 **1,368 functions/315 source files**。这次新增 **0 guest runs/0 runtime verdicts**，测试表仍 **3 measured changed-component pairs/2 exit-code differences**；没有把host场景、请求成功或partial index当作新增运行功能结果。

**315-source inventory完成记录与selftest归因（3032，489ad4565f）**：job rc **0**，全部 **315** 个published source files有dated listing cache；直接listing为 **1,456 unique commits = 1,297 single-parent + 159 merges**。全部1,297个直接single-parent出现在index，missing **0**；merge-member展开为 **22,947 unique records**，cache **7,286 patch files/145 comparison pages**。这表示该请求和范围的inventory步骤完成，不等于全Linux修复集、每个member完整函数体变化或运行结果完成；早期失败/partial计数各自保留。

其中 **1,705** 个indexed members修改published source file、**186** 个hunk heading含published function名，heading不证明该body变化。inline-C detector仍是相同 **3** 个已有候选。**10** 个提交同时修改published source与selftest文件（共 **20 distinct selftest paths**），生产改动归因如下；路径交集不自动成为published-body test pair：

| Commit | Production change attribution | Established published-body test pairs |
|---|---|---:|
| 08471914d6bb | alloc_mnt_ns; setup_net | 0 |
| ec274bb4665c | __bpf_prog_free; bpf_timed_may_goto_save/restore | 0 |
| 695e1408eb90 | ____dev_forward_skb（早期hunk-context命名；实际改变体__dev_forward_skb2） | 0 |
| bed1986a1932 | bpf_prog_ksym_set_name | 0 |
| 9cfc28c9a8e6 | bpf_jit_supports_large_stack; bpf_prog_stack_limit | 0 |
| 7f0f66c069ae | bpf_jit_supports_callx | 0 |
| 4532e525b286 | EXPORT_SYMBOL_GPL declarations | 0 |
| 8d75c338f0bc | NUMA/schedstats configuration handlers | 0 |
| b54aa0edf059 | per-CPU global declarations | 0 |
| c0e091f30f0d | bpf_sys_bpf_proto; bpf_kallsyms_lookup_name_proto | 0 |

本inventory未建立额外supplied program pair。既有九行表仍 **3 measured changed-component pairs/2 different exit-code pairs/6 rows without measured pair**；这些行的source-layout/configuration/prerequisite/context-only观察分别保留，不能把其准备或源码状态叫作已执行的比较。本次新增 **0 guest runs/0 component builds/0 runtime outcomes**。

**Functional source-file batch（66eb8c789c、b318ac66de，16:30）**：范围扩到十个source/selftest交集中的实际changed functions，含原1,368-name publication外的函数。测试表由原 **9行扩至19行**，旧runtime数据保持；**7** 个production-only translation-unit inputs选择 **9 roots/5 commits**，沿用保留upstream hunks及basename path headers。已有producer CLI host dry-run **7/7 rc0**，producer requests **3039–3045** 排队。该发布点prepare rc/entries及inside tier/publication仍待真实产物，不能把dry-run当作构建、加载或函数执行。

| Upstream commit | 实际函数或source类别 | Producer jobs | 已发布状态 |
|---|---|---|---|
| 08471914d6bb | alloc_mnt_ns;setup_net | 3039;3040 | preparation_queued |
| ec274bb4665c | __bpf_prog_free;bpf_timed_may_goto_save;bpf_timed_may_goto_restore | 3041 | preparation_queued |
| 695e1408eb90 | ____dev_forward_skb（早期hunk-context命名；实际改变体__dev_forward_skb2） | 3042 | preparation_queued |
| bed1986a1932 | bpf_prog_ksym_set_name;btf_name_valid_identifier | 3043;3044 | preparation_queued |
| 7f0f66c069ae | bpf_jit_supports_callx | 3045 | preparation_queued |
| 9cfc28c9a8e6 | bpf_jit_supports_large_stack;bpf_prog_stack_limit | 无producer请求 | verifier_budget_change |
| 4532e525b286 | exports | 无producer请求 | source_exports |
| 8d75c338f0bc | set_numabalancing_state;sysctl_numa_balancing;setup_schedstats;sysctl_schedstats | 无producer请求 | test_configuration_only |
| b54aa0edf059 | global/prototype declarations | 无producer请求 | source_declarations |
| c0e091f30f0d | global/prototype declarations | 无producer请求 | source_declarations |

另外五行保持实际类型：4532e525b286是core.c exports移除，8d75c338f0bc的selftest改动是配置，b54aa0edf059是per-CPU declarations/header，c0e091f30f0d是helper-prototype data；exports/global/prototype行未提供相应published source中的changed body；配置行未提供可执行selftest。9cfc28c9a8e6的stack-limit policy按当前“不提高verifier预算”的invariant单列，未改kernel/image/verifier设置。当前 **19行仍仅3 measured pairs/2 exit-code differences**；本次准备新增 **0 guest runs/0 runtime pairs**，原9行的准备失败、source prerequisites和三对全部数字仍保留。

4a8625f3e5 发布时，测试表共 **9 项** source/test/configuration 记录，当时只有下面 **2 对**是完成的 changed-component 比较，**2 对均有功能差异**；它们的两次 inside publication 均为 **1,368 verified / 0 trusted**。该阶段没有新增 guest；2957 与 2369 的服务窗口仍是各自独立观测。后续3005/3006结果见下，当前为3对比较/2对退出码不同。

| 上游条目 / 程序 | 保留结果或源码前提 |
|---|---|
| `55a0c9100064` / `tstamp_test` | 2368 outside rc 1 → 2369 inside rc 0；timestamp_truncate，changed-component pair 已完成 |
| `1ab8904ae61b` / `unbindable_copy` | 2945 outside rc 0 → 2957 inside rc 1 / errno 22；clone_mnt verified pair 已完成；2946 trusted 结果另列 |
| `01cbebb42070` / `loop_cycle` | 2916/2917/2918 的 loop setup 各 rc 3；新 mount-cover 字段/helper 属源码前提，clone_mnt 是 enclosing hunk context，实际相关改动含 cleanup_mnt |
| `528b383dc35d` / `unlink_race` | 上游观察使用 image delay patch；本条运行结果未测 |
| `8189ab688f5a` / `refwalk_race` | 上游观察使用 image delay patch；本条运行结果未测 |
| `7eb84d54fac5` / `mnt_get_count` | CONFIG_DEBUG_FS 未启用；本条运行结果未测 |
| `077ab8985ee2` / `casefold_copy_up` | CONFIG_UNICODE 未启用；本条运行结果未测 |
| `15da1e4978dd` / `memory_min_reclaim` | CONFIG_LRU_GEN 未启用；published mem_cgroup_calculate_protection 是 enclosing context，新增 helper/changed shrink_one 尚无本地运行结果 |
| `21b9aa3b8025` / `idmapped_mounts` | 同 merge series 有 idmapped_mounts.c（1ec284f38b9f）；冻结 ovl_fs_type 只有 FS_USERNS_MOUNT、无 FS_ALLOW_IDMAP；后续3005/3006 rc1/1、TAP0/6各一次，inside实际verified；单个permission body未提供idmapped支持（b2fd705959） |

完整服务/host 数字保留在 upstream-tests.csv。原 layer-FD 程序在 1618 outside / 1622 inside 为 **rc 1/1**，用的是冻结定义，未作为新的 permission-body 比较。hunk context 用于定位候选，源码前提和未执行结果分别保留。

**idmapped overlayfs 的内外程序比较（3003/3005/3006，b2fd705959）**：3003 对未改动上游 1ec284f38b9f 的程序构建/ELF rc **0/0**，binary **58,944 B**，两臂 host prepare 均通过。4 vCPU/4,096 MiB；outside/inside 的 runner receipts 均 **0**，程序 rc 却均 **1**，TAP 各 **0 pass/6 fail**：5项 ovl_idmap −1、userns项 mount_setattr EINVAL，未到后续 ownership assertions。冻结 overlay 缺 FS_ALLOW_IDMAP，单个 ovl_permission 修正没有提供该支持。

| Arm/job | nginx req/s / p99 ms | Peer req/s / p99 ms | PostgreSQL TPS / p99 ms | load1 max | vCPU wait ms / span s / samples |
|---|---:|---:|---:|---:|---:|
| outside3005 | 7811.73 / 28.55 | 8107.64 / 29.60 | 379.441766 / 178.982 | 5.39 | 32527.828389 / 31.071777996 / 28 |
| inside3006 | 7363.65 / 126.32 | 9097.24 / 88.19 | 483.819885 / 233.858 | 16.04 | 21024.244337 / 30.614568459 / 26 |

inside 的 ovl_permission 实际 **tier/execution_tier=verified、verified_error0、target-binding error0、published/restored true**；view为 **1,368verified/0trusted/0native、1,334发布恢复、publication/restoration errors0、refused0/pipeline_bugs0**。两臂 launch/container overlay/root/server/files/publication rc及HTTP error counters均 **0**。独立窗口与host变化一起保留，不由服务差值作因果归因。九项source/test表当前有 **3** 对 changed-component 程序比较、**2** 对退出码不同；timestamp、clone_mnt与这条 **1/1** 结果并列。

**11-30 mount 函数版本比较（2916–2918、2942、2945–2946，6241e2659a、8f95973907）**：`experiments/case5-verified-view/mount/analysis.md`、`results.csv`。冻结 c642、四 vCPU / 4,096 MiB。2916–2918 三臂的 clone_mnt 均为冻结体；2917 的 fixed 指 timestamp_truncate，三者不是 mount 修复比较。2942 编译 1 个 clone_mnt 组件、rc 0，2945/2946 各运行一次。

| Job / arm | unbindable rc | loop rc | nginx req/s / p99 ms | peer req/s / p99 ms | PG TPS / p99 ms | host load1 / runnable wait ms |
|---|---:|---:|---:|---:|---:|---:|
| 2916 / native-out | 0 | 3 | 15613.23 / 7.65 | 16047.45 / 7.93 | 865.530706 / 76.469 | 3.12 / 17.0394 |
| 2917 / aot-census-view-fixed | 0 | 3 | 9719.53 / 25.64 | 11648.36 / 20.65 | 771.923344 / 92.203 | 7.45 / 17.36655 |
| 2918 / aot-census-view-frozen | 0 | 3 | 9793.79 / 9.45 | 11805.25 / 9.36 | 784.934304 / 81.253 | 4.09 / 15.60021 |
| 2945 / clone-mnt-aot-out | 0 | 未跑 | 6507.42 / 271.93 | 7475.22 / 284.91 | 404.260535 / 222.982 | 6.18 / 43364.261504 |
| 2946 / clone-mnt-aot-view | 1 | 未跑 | 9148.68 / 10.32 | 12216.27 / 8.49 | 833.602842 / 78.278 | 6.23 / 17.44955 |

2945 视图外报告 bindable、mount rc 0 / errno 0；2946 换体视图内报告 refused、mount rc −1 / errno 22（EINVAL），测试用 exit 1 表示观察到修正行为：复制 mount 保留 T_UNBINDABLE。**该新 clone_mnt 实际以 trusted 加载**，`verified_error=-13`（R1 scalar，预期 percpu pointer）、load_error 0；整个 view 为 **1,367 verified / 1 trusted / 0 native、1,334 发布恢复、错误 0**。早期 2917/2918 则为 1,368 verified / 0 trusted。arena-based compat 提供隔离，这条 trusted 功能结果不提供 verifier-strict 证明；verifier 规则和预算均未改。

2945/2946 的 launch、overlay/root/server/file 检查与数据库完整性 rc 全 0，HTTP 连接/读/写/超时/响应错误均 0；这五个服务窗口各自单跑，2945 的 runnable wait 为 43,364.261504 ms / 32.091648585 s，2946 为 17.44955 ms / 30.568506082 s，性能数与功能差异分别报告。2916–2918 的 loop_cycle 都是 setup-failed no-device / rc 3；源码保留 CONFIG_BLK_DEV_LOOP=y、MIN_COUNT=8，runner 在子 mount namespace 的新 tmpfs 写 readiness，而父 namespace 在另一 mount 等同名路径，设备释放结果未测。这是准备观测，原始三行与日志保留。

**11-30 clone_mnt 调用边界的 host 观察（29ad1c2a16，无新 guest）**：2942 保留产物中，原发布对象 / 新编组件为 **952/2,040 B（119/255 个八字节 instruction slots）**；原对象直接调 alloc_vfsmnt，新组件内联分配路径。changed/original 的 root IR 在 source.bc 和 extracted/35.bc 都是 **205/201 行**、alloc_vfsmnt 调用 **1/1**、pcpu_alloc_noprof **0/0**；lowered.bc 为 **399/391 行**、两类调用变为 **0/0、1/1**。未改源码的 host preparation 同样保留并内联 alloc_vfsmnt/setup_mnt/free_vfsmnt 的 internal fastcc 定义，说明调用边界差异并非只由 mount-flag 赋值产生。该未改源码产物尚未交 guest verifier；这些 host 数字本身不证明改回调用边界便能通过验证；该次观察对应的运行结果为原五行与 2946 的 verifier −13、1,367 verified / 1 trusted，后续 2957 的实际 verified 结果见下；verifier 和预算未改。

**11-30 clone_mnt 导入已有 callee 后的 verified 执行（2955 / 2957，278782586e、65d7797dfe；case 5 汇总 aaa5a97638）**：继续使用同一 C 替换定义，经已有 producer 的 --import-callee 导入冻结镜像的 alloc_vfsmnt/setup_mnt/free_vfsmnt。2955 rc 0、产出 1 entry，section **896 B / 112 个八字节 slots**；三个 callee 各 1 个直接调用 relocation、pcpu_alloc_noprof 为 0，view package 仍为 1,368 行。host dry-run 在 guest 提交前通过。

2957 为四 vCPU / 4,096 MiB KVM，job rc 0；unbindable_copy 报 refused、mount rc −1 / errno 22、test rc 1（表示修正行为）。此前 2945 视图外为 bindable、mount rc 0 / errno 0、test rc 0，该外部臂未重跑。2957 的实际 publication.json 中 clone_mnt 为 **tier=verified / execution_tier=verified、load_error=0、verified_error=0**；receipt **1,368 verified / 0 trusted / 0 native、1,334 发布恢复、错误 0**。2946 的 trusted / verifier −13 运行仍单独保留；它与新臂的区别是 source import 边界。

2957 服务观测：nginx **8969.37 req/s / p99 36.73 ms**，peer **11570.98 / 31.07 ms**，PostgreSQL **729.038963 TPS / p99 91.764 ms**；host load1 max **3.33**、四 vCPU runnable wait **16.15636 ms / 30.061074893 s、27 samples**。HTTP 连接/读/写/超时/响应错误均 0，launch、overlay/root/server/file、publication、数据库完整性全 rc 0。独立服务窗口未分离函数版本的性能效应；此次确立该组件的 verified 功能执行。镜像、内核、verifier 语义/预算及 runtime checks 均未改；loop 准备问题和三项 source-only 漏洞观察仍分别报告。

8f95973907 另记录三项 source/configuration 观察：copy-up 的 uid/gid 映射检查、splice buffer flags 初始化，以及 COW 强制写跟随的限制均已存在；EXT4_FS_SECURITY / TMPFS_XATTR 未启用。该记录运行的漏洞程序 **0 个、runtime positive control 0 个**，源代码观察不替代三个 CVE 的运行比较。

- 还缺：3 个 CVE 复现程序的结果。**11-29 核到的不只是"未准备"，还有一条结构原因**（`census1802-analysis.md`）：1804 上找不到 case 5 的 guest runner，也没有 0386/FUSE 复现程序；在钉住的内核上 `fs/overlayfs/copy_up.c:1152-1154` 已经对未映射的 uid/gid 返回 `-EOVERFLOW`，**所以计划里"native 会出错"的预期在这个内核上不能假定**，而换一个易受攻击的内核又违反单内核规则——记录据此写明这不是"等着跑"而是"要先决定用哪个内核或用哪个正对照"。（gVisor/VM 对照已有：`gvisor-vm-20261124`（048ec1cdf0），1540–1590，数字见下节更正。）

**覆盖范围的硬限制**（`view-20261123/analysis.md` 第 33–38 行）：六个候选案例的 14 条"函数→案例"记录里，只有 **`ovl_mmap` 一条**落在 1,368 个 verified 名字集合内，所以**没有哪个候选案例的每个列出函数都被这次部分发布覆盖**。记录明写这是"具体的覆盖率限制，不是阻断利用的结论"——13/13 结果一致说的是**程序退出码/行为**一致，不是被替换的函数都在视图内。

选测试的一步也有结论（`view-selection-20261128/analysis.md`，a3c5358a9b）：`publication-1622.csv` 把 1,368 个 verified 与保留定义接上（1,334 已绑定、34 未绑定），但**memfd_pos 那一对不构成正面例子**——它没有执行到被替换的那个 memfd 函数。记录只完成了 fs/overlayfs 的候选扫描（v7.1.8 之后的补丁，按上下文名筛），并写明"hunk 上下文名只是搜索候选、不是证明"、尚未选定测试。所以**选测试这一步**当时既没有"视图内修好某个已知缺陷"的正面数字，也还没有"换掉的函数确实被执行"的证据；**11-28 23:08 的 `tstamp` 补齐了前一半**：同一程序在视图外 `RESULT=cleared`（rc 1）、发布镜像我自己的冻结体时回到 `cleared`、只在发布修好体时为 `kept`（rc 0），三臂对照说明被换的函数**确实被执行**，且视图改变了它的答案（见上条与 §四 行 20）。

---

## 三、RQ1–RQ7

| RQ | 状态 | 依据与缺口 |
|---|---|---|
| RQ1 自动化与覆盖 | 部分 | 六个数已发布，但 01/02 来自 7538567c23；LTP 214、kselftest 125 一致；执行计数下界 996（phobos），并入最终镜像四个计数臂后 **1,286 个不同入口，其中 1,165 个属于镜像的 31,692 个定义（3.68%，分母 31,691 个从 boot 运行的）**（b6d4eaf4eb，`retirement-20261125.md:209-210`） |
| RQ2 换成不同实现 | 部分 | virtio、ext4 全包换上并回滚，Native/AOT 各 10 对；差别不可归因；策略：**W2 Agent Workspaces 的 Overlay 替换（五对）已跑完**（中位 +5.768835522 s，8e8b6431d1），**W3 Bazel action 已跑完**（+395.42 ms / +10.45%，14f169a4f8），W1 的 1,293 个根：`port` 那版只编出 655 / 619 producer_error / 19 source_missing，而**全量确认 1799 在 1,293 个原始根里把 1,248 编成 Source、45 个 source_missing、0 producer_error**（361.28 s、26 个 C 前端全 0；同一群体此前是 1021/18/254，现在多 227 个编成、254 行前端错误全关；45 个缺失根留在 `missing.csv`、不被旧 body 顶替；仍未跑成运行期切换）；系统调用：namei select_portal 未开始；case 4 P1 mballoc 十格终局 incomplete（693995ca44）；第 21 项首轮 14 个版本 824 行中 43 行产出、781 行 producer 失败（7508b77419、b448d997d9），此后**在线换上有结果**：2317 的 12 个记录 11 个（91.67%）至少一个 text entry 上线，2324 的 79 个提交 34 个（43.04%）至少 1 个上线、31 个干净加载；另 virtio 整驱动 2235 p99 −4.61% |
| RQ3 组合 | 完成（功能） | M10 16 个阶段；ext4 两个 cgroup 2385/2400；case 4。都是 trusted 层；2400 写明没有证明 peer 零执行 |
| RQ4 保证 | 部分 | 第 8 项完成（混用 0）；退役缺口 2472 只靠实验侧 holder 绕开（见矛盾 6）；重复启动 Native 6 次 2 过 4 败，AOT **8 次 4 过 4 败**（1417 是第 8 次，关账后到 8；早先的"AOT 7 次 3 过"是 1417 关账前的数），失败原因是 guest OOM 或 HTTP 连续性；释放代码派发观测为 0：**Native 六次关账 646 次回调、AOT 八次关账 867 次回调（77 次写相关）**；765 是 AOT 七次时的数（1416），1417 才是第 8 次 |
| RQ5 安全准入 | 部分 | 函数级份额 66–70%（下界）；整组件：ext4 Native 106/842（12.6%）、AOT 99/842（11.8%）、virtio 21/101（20.8%）；分层替换 1338（virtio **Native mixed-tier，21 verified / 80 trusted**，2534a0b29c）、1386（ext4 Native，72c1a60eab）、1720（ext4 AOT 99/743，c83292f1b4）通过；28 个合法改动 12 接受 / 11 拒 / 5 open（9 个 stock 拒绝 + 2 个源协议发现）；**103 对里只有 1 个观测到"拒→过"**（pair 60 `__check_buffer_access`，`correspondence=FILE_UNCHANGED`，按观测到的裁决差记、不算检出；11-29 前三次重放时两端都拒 66、两端都过 17、剩 19 对未定；**到第七次重放（component-frontend / sysfs-runner）为 69 双拒 / 17 双过 / 1 拒→过 / 13 输入不可得 / 2 加载基础设施 / 1 加载基础设施→不完整，`fully_decided` 85、`verdict_pairs` 87**，见第 12 项与 §七）；**AOT virtio 分层已有 21/80 的 tier 请求、未跑 guest** |
| RQ6 代价 | 部分 | 共享主机真实应用表已有；安静主机 120 臂**已跑**（105 读/15 排除，三臂同轮次，`quiet-host-20261124` 3fc22b9429：nginx aot/sto 0.6275、PostgreSQL 0.5049、Redis SET/GET 见报告）；逐调用代价缺 |
| RQ7 用途 | 部分 | case 1、4 有数（4 的收益为负），case 2 五个任务时间中位差为负的完整组（78289b0587），case 3 有 PREEMPT_RT 对照（4c0229a235），case 5 有 gVisor 容器臂 0.073、verified 视图 0.676、**视图内外一个程序真正不同（tstamp cleared→kept；发布自身体时回到 cleared）**、VM 对照（048ec1cdf0）与 7.1.8 后回归（内外都 FAIL），3 个 CVE 仍缺；第 25 项对照表 8 行（84e75b2d48），只有 sched_ext 有历史计时 |

---

## 四、A1–A7、B1–B3 与 todo 1–26

| 项 | 状态 | 一句话 |
|---|---|---|
| A1 退役回归 | 部分 | 每次启动约 100 次回调，派发到已释放代码 0 次；靠 holder 保活，冻结释放路径的缺口没有修；**不替换组件的十次对照全过**（a21368e553），带组件启动的 14 次关账里 8 次整体失败（AOT 1417 关账后 AOT 8 次 4 过、Native 6 次 2 过），所以失败来自已发布图集的内存压力而非取件本身 |
| A2 verified 层 | 部分 | virtio 分层替换通过 **21 verified / 80 trusted**（`virtio-native-tiered-1338` 第 12 行；101 个入口程序里 21 个 verified，记录原文 "entry-program share is 21/101=20.79%"，不是独立源函数数）、ext4 Native 分层 **106 verified / 736 trusted**（`ext4-native-tiered-1386` 第 12 行；842 个 entry 里 106 个 verified）；**AOT 分层 ext4 1720 通过**（99 verified / 743 trusted，800/800，c83292f1b4），**virtio 的 Native mixed-tier 分层 1338 已通过**（21 verified / 80 trusted 由内核确认，96 个 entry / 6 张表发布并恢复、错误 0/0，`upstream-packages-20261124/analysis.md`）；virtio **AOT** 分层没跑——两次 census 在 101 个程序上一致（21 verified / 78 rejected / 2 infrastructure，`virtio-net-aot`、`virtio-net-native` 的 `diagnostics.json`），已备好 21/80 的 tier 请求（`virtio-net-native-tiered/tier-requests.json`）但没有 guest 收据；ext4 **Native** 层 106 verified / 405 rejected / **331 open**（todo 11-26 AOT1331 条），AOT 全包 99 / 375 rejected / 353 incomplete / 15 infra、368 open |
| A3 原版基线 | 部分 | 1395 首看 40 臂、四负载各 10 臂（与 AOT verifier 重放 1331 重叠到 16:26:32，记录明写"不是 quiet-host cohort"；load1 峰值 4.23–14.8，四个 vCPU 累计运行队列等待 35.63338–4,574.94544 ms；40 臂全 return 0、0 OOM/BUG/Oops、nginx 错误计数 0） |
| A4 安静主机 | 完成（有排除） | 120 臂，105 读、15 排除并逐条记录等待；三臂同轮次（`quiet-host-20261124`，3fc22b9429），主机并非独占 |
| A5 第 23 项策略和系统调用 | 部分 | **W2 Agent Workspaces 的 Overlay 替换（2211，五对）**与 **W3 Bazel action（2228，十对）**各跑完（8e8b6431d1、14f169a4f8）；**系统调用部分已跑**：`lookup_fast` 的 HIDE 版按 cgroup 发布，database 作用域 ENOENT、build 作用域看到文件（1727，b3d3da35ad；item 19 对 provider 版仍 open，68 待定）；W1 pdirops 只有编译侧 1799 的结果（1,248 Source / 45 source_missing / 0 producer_error），运行期切换仍没跑成 |
| A6 高频切换 | 完成 | 切换臂 Native 816,749 / AOT 656,769 个完整操作，混用 0（有限窗口、插桩）；固定版本臂 774,870 / 630,265；未完成选中工作 96（Native）/ 118（AOT） |
| A7 case 决定性数字 | 部分 | case 3 有 PREEMPT_RT 对照（4c0229a235）；case 5 有 gVisor 容器臂 0.073（370426148f）、will 上 4,096 MiB 三臂（1674: nginx 视图内为 native 的 69.9%、视图本身 −10.9%）、**视图内外的 tstamp 程序（`RESULT` cleared→kept，8412396e79；再发布镜像自身体时回到 cleared，45ea027319）**、VM 对照（048ec1cdf0）与 7.1.8 后回归（内外都 FAIL，bc5b2614b7）；3 个 CVE 仍缺（原因见 §二 case 5 的"还缺"：钉住的内核对未映射 uid/gid 已返回 `-EOVERFLOW`）；**历史 26 路径索引的 63 条命中已发布名，presence 样本标签分别报告，22 条漏取新增行（04e1e17e65）**（0c975d6569、04b53f1a9d）；case 3 作用域臂 11-29 已执行到 Native `__rmqueue_pcplist+0x7eb`（2391，438.407 s，返回 1，故障栈含编译后 `ptview_bind`/`rule_bind_view`，该次 0 个完成臂；**最新的 2508 已到 36/40 个完成臂，但每臂 `publication_rc=-2`、150 findings、`timing_usable=false`**），11-30 已按所有保留计时发布 Native 8 对 / AOT 9 对（ae28257fe7），见 case 3 的汇总 |
| B1 真实更新流 | 部分 | 清单完成 26 个上游步骤（73c50b33a3）；**2317 在线跑通**：12 个记录中 11 个至少一个 text entry 上线（91.67%）、4 个全部产出上线（33.33%），19 trusted / 0 verified；逐步策略系统调用中位 0.169 ms；**2324 固定版本流**：79 个提交 34（43.04%）至少 1 个上线、32（40.51%）全部上线，100 次更新逐次最大间隔 10.935/26.446/51.933 ms（f79647c6ac、b5d78b99c3）；**具名故障修复后重跑 2354 是回退：同一 12 记录 2/12、0/12，见 §一 164**（b105d63eae）；**11-29 的链**：2496 把 12 版重组成跑完（0 生产失败、入口数逐条不低于 2317 基线），2489 的整体 guest 在预加载期 OOM（controller 137、5 个 staged 记录不是 5 个应用），修好的清单交 2503 再跑——**2503 guest 内 OOM 杀掉 Python（166,412 KiB）、0 次策略更新、返回 1**，所以本日仍没有一次完成的在线流（0/12 应用完成） |
| B2 对照表 | 部分 | 8 行，case 5 一行待数据 |
| B3 执行计数 | 部分 | 996 下界（2303）+ 最终镜像四臂，并集 1,286 个不同入口、其中 **1,165 个落在 31,692 个定义内**（3.68% of 31,691 running） |
| 1 | 部分 | 见审稿项 1 |
| 2 | 完成 | e01ae929b6 |
| 3 | 完成（功能）/部分（代价） | 见 case 1 |
| 4 | 部分 | 见 case 2 |
| 5 | 部分 | 见 case 3 |
| 6 | 部分（按请求的完整代价为负；共存 2303 与整驱动 2235 为正） | 见 case 4：按请求 1.672/1.559；2303 两类共存 +58,616.10 / +12,645.91 req/s；virtio 2235 p99 −4.61% |
| 7 | 部分 | 计数为下界 |
| 8 | 完成 | efaa31d86b，加 1372/1374 |
| 9 | 完成（单次、共享主机） | 59bd8d1644 |
| 10 | 部分 | F 和全体数量 unknown |
| 11 | 完成，结论为负 | 8e06b96e1e |
| 12 | 完成（静态） | 6a5e88c459 |
| 13 | 暂停 | 论文改动暂停 |
| 14 | 工具完成，义务 open | 上游包 0 discharged/80 open |
| 15 | 部分 | 整 ext4/virtio 上游版本、M10、case 2 五个版本都已跑（2353/2354）；按文件作用域的 ext4 mballoc 策略已跑完（**2261 五对完成、十臂 scan/pgbench/客户端/worker 返回码全 0**，五次配对 scan 中位 −93.107 ms / TPS −18.032753、配对相对 −4.676934% / −2.391107%，693995ca44；记录里 incomplete 的是**更早那批 idle-stop 运行**，不与这五对合并；更早的单启动 1611/1613 见 df4a689910）——但那是**文件系统分配策略**，不是路径查找系统调用；**namei 的 select_portal 系统调用部分仍没跑**（见第 23 项与 §八 1）；缺的是"safety.tex 写每个版本满足哪几条"这段文字 |
| 16–18 | 暂停 | 论文 |
| 19 | 收尾（大量 open；记录写明结论的边界） | 41ddf9dc73：唯一闭合的 fixed-line 对照零 note 变化，**102 对 open 既不能确立 Linux 无 bug、也不能确立检查器能抓到它们修掉的缺陷**；仍是前提发现，不是上游功能 bug |
| 20 | 部分 | 视图外 1618、视图内 1622（4,096 MiB）与匹配三臂 1674 都完成；gVisor 容器臂 2008 = 0.073（370426148f）、VM 对照 1540–1590（048ec1cdf0）、7.1.8 后回归 2306/2307 内外都 FAIL（bc5b2614b7）；3 个 CVE 仍缺（结构原因：钉住内核已 `-EOVERFLOW`，见 §二）；历史 26 路径索引的 63 条 presence **抽样行标签**（43 absent / 17 partial / 2 deletion-only（`214897acc8c2` 已删、`077ab8985ee2` 未删）/ 1 base-absent（a522dd871024，其 `Fixes:` 基线 669bb5af15d4 本身只到 1/4），0c975d6569、04b53f1a9d）；视图内 1622 的 1,368 个加载在 phobos 2362 上是全 trusted |
| 21 | 部分 | 清单 26 步（73c50b33a3）；2317 同一 boot 内 12 个记录 11 个 entry 上线（91.67%）；11-28 固定版本流 2324：79 个提交 / 103 个函数、81 个固定 30 s 窗口；79 条 selection 全返回 0（`stream-steps.csv`；loader 侧 32 个 0、29 个 1、18 个无包）——**不是 80 次**，先前写的 80 是把 8f4a16200785 计入的旧口径，34 个（43.04%）至少 1 个 entry 上线、32 个（40.51%）全部上线、31 个（39.24%）全部加载无失败，不相交划分 31+1+2+26+1+18=79；**44 trusted / 0 verified 跨 35 个 staged 版本，最终累积图 41 个不同目标——记录明说这是"选中 entry 的观测，不是完整补丁应用率，也不是 103 个函数的安全判定"**；100 次更新逐次最大间隔 10.935/26.446/51.933 ms（f79647c6ac、b5d78b99c3）；PostgreSQL 1,115,984 事务 / 0 失败，网络 8,000 键 / 0 不符；逐步策略系统调用 0.064501–14.338387 ms、中位 0.195825 ms（`8f4a16200785` 载入但 table-only、linked/restored text entry 0，不计入上线） |
| 22 | 部分 | stock 1395 首看 40 臂、四负载各 10 臂（309f2d6670）；quiet-host 120 臂三臂同轮次（3fc22b9429） |
| 23 | 部分 | **W2 Agent Workspaces（2211）五对**跑完：eBPFOS-Overlay 差 +10.003348127 / −10.346316036 / +10.579012439 / −6.068234969 / +5.768835522 s，中位 **+5.768835522 s**，按 340d3d9433 的预写规则候选侧更慢，记录注明每对首臂都更慢；十 build/ELF 0、view/lower 完整性通过、同 guest 同 `0::/agent-build`、候选五次 trusted 2 / 发布恢复 2/2 / errors 0；**W3 Bazel action（2228）十对** 20 臂完成、180 样本 / 360 个 action，配对相对 **+10.4500506 %**（中位 +395.4216465 ms），按 4de8524dd2 候选侧更慢（8e8b6431d1、14f169a4f8）；系统调用部分已跑（1727：`lookup_fast` HIDE 版作用域内 ENOENT、作用域外可见，b3d3da35ad）；W1 pdirops 未跑 |
| 24 | 部分 | AOT 分层 ext4 1720 通过（c83292f1b4）：99 verified / 743 trusted、800/800 换上恢复；virtio AOT 分层未跑 |
| 25 | 部分 | 8 行对照表（84e75b2d48）：只有 sched_ext 有历史计时，两份各自独立、且镜像早于冻结 c642 的 cohort——attach 中位 75.9354655 / 73.6069185 ms（从 fork 到观测到 enabled，**含 loader、验证与 JIT**）、detach 50.0091865 / 38.032566 ms；记录明写拿它除以已加载图后的 0.0327 ms 准备期更新系统调用**不构成切换加速**。**will 的保留配置里 `FUNCTION_TRACER`、`LIVEPATCH`、`SCHED_CLASS_EXT` 都没启用**（只有 `HAVE_LIVEPATCH` 不等于开启），所以 livepatch/kpatch/sched_ext 这几行是文档与历史计时，不是本底座上的运行；namei_ext 的历史内核对象 `621aff8d1b`（**源树对象、不是本仓库提交**）也已不可得（`mechanism-comparison-20261124/analysis.md`） |
| 26 | 完成（有排除） | 120 臂、读 105、排除 15（3fc22b9429）；nginx Native/stock 0.7803、AOT/stock 0.6275 |

---

## 五、矛盾与过期结果

1. **旧内核的数被当作最终数。** numbers.tex 的 01-minimal（69.9%、live 20,117）和 02-network（70.0%、live 24,327）来自内核 7538567c23，比 c642 早 101 个提交，注释却写 "Final values"。受影响的有：摘要的"66.2% 到 70.0%"，eval.tex 拒绝类别表的 Network 列，final-image-footprint 的 01/02 体积。
2. **ext4 总分析已更新（本条已解决）。** cb7107b457 开头写 "This item remains open"、只列 2335–2349 的失败；VERIFY 在 6fd0a49166 改写开头，现为 "Complete functional publication/rollback and two-cgroup runs have since passed: Native2381/2384 and2385, AOT2394 and2400"，并把 2472 的 stored-callback 退役缺口单列成仍 open 的 release-path 性质，与 2381/2394 的干净发布并存。仍成立的部分：读者若只读 2335–2349 的失败表而下拉，会与开头相反，故保留此条作核对项。
3. **case 1 汇总混用了旧镜像（本条已解决）。** summary.md 原写 7/7 次启动来自 "rung 04-isolation, 2026-11-17"，并说 cap_mmap_addr 在 14 次绑定启动中都是 verified 层。a7f67f6ddc 在其后加了一句把两者分开：那 14 次是 2026-11-17 的启动、verified 层；最终 c642 镜像上 Wine 臂的 bound body 是 trusted 层（每份 receipt 1 trusted / 0 verified）。final-20261122 仍是每臂 7 次启动、trusted 层，与 eval.tex 的最终镜像口径一致。
4. **真实修复有两套数（已解释，两套都能复算）。** 同一 168 个变体：普查 1942（final-isolation-20261122/entries.csv）是 22 verified/66 拒绝/69 基础设施/11 未完成；batched-review-1135 是 20/62/62/24。差异是**归档级别**不同，不是两个人群：1135 只重放被选中的147行（handoff 第32行明确:16个原基础设施行在147选择之外、仍留原状），再与21个原始观察合并，21+147=168，与普查168行同一集合。重放本身仍多无直接判定：46行基础设施错误（其中40行缺符号）、24行未完成（batch3六例/batch5三例OOM使exporter返回137而launch receipt为0）。四项净变动 verified22→20(-2)、rejected66→62(-4)、infra69→62(-7)、incomplete11→24(+13)，两边合计均168。故 numbers.tex 的22/66/69/11=普查（每版本位一行、一次判定），20/62/62/24=重放合并后（部分行的归档被更新观察取代）。论文用前者无误；方法处宜补一句：重放只改归档级别、不新增变体，两套数同一人群。
5. **A–F 两套数，以及 C、D 为何总成对（已解释）。** census-option-reliance-20261122/analysis.md 的表是统计级日志，很多记 0/unknown；04-log15 是逐条 verbose（log level 15）记录，给出 A 306 等，两者口径不同，用 04-log15。C 与 D 在入口级（1,484）与程序级（1,529）完全相同不是巧合：**冻结 verifier 在同一个 KOperation 站点连续发这两条**——verifier.c:14773–14778 里 `if (string.call)` 才发 C，紧接着无条件发 D；而 `native_seq_string_kop` 末尾把 `operation->fault = exceptions || called; operation->call = called;`，即能走到这个站点的 string KOp 必有 fault，故 D ⊇ C。04-log15/combinations.csv 的 22 行、2,098 条里 C 无 D 与 D 无 C 各 0 行，实测与此一致：C+D 778、B+C+D 364、A+B+C+D 121，没有只含其一者。所以在本样本里两者不可区分，是同一处发出的一对记录。现状：draft/sections 里目前只泛称 "verifier options"（eval.tex:86），没有任何按 A–F 分列的计数表，306/1529 这类数还没进论文；故此条当前是写作时的注意事项：一旦把 A–F 写成六个独立选项并各给计数，C 与 D 会同数，必须说明二者同点发出，或合并为一条。
6. **"修复"的说法不准确（正文已改，标题残留）。** evaluation.md 原写"退役缺口修复首次启动 Native 1303、AOT 1306 通过"；callback-release-20261124/analysis.md（1e91dc0e71）明确说冻结释放路径的缺口仍在，2494/2498 的成功 "do not repair that gap"。现在的做法是实验侧 opt-in holder，把 842 个程序保活到 guest 退出，内存一直占着。a7f67f6ddc 已把 RQ4 状态改成"零次跳进已释放代码，靠持有者保留旧版本"，RQ2 正文也改成同一说法；**但"退役缺口修复"这几个字仍在三处**：`docs/evaluation.md:25`（RQ4 行）、`docs/evaluation.md:47`（RQ2 行）、`docs/paper-1201/rq.md:18`（RQ4 行），且 RQ4 原写"13 次重复启动 8 次整轮失败"时没有并列 `retirement-20261125.md` 的十次不替换组件对照（10/10 通过、0 条 guest OOM，a21368e553）——所以"8 次失败"应读成"带已发布图集的启动失败"，不是取件机制本身。RQ4 行现已补上该对照，并改记为"14 次关账启动 8 败（AOT 8 次 4 过、Native 6 次 2 过）"。
   另：`retirement-20261125.md` 的 stored-address holder 臂（1721）把保留量从 842 减到 381 个程序、释放 461 个、slab 803,076→608,964 KiB（**189.6 MiB**，记录写"about 194 MiB"是单位笔误），但**仍以同一个 cc1 OOM 失败**，所以减少保留量没消除构建环 OOM。
7. **RQ3 的"还缺"写成"—"（本条已解决）。** 2400 原文写明 "No peer instruction-body hit is claimed"，没有穷尽地证明 peer 零执行；两组合都是 trusted、不计时。§三 RQ3 行与 §七 RQ3 行现在都带这句，状态写成"完成（功能）"而不是"完成"。2235 同向：peer 是同一全局驱动版本下的第二个被观测接口，所以"peer 零执行"本来就不成立。
8. **"match native Linux" 的 native 是自己的 Native 构建。** LTP/kselftest 比的是带补丁的 Native 和 AOT，不是原版 Linux，eval.tex Setup 也只写了一台共享主机。will 上的新运行（stock、第 8 项、退役、第 24 项）在另一台主机上，和 phobos 上的表混用时，主机不同这一点没有在论文里说明。差别不只是"另一台"：`docs/design/changes.md:190` 记 **phobos-vt 的计时跑在裸金属 KVM（有 NVMe 盘），will 是一台磁盘慢的 QEMU VM**；两边 CPU 都是 AMD EPYC 7R12 / 16 个可见 CPU（phobos 侧见 `perf/2026-11-02-rung1/README.md`、will 侧见 `case5-verified-view/gvisor-vm-20261124/analysis.md:48`）。eval.tex Setup 的"one AMD EPYC 7R12 host shared with other work"把这两类主机合成一句，所以混表时读者无法知道哪张表出自裸金属、哪张出自嵌套 VM。
9. **摘要说"a switch takes effect at one instant"。** 这里有两个**不同量**必须分开（`virtio-ten-pairs-20261123/analysis.md`）：发布时 link-create 系统调用的墙钟中位 **17,765.3215 ms 对 52.595 ms**，记录明写它**包含 entry 准备与 Native 栈扫描**、不是全 CPU 停顿；link-close 是 0.006 / 0.007 ms，切换全程 HTTP 最大完成间隔 237.8863 / 219.3717 ms（含预热、冷准备、实时窗口与回滚）；第 8 项观察到进行中的操作跨更新保持旧版本。后者和"每个逻辑操作只在一个版本下运行"一致，但"一瞬间"需要说清楚**是哪个量**：策略更新系统调用中位 0.032686 ms / 最大 0.036433（Native virtio）、0.036842 / 0.038954（AOT virtio；两臂都出自 component-within-boot-20261123，记录明写这是"图已加载后的用户态观测墙钟"，既非全 CPU 停顿也非冷发布，mechanism-comparison-20261124 也只把它当参照），0.044866 / 0.059486（ext4 AOT 2471）；ext4 整组件 2259 的十次更新 0.054031–0.871327 ms；2317 的十二次逐步策略调用 0.062191–3.647284 ms、中位 0.169314。**没有一个是"约 0.04–0.23 ms"这样一个统一区间**——早先那行把不同来源的不同量并成了一个数，已改。冷发布（17.8 s / 52.6 ms / 几百到上千秒的括号）不在这个范围里。
10. **摘要的主张缺证据（11-27/28 后部分补齐）。**
    - "from file systems and drivers to policies and system calls"：策略有四条跑到计时——W2 Agent Workspaces 的 Overlay 替换（2211，五对，中位 +5.768835522 s）、W3 Bazel action（2228，+10.45%，中位 +395.4216465 ms）（8e8b6431d1、14f169a4f8）、ext4 mballoc 按文件分配（**首轮十格** incomplete；修 runner 后 2261 五对完成，scan −93.107 ms / TPS −18.032753，693995ca44）、case 4 两类 URI 共存 2303（+58,616.10 / +12,645.91 req/s，93d11219ec）；系统调用仍只有 case 4 的 map_create 版本和 per-task 系统调用表，namei select_portal 未做。所以这句可以写"策略已跑，三条为负、一条（选择+共存）为正"，不能写"策略可用"。
    - "zero run-time checks on ordinary calls"：只有 5 个命名位置的静态反汇编。
    - 摘要本身还有两个 \todo：组件级替换、用例的测量结果。
11. **case study 缺计划里的决定性数字（11-27/28 后只剩漏洞与作用域臂）：**
    - case 3：已有 PREEMPT_RT 对照（`will-20261127/preempt-rt.md`，4c0229a235），11-30 已发布共享/作用域配对计时（ae28257fe7、4147d24737）；历史上 2152 超时（per-process 臂 11-29 已执行到 Native `__rmqueue_pcplist+0x7eb`；2435/2453 那次 0 个完成臂，而最新的 2508 把 40 臂各试一次、**36 个完成**（服务全 rc 0、发布/恢复错误 0，另 3 个 QMP 超时、1 个 `retained_incomplete`），只是 `timing_usable=false`，见 §八 3 正文）；
    - case 5：3 个 CVE 复现程序仍 “to prepare”；gVisor 容器臂（2008）、verified 视图臂（1622）、**视图内外真正不同的 `tstamp` 程序（`RESULT` cleared→kept，再发布自身体时 cleared，8412396e79、45ea027319）**、VM 对照（`gvisor-vm-20261124`）与 7.1.8 后 memfd 回归（2306/2307）都已跑；另**五个已发布名字带补丁自述的内嵌复现**（36791c6bde）：528b383dc35d、8189ab688f5a、7eb84d54fac5 是 race 或需 knob，**01cbebb42070**（`mnt_cover`/`knullfs`）与 **1ab8904ae61b**（`clone_mnt`，三行脚本末行由 EINVAL 变 0）不是 race，见 §二 case 5 的 tstamp 段；
    - case 2：真实 agent 的任务时间与第一次保留的收益**都有**了（5 个任务时间中位差为负的完整组，首个 1623 距 producer 1452 共 25,777.788270558 s，78289b0587）；
    - case 4：完整请求的收益测出来是代价（1.672/1.559），但两类 URI 共存 2303 测得正收益（选中 +58,616.10 req/s、其他 +12,645.91），整驱动在线 2235 也是正（p99 −4.61% / 吞吐 +4.36%）——三种情形要分别写，不能合成一句"收益是代价"。

---

## 六、只在 phobos-vt（文档里称 phobos）上的证据

- ext4 692 个最终 IR：Native 2470 的 runtime-inputs 里 IR 为 0，README 说 IR 留在 phobos-vt；完整的回调和别名普查因此做不了。
- 2396/2397（**11-23 的 ext4 十对**；11-29 的 2396/2397 是同号的冷读填充 cohort，见第 1 项）的完整原始 guest 归档。CSV、receipt 已进 Git。
- 执行计数 996 的原始 perf 数据（2303）。11-26 起在同一最终镜像上补的计数臂（`retirement-20261125.md` 第 4 节，nginx/Redis/PostgreSQL/ROS 2）把集合并到 1,286 个不同入口，其中 1,165 个在镜像的 31,692 个定义内、即 31,691 个从 boot 运行的 3.68%；原始在 will。
- LTP 1975、kselftest 1976、真实应用 1950–1952、编译 2094、M10 1812、case 1/2/4、ROS2 2153、case 5 2360–2362 都是 phobos 时期的作业。Git 里有汇总和小 CSV，完整原始归档在 phobos 的 raw 目录。
- case 5 phobos 三臂的单窗口服务吞吐和尾延迟只在 phobos exports 里。
- **2472 的 producer 包**：producer 2470 的包经 2474 留存、2475 转运后已在 Git（2,442 个成员、842 个运行时对象、0 个 `.bc`/`.bc.zst`/`.ll`），但**0 个最终 IR**（README 明说最终 IR 留在 phobos-vt，692 个 `entries.json.load_ir` 输入全部不在 Git），所以 2472 的调用面无法从 Git 重新读出（`callback-release-20261124/analysis.md`，184a700a5d）。

will 上新测的有：stock 1395、第 8 项 1364/1372–1374、退役 1303–1416、第 24 项 1312–1338/1386、第 21 项（2317）、W1、case 2 agent、case 3 PREEMPT_RT（2009）、case 5 视图外臂、gVisor/VM（1540–1590，其 analysis 明写 will 16 CPU、与其他 lane 的 guest 并发）。11-27/28 又在 will 上加了一批，本节要一起读：case 5 gVisor 臂 2008 与 7.1.8 后回归 2306/2307（`gvisor-20261127`、`post718-20261128`）；上游 virtio 在线换上 2235 与 ext4 2259、双 PG 2251、高频切换 2273/2274（`upstream-live-20261128`）；更新流 2317 与固定版本流 2324（`update-stream-20261124/continuous-20261128`）。它们的 job 号与 11-23 的 virtio 十对（2324/2325）复用，引用时要连同 trial 号写。

W2（2211）与 W3（2228）的 job/arms 记录只写 2 GiB·4 vCPU·host CPU 0–3，**没有写主机名**，所以这两条不归入本节的 will 清单。

---

## 七、总表

| 项 | 状态 | 决定性数字 | 来源 |
|---|---|---|---|
| 1 整组件不同实现 | 部分 | virtio 10 对 0.983/0.995；ext4 10 对，AOT nginx 0.904；两 cgroup 2385/2400 功能通过；**11-28 起有一次可归因差别**：virtio 2235 p99 −0.482290 ms（−4.61%）、吞吐 +4.36%，ext4 2259 −32.625 TPS | virtio-ten-pairs（acd954a799），paired-aot-2397（4301a078e2），paired-native-2396（e30fbbb2b6），scoped-aot-2400（d54572b111），upstream-live-20261128（152d7924d0） |
| 2 case 决定性数字 | 部分 | case 1 选中进程 7/7 次启动映射成功、同 boot 的 peer 0/7（绑定 PG 中位 1,414.72/1,669.16 TPS）；case 4 994,872 响应 0 错、按请求代价 1.67/1.56（负收益），但整驱动在线换上 2235 测到 p99 −4.61% / 吞吐 +4.36%；case 3 有计时（PREEMPT_RT 超期 20/18,555 vs Native 143/18,849）；case 5 有 gVisor 容器臂（2008：容器 637.83 对 Native 视图外 8,778.70 = 0.073）、verified 视图 0.676（1622）、VM 对照与 7.1.8 后回归（内外都 FAIL），3 个 CVE 仍缺 | 第二节；`will-20261127/preempt-rt.md`（4c0229a235）；`gvisor-vm-20261124`（048ec1cdf0）；`gvisor-20261127`（370426148f）；`post718-20261128`（bc5b2614b7） |
| 3 原版基线 | 完成（只留 stock 表） | stock（1395）四负载各 10 臂（十臂中位，全精度照记录）：nginx 43,550.24 req/s、PG 3,469.4805175 TPS、Redis GET 37,343.395/s、SET 31,577.1、libbpf 编译 6.2060187345 s。**三方对照表按 operator 11-29 01:57 不做**，1950–1952 原始数据不再寻找 | results-1395（309f2d6670），`three-way-20261128.md` |
| 4 verify 数字 | 完成（有旧镜像问题） | 66.2–70.0% | numbers.tex，eval.tex |
| 5 LTP/kselftest | 完成 | 214/214，125/125 | e345a1a264，f65ca35e26 |
| 6 执行计数 | 部分 | 下界 996（2303），与最终镜像四个计数臂（495/254/200/24）并集 **1,286 个不同入口**、其中 1,165 个在 31,692 个定义内、占 31,691 个运行定义的 3.68% | item7（10c8e95a68），retirement-20261125.md 第 4 节（b6d4eaf4eb） |
| 7 零检查代价 | 部分 | 静态直接调用；规则 0/1/16 是噪声 | 6a5e88c459，59bd8d1644 |
| 8 切换停顿 | 部分 | M10 发布 13.3 ms、间隔最大 111 ms；更新系统调用中位/最大 0.0327–0.0595 ms（virtio、ext4 2471 三次；2259 与 2317 更高，逐条见 §五 9）；Native 冷发布 17.8 s；**11-28 补整组件**：virtio 100 次更新逐次最大响应间隔 10.935/26.446/51.933 ms（min/中位/max），ext4 十次更新 PG 间隔 107.054–1,115.719 ms、HTTP 9.220–29.923 ms；冷发布仍是整个 loader（141.2 s / 1,034.9 s 括号，非原子切换） | 2ed81a3d1a，acd954a799，9644c7d158，b5d78b99c3，152d7924d0 |
| 9 体积内存 | 部分 | bzImage 1.335 倍；MemTotal 差 15,128 KiB；启动后 MemAvailable 差 17,456 KiB、Slab 差 78 KiB（nginx 十臂中位）；ext4 整版本 JIT **24,425,202 B / memlock 14,872,576 B**；只保留存地址可达的 381 个程序后 **17,309,535 B（−7,115,667）/ memlock 9,465,856 B（−5,406,720）** | final-image-footprint（2ed81a3d1a），retirement-20261125.md §1（a21368e553） |
| 10 A–F | 部分 | A 306/B 829/C 1,529/D 1,529/E 247/F unknown（2,089 个样本） | 04-log15（8e06b96e1e） |
| 11 并发压力 | 完成 | 切换臂 Native 816,749 / AOT 656,769 个完整双函数操作，混用 0（有限窗口插桩）；固定版本臂另一对：774,870 / 630,265；未完成选中工作 96 / 118 | 1372/1374（`high-frequency-20261123`）、1364/1373 |
| 12 103 对修复 | 结论为负（85 对加载完整且已成判定、18 对未定，原始判定对 87；**20 处对应未闭**（`open-correspondences.csv` 20 行；更早一次重算记 42，`pre-fix-hunk-count.csv` 末行改为 1 匹配 / 60 不匹配 / 2 位置未决 / 0 保留日志 / 20 未解析），pair 97 的指令位置由 2749 补上、pair 100 的输入缺失由前端对应修复后移出，pair 21 `trace_event_update_all` 与 pair 85 `rb_iter_reset` 仍各有一处未闭（`DEBUG_LINE_ZERO` / `PROJECTION_INSERT`）） | 1 对"修复前拒、修复后收"且不作检出证据（103 对里 **69 双拒、17 双过、1 反转、16 未定**；11-29 七次重放：mapped 34/11/0，batch 62/17/1，offline 66/17/1，native-formals 67/17/1，storage 68/17/1，component-frontend 69/17/1，sysfs-runner 同分布。**103 对内部的那 1 个翻转是 60 `__check_buffer_access`，记录标 `correspondence=FILE_UNCHANGED`、`changed_hunk=0`；另一套 40 对内存安全集与 103 对不重叠，其中 MS010 `647b81ddefc6` 也翻转**）。**两个不同的"102"**：位点溯源检查器（41ddf9dc73）按"改动的行是否被走到"分 103 对，只有 1 对零变化、其余 102 对前提未闭；隔离判定（defect-pairs-20261128）按重放是 18 对未定（加载完整口径 85 对判定、原始判定对 87）、重放覆盖的 132 个版本槽里 32 个无终局判定（记录另记 103 对共 206 个槽；更早一次重放记 19 对未定 / 84 对判定 / 34 槽）——两者问的不是同一件事 | 751766b3f0，41ddf9dc73，11398c714f |
| RQ1 | 部分 | 同 4、5、6 | — |
| RQ2 | 部分 | 同 1 第 1 行；策略四条跑到计时（W2、W3、mballoc 为负；2303 共存为正）；更新流 2317/2324 在线跑通（91.67% / 43.04%），virtio 2235 p99 −4.61% | 2214b99ea4，7508b77419，5b213534b9，f79647c6ac，152d7924d0，693995ca44，93d11219ec |
| RQ3 | 完成（功能） | M10 16 阶段；2385/2400；都是 trusted、不计时，2400 写明没有证明 peer 零执行（2235 的 peer 是同一全局版本下的第二个接口，同向） | efaa31d86b，d54572b111 |
| RQ4 | 部分 | 混用 0；退役带组件 14 次关账启动 8 败（AOT 8: 4/4，Native 6: 2/4），但**不替换组件的十次对照 10/10 通过、0 guest OOM**（a21368e553），所以失败来自已发布图集的内存压力；释放代码派发观测 0；冻结释放路径的缺口仍未修 | will-20261124/*-held-*（9fa0b56076），retirement-20261125.md（a21368e553） |
| RQ5 | 部分 | ext4 Native 12.6%（106/842）、AOT 11.8%（99/842），virtio 21/101（20.8%）；AOT 分层 1720 的 99 个 verified 全被普通 verifier 收进（c83292f1b4）；28 个合法改动 12 接受 / 11 拒 / 5 open，其中拒的 11 个是 9 个 stock 拒绝 + 2 个源协议发现（不是 11 个误拒）；103 对里**两端都拒 66 / 两端都过 17 / 1 个"拒→过"（pair 60，不算检出）/ 19 未定**（11-29 第三次重放 `offline-evidence-20261129`，cf5f3beebd；此前 mapped 34 双拒 / 11 双过 / 1 翻转，batch 62/17/1，见 §一 12 与 §五） | upstream-packages-20261124（d4929335bb，523c73225d），retirement-20261125.md §3（c83292f1b4），defect-pairs-20261128/offline-evidence-20261129（cf5f3beebd） |
| RQ6 | 部分 | 真实应用代价 1.014–1.142（numbers.tex，phobos 共享主机）；安静主机 120 臂同轮次三臂：nginx Native/stock 0.7803、AOT/stock 0.6275（AOT/Native 0.8066）；PG 0.5325 / 0.5049（AOT/Native 0.9426）（3fc22b9429） | numbers.tex，quiet-host-20261124（3fc22b9429） |
| RQ7 | 部分 | 见第二节 | — |
| Case 1 | 部分 | 7/7 对 0/7；PostgreSQL 绑定 1414.72/1669.16 TPS | final-20261122，summary.md（1b94a0d705） |
| Case 2 | 部分 | 检查器 10/10 拒绝；按 9b2312e512 重判后 **5 组完整计时的任务时间中位差为负**（1623/1794/1860/1875/1921），五组 build 配对中位按 1623/1794/1860/1875/1921 依次 −0.311 / −1.708 / −0.652 / −16.950 / −0.177 s（`case2-cohort-rejudgement.csv`）；首个完整较短任务时间组 1623，距 producer 1452 共 25,777.788270558 s；tcp_poll 中位 −87.8 ms 但 verified 0；全内核构建环：7 提案 5 拒、2 个候选更慢，冷读填充提案五对 **+32.286604292 s（比 1.1329，候选更慢）**（3a15573aa1），首个 clockevents 五对仍未计时 | will-agent-20261124（d06a80de48）、case2-result.md（78289b0587）、linux-kernel-agent-20261127/analysis.md（b86656c76d）、9b2312e512 |
| Case 3 | 部分 | 超限比 1.662，19/20；PREEMPT_RT 对照已跑（超期 0.108% vs Native 0.759%），作用域臂**已执行**（2388 的递归锁修复后 2391 跑到 Native `__rmqueue_pcplist+0x7eb`；2329 重试同一处；11-29 01:50 的 head 摘除修复臂 2435 也 panic，02:14 定位为 `pgd_list`−8 的跨链碰撞；**2508 把 40 臂各试一次（17,898.137 s、peak PSS 2,878,726,144 B，8 GiB 内）：36 个完成；另外 3 个在 host `pin_vcpus`/QMP 读时超时、1 个 `retained_incomplete`，四个都无 guest 导出**（36 个完成臂服务全 rc 0、853/853 entry 与 53/53 操作表发布恢复、错误 0、findings 0，但每臂 `publication_rc=-2`、150 pipeline findings、`timing_usable=false`；9,085 行内核日志 0 WARNING/BUG/Oops），11-30 已发布 Native 8 对 / AOT 9 对的作用域/共享计时（ae28257fe7）） | ros2-scoped（10c8e95a68），will-20261127/preempt-rt.md（4c0229a235） |
| Case 4 | 部分 | 按请求：完整请求代价 1.672/1.559（负收益），但**两类 URI 共存 2303**（选中 +58,616.10 req/s、其他 +12,645.91，固定两类负载）；整驱动在线换上 2235：p99 −0.482290 ms / −4.61%、吞吐 +4.36%；ext4 在线 2259 −32.6 TPS | request-http（e041b5c002、93d11219ec），upstream-live-20261128（152d7924d0） |
| Case 5 | 部分 | 静态 61.7%（1,368/2,218）；容器相对 Native 视图外：gVisor 0.073（2008 的 637.83 对 1618 的 8,778.70）、verified 视图 0.676（1622）；视图内臂 1674：nginx 为 native 的 69.9%、PG 93.3%，视图本身（同镜像 aot-out → 视图内）nginx −10.9%、PG +3.8%、**1674 那次运行的 26/26 程序退出码相同（另一组 2368/2369 的 `tstamp` 程序则 cleared→kept，见下）**；容器/peer 逐臂比值 gVisor 0.038–0.059、stock VM 0.895–1.150、Native 对照 0.723–1.286；phobos 三臂 2360–2362 的视图内 1,368 次加载全 trusted；7.1.8 后 memfd 回归内外都 FAIL；**视图内外的 `tstamp` 程序不同（`RESULT` cleared→kept，三臂对照证明唯一变化输入是发布的 `timestamp_truncate` 体，8412396e79、45ea027319）**；3 个 CVE 仍缺 ；11-30 clone_mnt 的 unbindable_copy 在 2945/2946 为 rc 0/1（EINVAL），新体 trusted、verifier −13，view 为 1,367 verified / 1 trusted（6241e2659a），源码保护观察另报 0 个 runtime positive control（8f95973907） ；2957 同一 C 定义导入已有 callee 后实际 verified_error 0、1,368 verified / 0 trusted，test rc 1 / errno 22（65d7797dfe、aaa5a97638） | case5-verified-view（ddecdcdb79）；gvisor-20261127（370426148f）；gvisor-vm-20261124（048ec1cdf0）；post718-20261128（bc5b2614b7） |

---

## 七·五、operator 2026-11-29 01:45 的两问（针对本节各"还缺"清单的汇总）

operator：「还有啥 osdi 需要的 case 还没做? 是不是有啥在一直重新跑不必要的? 跑之前没检查?」

**还没做的 case（本节与 §二 的"还缺"去重后共 9 条）**：①namei `select_portal` 的 SELECT_TARGET 分支映射（HIDE 分支已在 1727 跑成作用域二分；§八 1、第 23 项）；②case 3 的完整延迟分布（共享/作用域已有 ae28257fe7、4147d24737 的配对数字）（作用域臂已执行：2388/2391/2329/2435/2453 各次 0 个完成臂，最新的 2508 到 36/40 个完成臂，但每臂 `publication_rc=-2`、`timing_usable=false`，11-30 已发布 Native 8 对 / AOT 9 对的作用域/共享计时（ae28257fe7））；③case 5 的 3 个 CVE 复现程序（不只是没跑：钉住内核 `copy_up.c:1152-1154` 已对未映射 uid/gid 返回 `-EOVERFLOW`，1804 上也找不到 case 5 的 guest runner，见 §二 case 5 的"还缺"）；④c642 上一个可归因的逐调用代价（普通直调 vs 规则分派 vs 规则数 1/16，§三 RQ6）；⑤stock 侧同负载的 Slab/MemAvailable（§三 内存项；这是**内存**三方，与 operator 01:57 不做的**吞吐**三方对照表是两件事）、每多一组合/作用域的内存、holder 跨 boot 累计；⑥`F` 与全体 unknown 的拆分、关掉某选项的反事实（§五 10）；⑦任意组件"能抓到真实 bug"的正面数字（§五 11）；⑧c642 上 peer 相对整机配置的配对数字（§二 case 2）；⑨**系统调用/LLVM/npm 上**的真实 agent 任务时间、BPF token 与 microVM 对照（§二 case 2）——Linux 全内核构建这条路 11-29 已有三个结案（冷读填充 +32.286604292 s、匿名映射 +32.878661572 s，两处候选侧更慢；`__x64_sys_brk` INCOMPLETE），所以现在缺的是**前者这几类工作负载**，不是"没有任务时间"。

**coordinator 2026-11-29 01:50 的硬性要求**（`docs/user-instruction.md`，149a44f7be）：“before any queued guest job, run its existing dry-run or prepare path on the host and submit only when that passes; name in the record what each new run changes against the previous one.” 即排队前先在 host 上跑既有 dry-run/prepare、通过才提交，并在记录里写明这次相对上一次改了什么。DATA lane 不跑 guest 作业，此条对 DATA 的约束是**只引用已按此提交的运行**。

**明确不再算缺口的**：原版 Linux 三方对照表（operator 01:57，见 §一 3、§七 3）——只留 1395 stock 表。

**重复跑的证据**：VERIFY lane 在 2026-11-29 明确写了做法——不做"未改动臂的重放"，每轮 guest 前先跑 dry-run（2435 提交前 40 份 plan / 4 份 preview / 14 份 shell 全过），且"第二轮 guest 需要具名组件修复 + 已有 host 准备；不再排观察重放"（`ros2-qualify-native-r3-fault.md` 第 2947–2951、2985–2990 行）。已发生的重复都在换机制而非换等待：2329 是 2391 之后同一处的重试、2358 换观察器种子、2414 换可变 ioctl 缓冲、2421 换 pgd 读取。**没有记录显示"未检查就重跑同一臂"**。

## 八、最可能导致拒稿的五个缺口，以及能补上的运行

1. **"任何组件，包括策略和系统调用，都能换成真正不同的实现"只有 ext4 和 virtio 的小版本升级，而且测不出可归因的差别（11-28 后：virtio 有了一次归因差别；策略跑到计时四条，三条为负、一条共存为正）。**
   已补：
   - virtio-net 整驱动在线换上 2235 测到 **p99 −0.482290 ms（−4.61%）/ 吞吐 +4.36%**（152d7924d0，trusted 101）；
   - 策略四条都跑了：W2 Agent Workspaces 的 Overlay 替换（五对）+5.768835522 s 中位、W3 Bazel action +10.45%（+395.42 ms 中位）、ext4 mballoc 按文件分配（**首轮十格** incomplete；修 runner 后 2261 五对完成，scan −93.107 ms / TPS −18.032753，693995ca44）、case 4 两类 URI 共存 2303（+58,616.10 / +12,645.91 req/s，93d11219ec——但这是"选择 + 共存"，不是"新策略实现"）。
   系统调用部分**已跑**（`namei-policy-20261124/analysis.md` §"The whiteout observation, measured"，1727，b3d3da35ad）：把 namei_ext 的 HIDE 策略写成 `lookup_fast` 的新版本、按 cgroup 发布到 `case4-database`，同一 guest 同一时刻 database 作用域对 `deleted.txt` 返回 ENOENT（rc 1）、build 作用域看到文件（rc 0），不发布时两个作用域都看到文件——**这是"发布导致"的单 guest 二分结果**。三处限制也照记录写：那次 ratio 表（nginx 1.84× / redis SET 2.06× / GET 1.65× / pgbench 2.10×）来自同窗口两次不同启动、**不作因果**；item 19 对 provider 版仍 open（68 待定、0 失败）；readdir 隐藏与 `lookup_one_qstr_excl`（unlink/mkdir/rename）路径未写版本。
   仍缺：从 `select_portal` 这类需要注册目标的策略到无注册表内核的映射（HIDE 分支不需要目标，SELECT_TARGET 分支需要）。补跑：用 agent_workspace 负载跑 Native/AOT 各 10 对，同时跑一个 peer cgroup 用原版，并和 namei_ext 的钩子版对照，报告查找密集负载的吞吐差别。~~如果时间允许，再加 P1 ext4 mballoc 按 cgroup 的策略，报告 PostgreSQL 长跑后的碎片和吞吐。~~ **已跑（2261，693995ca44）**：五对 scan 中位 −93.107 ms、TPS 中位 −18.032753，两项候选侧都更慢；十格队列终局 incomplete。所以这块不是"待跑"，是"跑完为负"。
2. **性能没有原版基线，全部在争用的共享主机上测。**
   补跑（已执行，结论见 §七 第 3 项）：`quiet-host-20261124/config.json` 的四条三臂命令（stock→Native→AOT，各 10 轮，共 120 臂；**15 臂按测得的等待被排除、105 臂可读**）在 will 上用 `--quiet-lock` 跑过一遍；quiet 标记只是本 lane 声明，其他 lane 的 guest 仍可与它重叠（cycle 0 就被 1638 挤过，Redis 因此重跑 1646），并补跑 ext4 Native 同一次启动的 11 段。**论文表只留 stock 那一份**（§七 第 3 项；operator 2026-11-29 01:57 说三方对照表"并不需要"），AOT/stock、Native/stock 这类比值在安静主机三臂里确有（nginx 0.6275 / 0.7803、PG 0.5049 / 0.5325），但**不进那张表**，只作旁证。
3. **case 3、case 5 的决定性数字是空的，case 2 没有真实 agent 的收益（11-27/28 已补上一半）。**
   已补：
   - case 3：PREEMPT_RT 对照已跑（作业 2009，`will-20261127/preempt-rt.md`，4c0229a235）——超期 20/18,555（0.108%）对 Native 对照 143/18,849（0.759%）；三次运行主机负载与内核都不同，只作参照。
   - case 2：按 9b2312e512 重判 30 个构建提交，5 组完整计时的任务时间中位差为负，首个完整较短任务时间组 1623 距 producer 1452 共 25,777.788270558 s（78289b0587）；tcp_poll −87.8 ms 但 verified 0。
   - case 5：runsc 与 stock-kernel VM 两臂已跑（`gvisor-vm-20261124`，048ec1cdf0；VM 是同一 guest 内同一容器，非双 VM 部署），容器/peer 请求率比（逐臂，不是跨臂配对）：gVisor 六臂 0.038 / 0.052 / 0.051 / 0.044 / 0.052 / 0.059，stock VM 0.895 / 1.150 / 0.918 / 0.985 / 0.917，Native 对照 1.071 / 0.772 / 0.960 / 0.723 / 1.286 / 1.032；常被引的 0.051 / 0.918 / 0.996 只是各自的其中一个臂。
   仍缺：
   - case 3 的共享配置臂与 per-process 作用域臂。**11-29 更新**：阻塞点不再是 `ebpfos_ptview_bind` 发布故障。2388 定位到调用方自取 `mmap_lock` 后再调进仍自取它的冻结 Native bind（同一非递归 rwsem 递归获取）；2391 用修复后的组件闭包（`ptview_bind`、`mm_retain` 作为定义、调用方只保留一对 `down_write/up_write`）真正执行到 Native `__rmqueue_pcplist+0x7eb`，故障栈里是编译后的 `ptview_bind+0x2a6` / `rule_bind_view+0x154`，越过了递归锁；**但分配仍摘除 poison 节点，无完成臂、无最终回执**，记录写明"组件闭包被执行不等于分配器修复"、loop 窗口不是测量（`ros2-qualify-native-r3-fault.md`，e33efb7787、252709800f）。**11-29 01:50 的 head 摘除修复臂（2435）也 panic**：`__get_pfnblock_flags_mask+0x44`，栈为 RCU softirq 排空被 RCU 释放的表页；02:14 定位到具体身份——非页描述符是 `pgd_list` 减 8（R12 = `pgd_list`、RBP = 其减 8，`ptdesc.pt_list` 与 `page.pcp_list` 在偏移 8 重叠）；02:42 的 2453 重犯同一处（666.812 s、返回 1、无完成臂），而机器码查明"只换 helper 文本"改不到调用者的原因：`CONFIG_LTO_CLANG_FULL` 下 `bpf_operations_visit_changes+0x48..0x6b` 已把旧 `ebpfos_ptview_pointer_change` 内联、直接调 visitor 寄存器，需把 `bpf_operations_visit_changes` 本身作为根来换。仍无完成臂、无计时（f6ce31f7bb、cca5c07be1、a59eb675f2）。所以仍缺的是最初那个 PCP 畸形写入（head 摘除只修了传播、没移开阻塞点）；后续作用域臂性能已在 11-30 保留数据汇总发布。**11-29 最新一次 scoped 40 臂（2508，源提交 144c2be259）已到 36/40**：36 个有数字的臂都是 `publication_rc=-2`、150 pipeline findings、853 entry 与 53 表全 linked/restored、1,020 trusted / 0 verified、`timing_usable=false`，4 行空（1 个 `retained_incomplete` + 3 个 `TimeoutError`，详见本节 §一的第 1 项），所以"发布/启动失败"越过了、**计时在 `timing_usable` 处仍为假**（11-30 起改为直接用计时列求值，见 case 3）；
   - case 5 的 3 个 CVE 复现程序在视图内外的结果。
4. **回滚安全：2472 证明冻结释放路径会跳进已释放代码，现在只靠 holder 永不释放来避开；14 次关账退役启动中 8 次整体失败（AOT 8 次 4 过，Native 6 次 2 过）。**
   已补：
   - 那组 10 次对照跑了：同样 2 GiB、11 段、编译加服务，只跑镜像组合、不换组件，**10/10 通过、0 条 guest OOM、0 次失败返回**（`will-20261124/no-replacement-controls-20261125.csv`，a21368e553）；boot 间散布 2.0× HTTP、2.5× Redis、2.3× PostgreSQL。
   - holder 保留量：整版本 842 程序 / 24,425,202 B JIT / 14,872,576 B memlock；只保留存地址可达的 381 程序后 17,309,535 B / 9,465,856 B，释放 461 个，slab 803,076→608,964 KiB = **189.6 MiB**（记录写"about 194 MiB"；`retirement-20261125.md` §1，a21368e553）。
   - 修正后的 release 引导回归 2151 走通：11 段 / 10 次迁移全完成、入口发布恢复 800/800、操作 36/36、错误 0/0/0（d572e419ea）。
   - 11-28 的**修正释放组件 2294 + 回归 2295** 是这个缺口第一次有"改过的组件"而不是 holder：`entry_alloc` 存两个私有回调的**直接函数引用**（load IR 定义二者，Native 地址重定位 0），回归 11 段/10 迁移、800/800 与 36/36 恢复、800 保留 / 42 消失、114 个完整回调三元组 0 未匹配（`release-2294/analysis.md` + `run-2295/analysis.md`，8c8199e2aa）。**但记录自己限定**：私有 release worker 的执行没有被直接追踪（10 次 release 探针 + 3 次构造探针全 EINVAL）、物理回收字节数未知、42 个消失只是程序清单回收。所以这是"保活闭包建立"，不是"冻结释放路径已修"。
   仍缺：
   - 1359–1362（Native held-07..10）**四个都已关账，全部返回 1**（1359 在 CS2 网络基线失败、1360–1362 无 worker 日志，11-25 当天结束），所以它们不是"进行中"；这几次也没有 `result.json.gz`，与 `ext4-whole-component-runtime.md` 里"aot-04/05/06/09/10 无 result.json.gz、按排除处理而不计失败"同一条口径；**AOT 1417 已完成**（第 8 次重复：11 段 / 10 次更新全过、800 入口 36 操作恢复、842 trusted），AOT 至此 8 次关账 4 过 4 败、867 次回调；Native 6 次关账 2 过 4 败、646 次回调（`aot-held-1417/analysis.md`）；
   - 即使保留量减到 381 个程序，cc1 仍在构建环被 OOM 杀死（stored-address holder 臂 1721），所以"8 次失败"的成因是已发布图集的内存压力，不是 holder 的 15 MB。
5. **整组件都在 trusted 层，verified 层只覆盖 ext4 12.6% Native（106/842）/ 11.8% AOT（99/842）和 virtio 20.8%（21/101）（case 2 的构建环候选是例外：verified 1 / trusted 0，但无收益）；检查器在 28 个合法改动上 12 接受 / 11 拒 / 5 open（9 个 stock 拒绝 + 2 个源协议发现，后 2 个是发现而非误判）；103 对修复里抓到 0 个 bug。**
   已补：
   - AOT ext4 分层替换跑了：1720，99 个 verified 全部由普通 verifier 收进 verified 层、743 trusted，800/800 入口换上并恢复，加载 12,161 verified / 108,552 trusted、0 拒绝（`retirement-20261125.md` §3，c83292f1b4）。
   - 真实修复的判定改成按"类型判定的槽位"计：103 对里两端都拒 **69**、两端都过 17、**1 个"拒→过"**（**11-29 七次重推，原记 26**：mapped 34/11/0（b8105f82eb）、batch 62/17/1（41c2b9fabd）、offline 66/17/1（cf5f3beebd）、native-formals 67/17/1（4ed5fd3061），storage 重放 68/17/1（source-native-storage-evidence-20261129）、component-frontend 重放 69/17/1（component-frontend-evidence-20261129），最后 17 对未定，native-provider 再扣 pair 64/94 后 84 对加载完整（c4f33c0668、7ebf4d1b05）；11-28 原分组是 66 对至少一侧未定：基础设施/基础设施 28、无记录 22、不完整 5、拒/基础设施 9、基础设施/拒 1、不完整/拒 1）；换成 **132 个版本槽**口径（`version-load-gaps.csv`，103 对×2=206 是另一套对级分母，勿混）：11-28 原记一版，batch 重放后 132 槽里 46 个无终局（73 拒 / 13 verified），offline（cf5f3beebd）后 38、native-formals（4ed5fd3061）后 36、storage 后 34、component-frontend（0eeb7bb40c）与 sysfs-runner（d553535dbb）后 **32**（87 拒 / 13 verified / 26 输入缺失 / 5 加载基础设施 / 1 不完整）。**另有一套 40 对内存安全集，与这 103 对不重叠**：它按上游 OOB/null/freed-pointer 证据选、不是按 verifier 结果选，其中 **1 个"旧拒→新过"**——MS010 `tcp_sk_exit_batch`（上游 `647b81ddefc6`，`net/ipv4/tcp_ipv4.c`；补丁保留在 `memory-safety-fixes-20261127/discovery/647b81ddefc6364290e67bf33c89d54971f8995e.patch.gz`；292a673a6e），所以两个集合各有一个翻转，103 对内那个（60 号）连 hunk 对应都没建立。两套分母不可互换（defect-pairs-20261128，11398c714f）；40 对内存安全集里"旧拒新过"1 对（MS010），但记录写明该对的缺陷位置不是修复针对的并发 UAF，故不算针对性检出（292a673a6e）。
   仍缺：
   - 在 safety 和 eval 里按类别写出这 11 个拒绝（9 个 stock 拒绝的类别，2 个源协议发现要单列）；
   - ~~case 4 或 case 2 的 verified 层发布。~~ **11-27/28 已满足**：case 2 的全内核构建环候选**实际加载 verified 1 / trusted 0**，并发布/恢复 1 个入口、错误 0（2060 的五个候选、2069 的 word8 五臂、2073 都是这样；`linux-kernel-agent-20261127/analysis.md`，b86656c76d）。但注意：**verified 层不等于有收益**——2060 memset 中位 +19.257882332 s、word8 +7.360024626 s，都按预写规则候选侧更慢；1921 的 −0.176892355 s 也是五候选 verified 1/trusted 0。所以"case 2 有 verified 层发布"成立、"verified 层带来更好结果"不成立。

## 2026-11-25 22:10 UTC 状态（coordinator，按审稿人十二项逐条对照已推送的结果）

读法：下表是 11-25 22:10 的快照。带"11-28"或具名 job 的括号是本 lane 后来补的旁注，标出该格在 11-27/28 被哪次运行更新或限定；旁注不改快照本身的状态判断。

| 项 | 状态 | 依据 |
|---|---|---|
| 1 真正不同的实现在应用运行时换上，并测出差别 | 文件系统、驱动、策略、系统调用四类都有运行证据 | ext4、virtio-net 整体换成上游另一版本，同一次启动内比值 0.94–1.04；第 21 项真实更新流 14 个上游改动 12 个在线换上、10 个完整撤回，换上停顿中位 87.079 ms（12 个完成发布的臂；撤回中位 0.238 ms，只有 7 个臂有撤回窗口）（2d3b0a5bf7）；P1 块分配策略两次独立运行（1675、1680）extent 变化一致，数据文件 106→68、WAL 19→13，硬件见证确认执行（df4a689910）；路径查找系统调用组件按作用域生效，同一时刻 database 作用域 ENOENT、build 作用域看到文件（1727，b3d3da35ad）；case 3 整机换上调度和定时器代码，控制环超期 0.76%→0.13%（1725 对 1704） |
| 2 五个用例的决定性数字 | case 1、3、4、5 有数，case 2 有完整闭环结论 | case 1：最终镜像 Wine64 只给选中进程放开、调试版 0.959/1.018、注入损坏被抓（experiments/case1-per-process-config/summary.md）；case 2：按 9b2312e512 重判后 **5 组完整计时的任务时间中位差为负**（1623/1794/1860/1875/1921，78289b0587），首个完整较短任务时间组 25,777.788270558 s；case 3：PREEMPT_RT 超期 20/18,555（0.108%）对 Native 对照 143/18,849（0.759%）、Native 全局臂 20/15,394（0.130%）（4c0229a235），per-process 作用域臂仍被 `ebpfos_ptview_bind` 发布故障阻塞（fe05ea8655）；case 4：按请求定制的完整请求代价为基线的 1.672（Native）/1.559（AOT），其他请求 0.902/0.953，进出绑定中位 46–67 µs（request-http-20261123）；case 5：will 上 4,096 MiB 三臂的视图内臂（1674）释放 1,368 verified / 0 trusted，相对同一 AOT 镜像的视图外 nginx −10.9%、PostgreSQL +3.8%（记录判在噪声内），26/26 程序三臂退出码相同（0d8265f9c2）。will 上 verified 加载的臂有 1674 与 2307（2307 记录 1,368 verified / 0 trusted / 0 refused，bc5b2614b7）。**phobos 的 2,048 MiB 三臂（2360–2362）不同**：视图内 1,368 次加载全走 trusted，运行时没有 verified 语义（`view-20261123/analysis.md`），所以"视图内只用 verified"不能说成 phobos 也做到了 |
| 3 原版 Linux 基线和真实应用 | 完成（只留 stock 表） | stock 1395 四负载各 10 臂（309f2d6670）；三方对照表按 operator 11-29 01:57 不做。旁证：第 26 项安静主机 120 臂（3fc22b9429）nginx Native/原版 0.7803、AOT/原版 0.6275，PostgreSQL 0.5325、0.5049，Redis GET 0.8875、0.8369，编译 0.8731、0.9216（与 §七 355 行同一批 120 臂，`quiet-host-20261124/analysis.md` 第 31、38、47、55 行） |
| 4 verify 一节重写 | 暂停 | operator："不需要花时间改论文."；数字在 docs/evaluation.md |
| 5 最终镜像上的 LTP/kselftest | 完成 | LTP 214、kselftest 125 与 Native 一致 |
| 6 执行过的函数数 | 下界 996；连同最终镜像四个计数臂并集 1,286（3.68% of the 31,691 that run from boot; 1,165 of 31,692 definitions） | 原始数据在离线的 phobos-vt；计数臂在 will（b6d4eaf4eb）；operator："跑完一遍不允许跑第二遍" |
| 7 零检查微基准 | 不做 | operator："要做到真实的应用, 不要跑 micro 了"；反汇编核对完成（6a5e88c459） |
| 8 切换停顿 | 完成 | 发布中位 13.30 ms（efaa31d86b）；更新流换上中位 87.079 ms（12 个完成发布臂）、撤回中位 0.238 ms（7 个有撤回窗口臂） |
| 9 体积和内存 | 完成 | 规则代价（59bd8d1644）；保留旧版本 JIT 24.4 MB，只保留存地址程序后 17.3 MB（a8d4868a33） |
| 10 A–F 统计 | 完成 | 8e06b96e1e，C 与 D 总是同时出现（af535c38e1） |
| 11 并发高频切换 | 完成 | 每臂 4,000 次切换，混用 0；退役：不替换组件的对照 **10 次 10 过**（a21368e553），0 条 guest OOM；boot 间散布 2.0× HTTP（354–707） |
| 12 103 对真实修复 | 有结果 | 七次重放后两端都拒 69、两端都过 17、1 对"拒→过"（60 `__check_buffer_access`，`correspondence=FILE_UNCHANGED`，不作检出证据）、16 对未定（加载完整口径），132 个版本槽里 32 个无终局判定（87 拒 / 26 输入缺失 / 13 verified / 5 加载基础设施 / 1 不完整），fully_decided 85、verdict_pairs 87（defect-pairs-20261128，b8105f82eb → 41c2b9fabd → cf5f3beebd → 4ed5fd3061 → c4f33c0668 → 0eeb7bb40c → d553535dbb）；另有与本集不相交的 40 对内存安全集旧拒新过 1（MS010，292a673a6e） |

另：AOT ext4 分层替换完成（1720，c83292f1b4），99 个 verified、743 个 trusted 按请求加载，800/800 入口换上并恢复。

---

## 2026-11-27 / 11-28 结果（DATA，逐条一个记录、一个作业、一个提交；只写记录里有的）

读法同前：每条一行，数字取自括号里的记录文件，提交是本仓里发布该记录的提交。没写“配对”的就是单次或并列窗口，不能当因果比值。

| 项 | 记录与提交 | 数字 |
|---|---|---|
| case 1 Redis 内核 GET r2（2097） | experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md（364b9e50cc） | 五对，GET 吞吐差中位 **+2,901.23 req/s**，p99 差中位 **−0.072 ms**，按预写中位规则计入收益；trusted 2 / verified 0，发布恢复 2/2，值不符 0 |
| case 1 Redis 修正 GET 组（2144） | 同上，`cohort-2144` | 五对，GET 差中位 **+50,327.46 req/s**（配对相对 +144.9179%），p99 差中位 **−2.016 ms**；对照 34,728–36,645、候选 83,285–88,834 GET/s；36 字节 GET、16 字节 key、256 字节 value、DB0 |
| case 1 nginx 静态 GET（2159） | experiments/usecases/uc1-specialized/nginx-http-20261128/analysis.md（f9753fde9b） | 差中位 **+60,099.85 req/s**（+473.2273%），p99 差中位 **−5.542 ms**（−19.7871%）；pair 2 的 p99 反而 +49.9 ms。2159 的 pair-02 stock 臂在 drain reader 里以 ESRCH 失败，续跑 2162 复用九臂、只重跑该 stock 臂（修复 6016cfcd86） |
| case 1 nginx 运行中切换（2177） | experiments/usecases/uc1-specialized/live-combinations-20261128/analysis.md（89fd5a9a95） | 同一客户端连续 91 s，前/中/后 **27,437.886 / 216,307.230 / 31,922.590 req/s**，p99 6.371 / 0.1775 / 6.2515 ms；入口发布/撤回 38.692830 / 3.923440 ms |
| case 1 Redis 运行中切换（2179） | 同上 | 28,535.866 / **19,956.482** / 28,854.650 GET/s（中段还要承担表填充与完整性读取）；中段 p99 4.395 ms；入口发布/撤回 **24.115259 / 0.278576 ms** |
| case 1 双实例同 guest（2180） | 同上 | 6379 已发布 24,035.345 GET/s、每秒 p99 中位 12.755 ms；6380 未发布 5,378.495 GET/s、13.639 ms。同 guest 共享 CPU，**不是配对速度比** |
| 审稿项 1 上游 virtio-net 在线换上（2235） | experiments/final-real-applications/upstream-live-20261128/analysis.md（152d7924d0） | 五对不重叠窗口的选中 HTTP p99 差（上游−基线）中位 **−0.482290 ms**；trusted 101 / verified 0；入口 96/96、操作表 6/6、错误 0；5 个 init/hotplug 无驻留绑定；load1 7.74–18.19 |
| 审稿项 1 上游 ext4（2259） | …/upstream-live-20261128/ext4-2259/interpretation.md（152d7924d0） | 五对 TPS 差 +234.03 / −32.63 / −99.99 / −3.30 / −35.62，中位 **−32.625 TPS**（配对相对 −5.768%）；trusted 842，入口 800/800、操作表 36/36，0 错误 |
| 两个 PostgreSQL 组合同时跑（2251） | …/upstream-live-20261128/dual-pg-2251/interpretation.md（0b26b3fbba） | A=上游 / B=镜像 同时在线：中段 TPS **541.364003 / 553.063945**，p99 **142.917 / 132.297 ms**；ABI 稳定、pg_amcheck 0；A 的恢复窗口样本不完整，**不作因果判定** |
| 项 11 高频切换（2273/2274） | …/virtio-high-frequency-2273/interpretation.md（b5d78b99c3） | 101 段 / 100 次更新全部 rc 0，trusted 101；更新括号内最大响应间隔 min 10.935 / 中位 26.446 / max 51.933 ms；整段运行单客户端最大间隔 870.425 ms；控制器系统调用 0.029–0.511 ms（中位 0.051）；M10 四项保证对该包 **UNOBSERVED** |
| 项 11 带标记 M10（2285/2287） | …/m10-marked-2285/analysis.md（289645be97） | 104/104 阶段，body 不符 0，cgroup 命中 104/104 全匹配，AIO/timer 延迟完成 104/104 跨切换，104 次命中 0 次根派发；78 个已注水（0xcc）/26 个仍可执行；整段最大间隔 1,259.09 ms |
| 2472 释放修复（2295） | experiments/obligations/loader-side/callback-release-20261124/release-bootstrap-results/release-2294/run-2295/analysis.md（8c8199e2aa） | 修正后的释放闭包在 11 段 / 10 次迁移里发布恢复 **800/800 + 36/36**，11 个工作地址上 114 组加载器之后的三元组全部完整、0 不匹配（全部捕获事件 1025/3075 完整、0 未匹配/未解析）；800 个已发布候选仍在、42 个从清单消失；JIT 24,217,537 B / memlock 14,647,296 B；10 次 release 探针与 3 次 constructor/queue/execute 探针全部 EINVAL；**物理回收字节数未知** |
| case 2 提案 1875（libbpf 构建） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-result.md（78289b0587） | 五对 task time 差中位 **−16.950225115 s**；按操作员记录 9b2312e512 的中位规则，qualifying 五组为 1623、1794、1860、1875、1921，首个 qualifying 收益为 1623，自 producer 1452 起 **25,777.788270558 s** |
| case 2 提案 1875（整内核构建） | …/linux-kernel-1875-plan.md（e63071434f） | 作业 2011：五对中位 **−1.573127 s**，对照中位构建 202.09 s（0.84%）；Linux-subtree 组 2010（约 1.1 s 构建）未保留 |
| case 3 PREEMPT_RT（2009） | experiments/perf/realtime/will-20261127/preempt-rt.md（4c0229a235） | Debian 官方 7.1.8 PREEMPT_RT：1000 µs 周期超期 **20/18,555（0.108%）**，p99 189.99 µs，完成间隔 p99 1.245 ms、最大 130.785 ms，缺 4,074 次，PG 962.42 TPS（p99 218.92），load1 3.41；对照 Native 1725：143/18,849（0.759%）、873.79 µs、3.782 ms、896.456 ms、265.19 TPS；与 1704（0.130%、258.29 µs、748.83 TPS）并列。**三臂各跑一次，不是配对** |
| case 4 按请求（2112–2118） | experiments/usecases/uc1-specialized/request-http-20261123/analysis.md（e041b5c002） | 994,872 个被测请求、字节不符 0；选中整请求代价/基线 **1.672（Native）/ 1.559（AOT）**，其他请求 0.902 / 0.953，通用 1.101 / 1.004；进出绑定中位 56.35 / 46.07 与 66.65 / 59.68 µs；2117/2118 四个选中窗口在 nginx 任务内全部命中、四个其他类窗口无命中 |
| case 4 按文件 mballoc（2261/2262） | experiments/usecases/mballoc-policy-20261124/pg-cohort-runnerfix-2261/interpretation.md（693995ca44） | 两项候选侧都更慢：scan 收益中位 **−93.107 ms**、TPS 收益中位 **−18.032753 TPS**（相对 −4.6769% / −2.3911%）；五对全新执行，复用既有 trusted r4 包、未编译；extent 16396 的 58→57 与 21→19 单列，不提升为应用级收益 |
| case 5 隔离替代：gVisor 与 stock 内核 VM（1540–1590） | experiments/case5-verified-view/gvisor-vm-20261124/analysis.md、results.csv（048ec1cdf0） | 同一 runner、同一容器负载、同一窗口内比较容器与受信 peer（同二进制/配置/客户端）：**gVisor 6 窗**容器 68.69–109.98 req/s、p99 1,570–1,870 ms、每窗 19–56 次超时，容器/peer 请求比 **0.038–0.059（中位 0.051）**；**stock VM 5 窗**容器 1,742.95–3,056.74 req/s、p99 88.68–137.26 ms、**超时 0**，比值 0.895–1.150（中位 0.918）；**Native 对照 6 窗** 376.95–866.86 req/s、p99 1,030–1,640 ms，比值 0.723–1.286。相对 Native 对照均值：gVisor 容器吞吐 **0.113–0.181**、peer 1.99–3.90×、PG 1.03–1.61×；stock VM 容器 **2.86–5.02×**、peer 2.71–5.10×、PG 9.73–21.84×——**这是内核差别**（stock 配置有 HYPERVISOR_GUEST/PARAVIRT/KVM_GUEST/PARAVIRT_SPINLOCKS/PARAVIRT_CLOCK，报告 0.685–0.798 steal，Native 无 steal 记账），不是隔离代价。内存：gVisor sandbox 约 +55 MiB/容器，整 guest qemu 峰值 539,332/556,484/454,140 KiB；gVisor 启动约 10 s。每臂一个争用窗口、轮次交错，**绝对数带主机争用**；gVisor 用 hostinet，netstack 与 KVM 平台未跑 |
| case 5 gVisor（2008） | experiments/case5-verified-view/gvisor-20261127/analysis.md（370426148f） | 不可信 nginx 在 gVisor 下 **637.83 req/s**（原生 8,778.70 的 0.073；verified 视图是它的 9.30 倍），p99 76.72 ms；可信 peer 18,021.86 req/s / 755.28 TPS；完整性 0/0/0 与 pg failed tx 0；mseal_test 0→4、map_populate 0→1、madv_populate 1→4 是 gVisor 下不同的项（各跑一次，非配对） |
| W2 Agent Workspaces 的 Overlay 替换（2211） | experiments/usecases/namei-policy-20261124/agent-workspace/analysis.md（8e8b6431d1；路径在 namei-policy 下、内容是 namespace/OverlayFS 视图） | 五对差值 +10.003 / −10.346 / +10.579 / −6.068 / +5.769 s，中位 **+5.769 s**；每对第一臂都更慢，保留为顺序关联；trusted 2、发布恢复 2/2；十个 ELF 的 SHA256 全为 `3360723d…`；load1 3.71–5.71 |
| W3 build-action（2228） | experiments/usecases/build-action-20261128/analysis.md（14f169a4f8） | 2048 输入主指标差值中位 **+395.4216465 ms（+10.4500506%）**；20 臂全部通过；10 次 trusted 2 / 发布恢复 2/2、错误 0；10 次 4096 容量探针全部回收 |

### 同两天、prompt 名单之外已发布的记录（DATA 补，同一读法）

上一张表按 prompt 点名的 19 项写；11-27/28 另有这些已推送的记录，同样一行一条，未合并进上面的数字。

| 项 | 记录与提交 | 数字 |
|---|---|---|
| case 1 Redis 系统调用快捷路径（2107） | experiments/usecases/uc1-specialized/redis-syscall-shortcut-20261127/analysis.md（f1b6ec48a5） | 五对：GET 差 −563.15 / −1814.89 / +1822.13 / +301.31 / +4.74 req/s，中位 **+4.74**；GET p99 中位 **0 ms**；SET 差中位 **−505.34 req/s**、SET p99 中位 +0.008 ms。预写规则**按操作逐项判**：GET 吞吐较高、SET 吞吐较低，按操作分别报告。100000 键快照与二进制哨兵全一致，0 错值；五候选 trusted 2 / verified 0、发布恢复 2/2、错误 0 |
| case 1 Redis 已建立连接接管（2187） | …/redis-tcp-20261127/live-takeover/analysis.md（2d2d5b7b85） | 32 个负载源端口全部命中 origin=established_receive，405,780 次内核回复；7 条因 cache_miss、25 条因撤回交回 Redis；三段名义吞吐 22,233.922 / 16,823.840 / 22,163.925 GET/s，p99 中位 4.111 / 12.063 / 3.759 ms；入口事务 50.964805 ms；trusted 3 / 发布恢复 3/3、错误 0 |
| case 1 Redis 双实例原因（2188） | 同上 | 6379 的 32 个负载端口全部匹配 accept 事件，**最终全部因 cache_miss 交回**，共 1,776,168 次内核回复；4 种 miss 键均不在安装的 99,997 键缓存里。给出每连接原因，不倒填 2180 的原因 |
| case 4 两类 HTTP 请求共存（2303） | …/request-http-20261123/cohort-2303/analysis.md（93d11219ec） | 五对：选中类中位差 **+58,616.10 req/s**（配对百分比中位 +296.6018%），选中 p99 中位差 −1.000 ms；**其他类**中位差 +12,645.91 req/s、p99 −0.070 ms（逐对 −0.070/+1.330/−0.240/+0.100/−0.480）；五候选 trusted 2 / 发布恢复 2/2；load1 3.51–13.73。别处增益来自固定两类负载下的共存，不是任意文件的加速 |
| case 5 7.1.8 后文件位置回归（2306/2307） | experiments/case5-verified-view/post718-20261128/analysis.md（bc5b2614b7）、outside-2306/analysis.md（c33c24bf2a） | 同一上游 selftest 在冻结 AOT 镜像上视图外/视图内各跑一次，**两处都 FAIL**：shared_write 文件大小 98,836 / 116,828 B、shared_read 最终偏移 165,200 / 205,348 B，期望均 262,144 B；TAP 0 pass / 2 fail / 0 skip。视图内实际加载 1368 verified，发布恢复 1334/1334、错误 0。两臂单次运行：nginx 11,433.44 / 8,288.99 req/s、PG 762.466072 / 695.783540 TPS，load1 8.46 / 10.88。字节损失差异是竞争结果，**不是视图收益指标** |
| case 2 提案 1794（libbpf） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/next5-idmap-inline/cohort-1794/analysis.md（374f3f3346） | 五对中位 **−1.708308873 s**（对照中位 65.463567180 s 的 −2.610%），按 9b2312e512 的中位规则计入收益 |
| case 2 提案 1860（current_time 查询位） | …/next9-time/analysis.md（374f3f3346） | 五对差 −0.652358035 / +27.935148469 / −10.613190813 / −6.977719676 / +1.069599533 s，中位 **−0.652358035 s**（pair 01、04 更慢保留，无否决）；先前的旧判定已被这次取代、未重跑；10 臂 16 个标量状态全 0；候选发布恢复 1/1、错误 0 |
| case 2 提案 1921（percpu_counter 双侧阈值） | …/next12-counter-two-sided/analysis.md（78289b0587） | 五对差 −23.682980207 / +28.562804560 / −9.216862515 / +38.473939886 / −0.176892355 s，中位 **−0.176892355 s**；10 臂 16 个返回码全 0，五候选 verified 1 / 发布恢复 1/1、错误 0；nginx 超时 128/144 保留；末臂 load1 16.18、run-queue wait 3,331,112.93 ms |
| item 12 上游内存安全修复 40 对（MS031 等） | experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/analysis.md（292a673a6e） | 修复 `patch --batch` 的 `-R` 方向缺陷后，40 对共 80 个半边：**普通拒绝 66 / 普通通过 9 / 符号解析失败 2 / 生产失败 3**；成对：两端都拒 32、两端都过 4、**旧拒新过 1**、旧过新拒 0、两端基础设施失败 1、生产不完整 2。MS031（ext4_group_desc_csum）预检旧新**两端都通过**（83/82 条指令），即不是检出的上游缺陷 |
| 块完成路径（1992/1993/2003 收尾） | …/uc1-specialized/block-index-20261127/analysis.md（c1a20a8413） | 三条限制具名关闭：请求来源作用域（IRQ 走全局 init_mm、BLK_CGROUP 未启用）、`request_queue.mq_ops`→`blk_mq_ops.complete` 缺对象 resolver/install 与寿命、`CONFIG_IO_URING` 未启用（三个 Native 系统调用为 ENOSYS）。guest oracle 4096 查询 0 值错。**未产生候选、未发布、未计时**，原五对未消耗 |
| W2/W3 源码准备与存储缺口 | experiments/usecases/cross-component-policies-20261124/analysis.md（f69e5a2e0f） | 联合改写所需源码用户已列出；W2 的请求截止时间策略缺动态 owner 输入（现存 static-global 与 cached-owner-slot 机制都不提供），W3 的租户 NUMA 放置在这个 UMA 内核里不可测。源码/存储结论，无运行数字 |
| 103 对修复的分组重核（defect 20261128） | experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/analysis.md（11398c714f） | 11-28 的读数：103 对里两端都拒 **26**、两端都过 **11**，其余 66 对至少一侧未定（基础设施/基础设施 28、无记录/无记录 22、不完整/不完整 5、拒/基础设施 9、基础设施/拒 1、不完整/拒 1），**该次读数里没有"拒/通过"对**（11-29 三次重放后改成 1 个，见下）；**11-29 重放分四批、各有一份分类**：批处理读数 `batch-evidence-20261129`（41c2b9fabd，03:17Z）是 **62 双拒 / 17 双过 / 1 拒→过 / 23 对至少一侧未定（46/206 槽无终局判定）、80 对 fully_decided**；离线重放 `offline-evidence-20261129`（cf5f3beebd，04:33Z）把它收紧到 **66 双拒 / 17 双过 / 1 拒→过 / 19 未定、84 对 fully_decided、38/206 槽无终局判定**（`verdict-summary.json` 各自的 `fully_decided`；2455 的 11 个 load 里 2 个返回 137，单对重放 2469 给 27 `adjust_reg_min_max_vals` 两端 −13、2470 单跑 28 仍是 137）；11-28 当时的槽分布是 63 拒、22 过、66 基础设施、44 无记录、11 不完整，即 121 个槽没有终局判定；第四批 `native-formals-evidence-20261129`（4ed5fd3061，13:33Z）再用 2659 的组件输入重判 pair 95 `copy_process` 两端 −13，收紧到 **67 双拒 / 17 双过 / 1 拒→过 / 18 未定、85 对 fully_decided、132 个重放槽里 36 个无终局判定**（记录顶层 `analysis.md` 现以这一批为终稿）；168 个入口变体单列（52 指针来源拒、6 调用结构拒、内存/偏移/栈/其他各 2、22 通过、69 基础设施、11 不完整）。103 对的缺陷归因全部 `unestablished` |
| 释放引导回归（2151） | experiments/obligations/loader-side/callback-release-20261124/release-bootstrap-results/analysis.md（d572e419ea） | 11 段 / 10 次迁移全完成、返回 0；trusted 842；入口发布恢复 **800/800**、操作 36/36，错误 0/0/0；HTTP/Redis 错误 0、8,000 键 0 不符；加载器之后 100 次文件写完整；修复成员在线/回滚 `entry_retire_work` prog8、`entry_release_work` prog6；候选清单在线 842 / 回滚 166（**676 个不再列出**）；3/3 constructor/queue/process 探针与 10/10 release 探针 **EINVAL**，在线/回滚 workqueue 事件 **0/0**。**注册与回归成功不等于其释放函数执行过**，安全早回收与回调执行见证仍 open |
| 2472 退役缺口的输入缺口（本机核对） | experiments/obligations/loader-side/callback-release-20261124/analysis.md（184a700a5d） | Native 2472 用的 producer 2470 包经 2474 留存、2475 转运后已在 Git（2442 个成员、842 个运行时对象），但 **0 个 `.bc`/`.bc.zst`/`.ll`**；692 个 `entries.json.load_ir` 输入全部不在 Git，`missing-ir.csv` 逐条列出；README 明说最终 IR 留在 phobos-vt，该节点离线，故**完整 IR 回调/别名普查无法在本机完成**。主机侧结论：原始回调地址不持有程序引用，RCU 宽限期不撤销它，即 2472 暴露的退役缺口 |
| 上游更新流清单（v7.1.8→v7.2-rc1） | experiments/usecases/update-stream-20261124/analysis.md（73c50b33a3） | 主机侧清单完成：ext4 与 virtio-net 的更新流及其影响的保留组件；CC/LD/AR 0/0/0、guest 0、未复制或构建任何源码树/镜像/内核。**在线实验仍 open**，无运行数字 |
| case 5 视图内函数清单（1622 视图） | experiments/case5-verified-view/view-selection-20261128/analysis.md（a3c5358a9b） | `publication-1622.csv` 把实际 `publication.json` 的 1,368 个 verified 函数与保留定义连接：**1,368 个 verified，1,334 个已发布绑定，34 个未绑定**；overlayfs 覆盖 `ovl_permission`、`ovl_lookup_single`、`ovl_copy_xattr` 等。v7.1.8 后 overlayfs 修复只作**候选**清单（hunk 上下文名不等于改了该定义）；**尚未选定测试**，无 guest、无新镜像。**11-29 `tstamp` 把"为什么跑不起来"拆成不共享的几类**：copy-up 类需要 overlay 根本承载不了的 xattr（上/下层都在 `/service-data` 这个 ext4 上、`# CONFIG_EXT4_FS_SECURITY is not set`，无 `security.*` 处理器，`setxattr` 在 `ovl_copy_xattr` 之前就失败），但**只覆盖空 `security.capability` 那一组**——`1d27da7de3f7` 要 casefold 目录、`323899b4ed23` 要 fanotify 许可监听、`755b5c5c9277` 要返回 `-ERANGE` 的 FUSE 下层、`520ef67f47f6`/`eb644ed5c6d9` 要 index、`025756ee7b47`/`51e7cfbd1051`/`aaed66fadba2` 只要一个 idmapped overlay 挂载；另有单条的 config 缺口：`077ab8985ee2` 要 `CONFIG_UNICODE`、`949f9d8a5580` 要 `index=on` 加一个开始拒绝 `CAP_DAC_READ_SEARCH` 的 LSM、`7eb84d54fac5` 要 `CONFIG_DEBUG_FS` |
| 自改内核全内核构建环（linux-kernel-agent 20261127） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/analysis.md（b86656c76d） | 首次 profile 2049 采样 114.33 s 后中断（3,620 RIP、1,254 个内核符号解出，`sampling_valid=false`）；修正后 2085 覆盖整个 BUILD 窗口（1,628 轮 / 6,512 RIP、1,595 个内核符号，有效）。**7 个新源码提案：5 个普通拒绝、2 个五对完跑且候选更慢**（page-zero-bulk-memset 中位 **+19.257882332 s**、page-zero-word8 中位 **+7.360024626 s**）。首个 profile 锚点 2026-11-27T12:52:56.768135562Z 起**尚无首个完整较短任务时间组**；`kernel_init_pages` 106/1,254 为最高任务可调用符号（2.93% 全部样本）。复用 1508/1510 clockevent 包做首个全内核五对，准备就绪、未计时 |
| case 2 服务侧 tcp_poll（1903） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/verify-service-tcp-poll-20261126/analysis.md（4bb9b583b4） | 五对 nginx p99 差（候选−同轮对照）+390 / −981.28 / −370 / −87.8 / +218.26 ms，中位 **−87.8 ms**，按 9b2312e512 **配对差中位为负**；10/10 臂、5/5 对返回 0，五阶段字节完整性与五次发布恢复全过；nginx 超时 195/106；候选终值 2,039.4 req/s、p99 1,090 ms，Redis SET/GET p99 83.839/69.631 ms，PG 52.937558 TPS、p99 1928.676 ms。**trusted 1 / verified 0**：普通验证在第 100 条指令以 −13 拒绝（`rcu_untrusted_ptr_or_null_`），是未验证的服务侧收益，不是已验证安全的收益 |
| case 2 符号折叠提案（1896/1897） | …/next11-counter/analysis.md（1f778f88a6） | `abs(count+amount)` 的无符号折叠**生成了与重编原版完全相同的可执行 BPF 字节**，绑定前后都相同；**发布前即发现与重编原版字节相同，未进计时队列**，候选任务时间/服务 p99/完整性**未测**；1897 仍有 36 条原始站点前提未决，字节相等不等于源码等价证明；首个完整较短任务时间组仍为 null |
| case 2 提案 1875 逐对（libbpf 五对原始队列） | …/next10-idmap-count1/cohort-1875/analysis.md（b1f8b29d76） | 逐对 task time 差 **+90.222954256 / −36.501242613 / −55.288780249 / +22.143384435 / −16.950225115 s**，中位 **−16.950225115 s**，3/5 更快、2/5 更慢；按 9b2312e512 只取中位判 **配对差中位为负**（无"五对全快"、无量级、无 host-load 门）；10 臂 build/ELF/validation 全 0、16 个返回码全 0；五候选 verified 1 / linked-restored 1/1、错误 0；nginx 超时 170/59 与逐对 load1 一并保留 |
| case 4 P1 mballoc 十格队列的终局（1675/1680/1611–1613/2261 汇总） | experiments/usecases/mballoc-policy-20261124/analysis.md（693995ca44） | 授权的十格 PostgreSQL 队列**终局为 incomplete**：十格都有终局尝试，但只有 pair 00/01 完整，原计划五对的**完整计时与校验观测缺失**；`02-r4` 的 `pg_amcheck` 0 与发布恢复 1/1 不等于全部完整性（撤前/撤后 phase integrity 为 1，两个 HTTP 探针 Connection refused，Redis 字节一致），原因是该服务数据盘配置没有 `hold_services` 等待、nginx 在 30 s wrk 后退出。事后命名缺陷修好的 2261/2262 十臂五对已在上表 |
| 修正释放组件 2294 本身（只读加载证据） | …/release-2294/analysis.md（8c8199e2aa） | 源码 `8916a0f05c`，单组件 producer 2294 产出一个 trusted `entry_alloc` 根：ELF 含两个私有回调，load IR 定义二者，`entry_alloc` 存**直接函数引用**、这两个 helper 的 Native 地址重定位为 0。**未重建镜像/内核/Native/编译器/验证器/JIT**。2295 用原 2470 包跑原协议（11 段/10 迁移/30 s，15:02:29–15:33:04 UTC，返回 0，`release-2294/run-2295/analysis.md`，8c8199e2aa），三份快照里全局 trusted 修复 prog 6 / link 1 都保持发布，回滚后 800 个候选仍在、42 个消失，**物理回收字节数未知**；入口 800/800、操作 36/36、错误 0/0/0、25 次构建全返回 0、16 路客户端无错误、8,000 键一致、全轮最大响应间隔 4,776.904390 ms（记录写明不是内核暂停）；114 个完整回调三元组分布在 11 个工作地址上，10 次 release 探针与 3 次构造/队列/执行探针全部 EINVAL，所以**私有 release worker 的执行没有被直接追踪**；100 次见证写完成，但**只有 7 次回调队列能与写入 PID/时间唯一对应** |
| case 2 中位规则重判 30 次提交（9b2312e512） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/analysis.md（374f3f3346） | lane 自加的一致/量级/确认三道门从未获批；按操作员记录 9b2312e512 改用"本轮自身指标的中位配对差有利 + 完整性/发布恢复通过"重判全部 30 次构建提交（`case2-cohort-rejudgement`，**未重跑**）。qualifying 为 **1623、1794、1860、1875、1921** 五组 build（`case2-cohort-rejudgement.csv`；1624 另报中位差 +0.303292494 s；同表里 1903 的 nginx p99 中位差 −87.8 ms，是另一指标的组）；回溯最早合格完成点 1623 = 2026-11-25T03:25:42.965302738Z，距 producer 1452 为 **25,777.788270558 s**；1737/1739/1740/1741 与 W2 的 1701 均有原始配对时间列（见 §九逐 job 数字）；其 build 作用域未执行候选，1701 另有 publication.rc 1，所以时间列与候选执行状态分别报告。决定记录是 `case2-result.md` |
| 上游更新流在运行中的应用里按提交顺序上线（2317 + 2324） | experiments/usecases/update-stream-20261124/continuous-20261128/analysis.md（5b213534b9，f79647c6ac） | **两条流，同一冻结 Native/c642、2 GiB/4 vCPU、连续 HTTP/Redis/PG 客户端。** (a) 2317：14 个 30 s 窗口，12 个记录中 **11 个至少 1 个在线 text entry 被选中（91.67%）**、4 个全部产出上线（33.33%），19 trusted / 0 verified；逐步策略系统调用 0.062191–3.647284 ms、中位 **0.169314 ms**。(b) 11-28 的 2324（trial 1795892528945381511；job 号与 11-23 virtio 十对复用）：79 个提交 / 103 个函数、81 个 30 s 窗口，**34/79（43.04%）至少 1 个新 text entry 上线、32（40.51%）全部产出上线、31（39.24%）全部加载无失败**；不相交划分 31 干净 / 1 text 完整但 table-only 兄弟失败 / 2 部分 / 26 无任何新 text entry 可用 / 1 仅 table-only / 18 无包；44 次 trusted / 0 verified 加载、跨 35 个 staged 版本；每步策略系统调用 0.064501–14.338387 ms、中位 **0.195825 ms**。两流共同：`release_task`/`lock_task_sighand`（窗口 36）与 `zap_other_threads`（窗口 27）修复后重新上线；PG 1,115,984 笔事务 0 失败、pg_amcheck 0、8,000 键 0 不符、HTTP 连续性失败 0；最终选择更新与 detach 都返回 0。 |
## 2026-11-29 结果（DATA，同一读法）

读法同上：每条一行，数字取自括号里的记录文件，提交是本仓发布该记录的提交。

| 项 | 记录与提交 | 数字 |
|---|---|---|
| 静默阶段与 PCP 写入者的分诊（2385 / 2387 / 2388 / 2389–2390 / 2391） | experiments/perf/realtime/will-20261124/ros2-qualify-native-r3-fault.md（4a6db90db2、c06b9f06f5、405116d8cf、e33efb7787、e7ebb86367、7ca0c02914） | **2385**（1795909069526447366，600 s 上限到期，返回 1）：一次停 CPU 快照成功，`snapshot_functions` 只有 `default_idle+0x12: 4`（四核全空转），`snapshot_frame_count` 0，无探针/断点、无完成标记；记录自限"四核空转不能指明等待的发布者、分配器破坏者或锁环，也没有已保存的非活动任务栈"。**2387** 在 `pin_vcpus` 的 QMP `qmp_capabilities` 握手处超时（47.515 s，返回 1），连 Linux 版本记录都没有。**2388**（1795910128965953586，601.040 s，返回 1）：快照走 61 个进程 leader 回到 `init_task`、未到 512 上限；两个用户任务睡在 `__schedule+0x654 / schedule+0x50 / rwsem_down_write_slowpath+0x253`；两份栈里都有 Native `down_write+0x2e`、`ebpfos_ptview_bind+0x3d`、`task_rule_resolve+0x94`，记录明说这些更深的字是**候选、不是完整 unwind**。**机制**：产出的 `rule_bind_view` `load.bc` 在自有 `down_write` 旁仍保留对 `ebpfos_ptview_bind` / `ebpfos_ptview_mm_retain` 的外部 `.ksyms` 声明，而冻结的 Native bind 自己取 `mmap_lock`，于是调用方加的外层锁**递归获取同一把非递归 rwsem**；五个根一起发布**没有**让编译出的调用方改用无锁 bind。记录自限：这是与该快照**一致**的具体组件调用闭包缺陷，**不是**对更早 PCP 写入者的认定。修复方向记录写为"经现有 provider importer 把拟议被调用者打进拟议调用方，单靠分别发布根闭不上这些 Native 边界"。**2389/2390**（6624a49f02、120ab3a3c3，各返回 0）：2390 的 `selected_request_matches` true。**2391** 00:11:44 于 e7ebb86367 启动、00:19:02 返回 1 / **438.407 s**：首个计划臂到达 1,020 条 JIT 定义记录与 loop 的 514 entry 发布（528,352,011 ns），随后在 Native `__rmqueue_pcplist+0x7eb` 故障；**故障栈明确含编译后的 `bpf_prog_ebpfos_ptview_bind+0x2a6` 与 `bpf_prog_ebpfos_rule_bind_view+0x154`（经 `task_rule_resolve+0x94`）**，即修正后的组件调用闭包（越过 2388 的递归 Native-bind 锁缺陷）真的执行了，但不修更早的 PCP 破坏（分配仍摘掉一个中毒节点）；串口 236,783 B / 3,839 行、无完成标记、无最终 bootstrap receipt，两条 RIP 不算两次独立破坏，峰值 PSS 1,839,263,744 B 未超预算；**0 个计时臂完成，无 deadline/p99/interval/TPS 结果**。 |
| 具名故障修复后重跑（2354 / 2355） | experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md（cd8ab7a5b0、b105d63eae） | 2354 一次跑（1795900753666485109，11-28 23:45:48→11-29 00:18:11 UTC），reader 2355 同一 run；冻结 c642、2 GiB / 4 vCPU、14 个 30 s 窗口。**同一 12 个记录：至少 1 个 live text entry **2/12**（2317 是 11/12），全部产出上线 **0/12**（2317 是 4/12），最终累积 text 目标 25**（2317 是 4）；stages 01–16 无选中 entry，17/18 各 25/28。12 个 loader 回执全部 returncode 1；逐对象加载许多兄弟成功（首 stage 90 个 load / 14 失败），但记录明说"成功不等于发布"。应用照常通过（PostgreSQL **578,429** 行 vs 2317 的 200,179、8,000 个键 0 不符、无 HTTP 中断），不作性能结论；**每次策略选择的系统调用 0.145902 / 0.251564 / 5.603364 ms（min/中位/max，2317 是 0.062191 / 0.169314 / 3.647284，即这次反而慢了、不是变快）**。记录结论："记录适用性回退"，成因（缺字面符号、不支持变参如 `__ext4_error_inode`、`init_once.20843` 缺失、buffer API 断层）未完全确定。 |
| 12 版本一次性命名故障流（2489） | experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md、output-alias-control.json（8d6468b76b、b8c506361c） | 04:36 提交、04:42:29 结束，**controller 返回 137、`passed=false`**：最终图没构造、live 策略没选中；Native guest 在 image-link 分配时两次 OOM 杀掉 Python holder/controller，host 峰值 PSS 2,820,482,048 B（12 GiB 预算内）；保留的是 **5 个 staged 记录、不是 5 个应用**；fork 出的 holder 沿用变化中的父堆，RSS 依次 19.28/175.82/197.63/208.38/158.00 MB。stage 08/09/10 的最早失败还暴露一个**独立的 producer 别名 bug**：不同保留 `load_ir` 模块共用 `emitted-0.o`（stage10 还共用 `emitted-1.o`），对象里有 `init_once` 而旧 `__ext4_error` 计划行仍指向它；修法是既有增量 binder 继续越过 `bound-N`/`emitted-N` 逻辑对象名及其常量池 sidecar，只重绑共享同一被覆盖输出的 entry，走原有绑定/发射/打包函数、不进 Source 前端也不重建镜像；focused 控制 **2493**（pass，覆盖 failed/shared-holder 重试与无池保留输出编号）通过；别名修复 **2494** 在 `e0e87cd090` 上跑七条清单记录后**仍返回 1**（04:53:33）：08/09/10/11/12 有完成记录、01/04 不需要，stage13 的普查要 `source/component-22/component-0.package.bc` 里的 `ext4_get_fc_inode_loc`，该目录现在装的是 `ext4_fc_update_stats`，当前目录把前者编到 **27**——**一次增量目录插入改了 component 序号，却没重跑那些保留 `load_ir` 仍指向旧序号的未变组**，记录定性为 producer 目录依赖故障、不是不支持函数也不是 guest 结果；修法是共享重试选择器把"保留 entry 的 `component-N` load_ir 目录属于当前目录里另一 component"也算进来（56f5b38c9b），既有控制用一次目录插入/重排加无关组与 Native 例外做见证，**host dry 检出 stage12 移了 32 组、13/14 各 16 组、16 移 17 组、17/18 各 11 组**，其余已完成 stage 不需要；目录修复排在别名修复前、走同一编译器/binder，全部还原的已闭合输入在下一个 guest 前会重新压缩；focused 控制 **2495** 在这次扩展后返回 0，**2496**（04:57:31 起，同一 12 GiB、两个 stage worker，提交 56f5b38c9b）先重组移位的组再修剩余别名，CLI dry 返回 0——**这一 checkpoint 没有新的整 guest 或计时队列**；之后 2496 在 coordinator 的存储暂停点上**是 Paused，但它的 producer 进程已变 zombie，`repair-result.json` 有 12 条 stage 记录、producer 失败 0（11 条 `projected`、**stage-18 的提交 `cf3c71eed0b7c089f96905fdfe3cec994737f24f` 一条 `patch_did_not_apply`**，仍留在清单里；`update-stream-20261124/analysis.md` 把它与其它几条一起列为 unresolved hunk，`continuous-20261128/ext4-2317/initial-reader-stream-entries.csv` 有它的整行提交号）**——恢复它不会在那个进程里再跑一个 stage，只有队列包装还在收它的退出码；**2497 的压缩先以 MemoryError 失败**（`gzip.compress` 把多 GB 的 `previous-runs` 整个缓冲），原件未损；共享的 gzip 保留改成按 1 MiB 分块流式读、字节仍无损，每个 stream stage 结束时就地压缩自己闭合的 `.bc/.o` 与早先尝试的归档、所有 stage worker join 后再压缩共享 Native 输入，开放/映射中的输入由既有 inode 判定跳过；**2499 用流式 gzip 返回 0**：只剩四个大归档被处理，**5,876,040,314 → 5,867,538,923 B**（大部分内容本已压缩），每个完成文件的原始大小记录由其 worker 在返回前写出、记录流保持到所有 worker 结束，使一个早期失败的多 GB 项不再遮挡后面成功的压缩记录；恢复 2496 前 host 观察到 12 条 producer 记录全完成、0 个待重试组件、0 个剩余输出别名、producer PID 1457390 是 zombie/wait_status 0，dry CLI 12 条 0 重绑、剩余产出 0 B（<2 GB 预算），可用空间 26,446,495,744 B；**2496 随即用既有 queue client 恢复并 05:27:09 返回 0**，12 个版本仍 0 producer 失败、entry 数（90/92/98/98/100/100/105/105/107/108/112/112）**每一条都不低于**保存下来的 2317 基线，但记录没说是相等，恢复后可用 26,439,118,848 B（约 24.62 GiB，`df` 25G），可选的 footer 清点被中止、其部分 raw CSV 保留并明确标为不完整、不用于预算或压缩完成度结论；**修好的清单随即交给 2503 跑整 guest**（trial 1795930051607417678，host CLI dry 返回 0，Native / 单次启动 / 30 s 窗口 / 最终回滚都不变），**2503 05:39:40 返回 1（`failure-summary.json`）：guest 内 OOM 杀掉 Python controller（166,412 KiB 匿名 RSS），串口只有一条 `bootstrap_begin`、**0 次策略更新**，`segment-loader.rc` 137，`tar: short read` 使组件归档不完整（`RT_COMPONENT_ARCHIVE_ERROR 1`，host 抛 "guest output archive failed; raw serial/archive retained"）**；保留的 tar 完整前缀只恢复到 OOM 证据（unevictable 176,209 页、slab_unreclaimable 156,087、active_anon 7,601、inactive_anon 90,353），读回作业 2504 因依赖失败没有执行；**USECASE 随即以 4 GiB 地址空间限制重提 2506（同一修好清单）与读回 2507**；**2506 也返回 `passed=false`（controller 仍 137、`upgrade_executed=false`），但 guest 内留下 11 个分段发布，前 9 个真的发了**（`result.json.gz`、`guest/stream-*/publication.json`）：stream-0…5 返回 0、Linked entry 90/92/97/97/99/99、程序全 trusted 90–100，stream-6/7 返回 **−22**（234 个 pipeline bug），stream-8 返回 0 但 621 个 bug，stream-9/10 **`publication_attempted=false`**、linked 0、40/42 个程序；记录的终局（`named-repair-20261128/evidence-memory-rerun/failure-summary.json`，5ff1b21c67）是 **06:03:58 返回 137、`complete=false`、宾客归档完整、0 次策略迁移、10 个 step 记录 / 8 个 staged 记录**；控制器订的阶段是 stage-01/04/08/09/10/11/12/13/14/16，`selections`、`staging` 都是 0；证据压缩把每步 24–26 MB 收到 1.8–2.0 MB（整次 244,457,355 → 18,741,443 B），最后一个观测快照仍持有 **892 个程序 / 487 个 BTF 对象**，记录还点名一个新缺的 Native provider（`ext4_get_inode_loc_noio`），读回 2507 因依赖失败未执行；别名修复在 2496（05:27:09 UTC，返回 0，12 个版本 0 producer 失败、entry 数 90/92/98/98/100/100/105/105/107/108/112/112）后，2503 的 KVM 仍只到 `bootstrap_begin`（05:39:40 返回 1、segment-loader 137、Native OOM 前缀），2506 才以 137 收尾——**host 打包已修好、guest 仍无一次可用整体结果**；`adjacent-pairs.csv` 52 槽仍全空；记录的故障名是"累计的未压缩 RAM 证据与整份 receipt 解析 + 失败 controller 导出时孤儿 staging loader 写盘"，所以这 12 条在本次仍没有一次可用的整体结果（0/12 应用完成）；留下的 `adjacent-pairs.csv` 有 52 个配对槽、**一个都没填** |
| 停止 ring 的观测（2403 + 2409） | experiments/perf/realtime/will-20261124/component/recording-results/stopped-rings-run-2403/summary.json（a14af9b1bf、b68146c9e2） | 2403（1795912475975600459）547.150 s、返回 1，串口 4,327 行 / 312,351 B、0 完成标记；**RIP 落在 `__get_pfnblock_flags_mask+0x44`（2 次）与 `default_idle+0x12`（1 次）**，与 2391 的 `__rmqueue_pcplist+0x7eb` 不是同一处；快照 CPU0 在串口输出、三核空转。**20 个 ring 全部在页表读取前失败**（`ring_owners` 记 20 ring / 0 owner / 72 task，`ring_errors` 每个 CPU 的 `perf_ring_error` 都报 78）：按 PID 查 72 个 leader 找不到被报的 PID 78，恢复 0 个 pending 字节；记录明说这**不能区分 PID 空间错配与观测者已退出/unlink，也不指认更早的破坏者**。2409（1795913087909642565）0.731 s 返回 0，解 785,672 B、0 丢失、42 分配、0 free、before/after refill **各 1,534**、0 个已交付畸形 unlink。后续观测改为由进程名 `ptview-perf` 对 `task_struct.comm` 留存真实 task 指针/KPID/mm，并用 `MAP_POPULATE`（f4bed4becf）。**2412（1795913389361476878，531.613 s，返回 1）跑了这一次**：观测进程成功把 PID 79 命名为 `ptview-perf`，20 个 raw ring 已注册，但随后在装 linked-free 表达式时 `ValueError: ioctl string arg too long`（`fcntl.ioctl` 的不可变 bytes 实参）退出——发生在 20 个 ring 注册之后、global ready 之前；停止遍历回到 init、73 个 leader 里找不到具名 owner，20 个 ring 全失败、0 pending 字节。**记录明说这个具体退出解释本次缺 owner，不必用 PID 空间解释，但不建立 2403 的退出原因**；同次 reader 2413（1795913975387419250）0.713 s 返回 0，解 98,728 B、0 丢失、229 分配、0 free、before/after refill **各 46**、0 畸形 unlink。修复是把完整 perf 过滤表达式经可变 ioctl 缓冲传入（52c3912069）。**2414/2418 跑了修复后的这一对**（2414 诊断 601.834 s 返回 1，串口 4,462 行 / 331,217 B，0 完成标记）：可变缓冲注册**到达全部 24 个 RAW ring 与 ready**（`ioctl_length_exception:false`），4 个 linked-free ring 也注册；快照 owner 匹配走到 `pgd` 却失败（直接成员读取漏了匿名容器的 `pgd` 104），所以 0 个停止 ring 字节被读；解码全部 **2,314,528,808 B、7,285 丢失记录、18,512 分配、0 free、4,165,293 before / 4,104,018 after refill**，**直接观察到 1 个畸形首节点 unlink**（CPU3、`__rmqueue_pcplist+0x7eb`，prev 指向另一页的链节点、next 指向不同页节点，链 `new_slab+0x8f → ___slab_alloc+0x183 → kmem_cache_alloc_noprof+0x18 → do_getname+0x29 → do_sys_openat2+0x3e`）；同页 348 before / 349 after 中 0 个异常插入形状，最后一对在故障 head 前 7,437,528.063 / 7,437,525.773 µs（正常插入）。**记录明说这不指认破坏者、不建立丢失期间无活动、不构成分配器修复**；`snapshot_error:"'pgd'"` 与 7,285 丢失记录是这一对的剩余缺口（9b69c518f1）。**2421 跑了 pgd 修复后的这一对**（1795914808879343256，601.678 s 返回 1，撞原 600 s 上限，1,295 行串口、0 完成/故障记录）：24 个 ring 与 ready 都出现，但**没有故障/停顿触发快照，所以没有验证 pgd 修复后的停止 ring 读取**；reader 2427 因缺参数失败，改正的 2428 在 2.536 s 内解完 204,369,368 B（2,015 分配、0 free、361,714/355,802 refill、606 丢失、**0 畸形 unlink**）——记录明说零样本与诊断超时不构成修复，下一步改为直接针对已观测的 stale-head 传播做"按调用方 head 摘除"的修复单元（`pcp-head-unlink.c`），**原始破坏性写入仍未找到**（90d2376544）。**2435 跑了这个修复臂**（1795916559540395500，469.697 s 返回 1）：首个 workload 臂报 514 个 linked loop entry、233.016618 ms 发布，随后在 `__get_pfnblock_flags_mask+0x44` panic（栈经 `free_pcppages_bulk+0xe2` / `free_frozen_page_commit+0x1e3` / `__free_frozen_pages+0x1bd` / `tlb_remove_table_rcu+0x6f`，RCU softirq；被打断的任务在 `may_open+0x1a`），**head 摘除没有移开阻塞点**，无计时、无完成标记、六 root 只算准备证据；记录明说这是失败的修复尝试、不重放未改动臂，新故障把"RCU 释放页的 PCP 排空"列为下一个来源/调用边界调查方向、仍不指认最初的破坏性写入（f6ce31f7bb）。 |
| 配对 refill 观测（2393 诊断 + 2395 解码 + 2392 独立对照） | experiments/perf/realtime/will-20261124/component/recording-results/linked-refill-run-2393/summary.json（eaeda1fcd6、a14af9b1bf） | 2393（1795911806080167681）305.502 s、返回 1、串口 4,215 行 / 283,096 B，`__rmqueue_pcplist+0x7eb` 4 条 RIP，**0 完成臂、0 完成标记**；修正激活点后 refill 探针首次交付 **1,023 before / 945 after**（2371 是 0），四个 CPU 上两种 refill 过滤都 4/4 打开；**linked-free 注册仍未完成、global ready 缺席**。2395（1795912148864768081）0.706 s 返回 0，解码全部 **420,976 B、0 丢失记录、19 次分配、0 次 free、0 个已交付畸形 unlink**。2392（1795911104346469960）620.783 s 外层 0 但内层 guest 返回 1，**10 个正常结果与 10 份 site 报告全部 open**。记录自限：**0 个已交付畸形事件不等于故障点处没有**——collector 停止时记录可能还留在 guest perf ring 里；这需要直接观测未交付尾部，**不是分配器修复，也无新作用域性能**。 |
| 构建 cgroup 的内核热点（2434） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/build-task-profile-20261129/analysis.md（1d2cd9c678） | 2434（1795916433524284139）一次诊断、不发布组件：2,604 轮寄存器采样 / 10,416 个全 vCPU 样本，2,488 个符号化、2,348 个带 cgroup 关联；**build cgroup 73 占 903 个**，`kernel_init_pages` 297、`cc1` 的 `prep_new_page → kernel_init_pages` 285；BUILD 窗口 405.040597 s、QMP 观测开销 143.846870 s——**开销使它与 2085/2397 的计时不可比**，只能作诊断 |
| head 摘除修复臂与它的身份（2435） | experiments/perf/realtime/will-20261124/ros2-qualify-native-r3-fault.md（f6ce31f7bb、cca5c07be1） | 2435（1795916559540395500）469.697 s、返回 1：首个臂 514 个 linked loop entry / 233.016618 ms 发布后在 `__get_pfnblock_flags_mask+0x44` panic（`free_pcppages_bulk+0xe2` → `free_frozen_page_commit+0x1e3` → `__free_frozen_pages+0x1bd` → `tlb_remove_table_rcu+0x6f`）。02:14 定位：R12 = 冻结镜像 `pgd_list`（`0xffffffff8201ee10`）、RBP = 其减 8，`ptdesc.pt_list` 与 `page.pcp_list` 在偏移 8 重叠——**非页描述符是 `pgd_list`−8，不是另一个 PCP head**；不确立所有权跨越、漏掉的 PGD 析构或最初的 store |
| 同一故障重犯与 LTO 缺口（2453） | experiments/perf/realtime/will-20261124/component/decision-retain-results.csv、callback-text-scoped-run-2453/summary.json（a59eb675f2） | 2453（02:42:01 UTC 结束）666.812 s、返回 1，峰值 PSS 1,968,619,520 B 未超 8 GiB 参考；只试 `00-native-workloads`、无一臂完成，514 个 linked loop entry / 686.529759 ms 发布后仍在同一 `__get_pfnblock_flags_mask+0x44`，两组保留寄存器再次选 `pgd_list`，被打断上下文 `default_idle+0x12`。`CONFIG_LTO_CLANG_FULL` 下 `bpf_operations_visit_changes+0x48..0x6b` 已内联旧 `ebpfos_ptview_pointer_change`，**替换 helper 文本改不到该调用者** |
| operation 文本的来源缺陷（cb404c6148 源审） | experiments/perf/realtime/will-20261124/component/operation-text.c、ros2-qualify-native-r3-fault.md（cb404c6148） | 源审指出**地址来源缺陷**：提议的 operation visitor 在收集时重读**活的原数据槽**，把那个可变值当作不可变的可执行体去 patch，与 component 已用的稳定源身份不同；CPA 观测只证明请求地址非法，没追到产生它的那一次读。改法是用程序根 BTF 里已有的 `component.entry/` 标签解析已有 Native 符号、传局部副本给同一指针变更编码器；选择、目标字节、所有权、错误与收集器布局不变。同批探测：**339 个保留 operation 对象/程序记录、在 53 个对象里，每条恰好一个 `component.entry/` 标签且等于逻辑可调用名；268 个不同名字全部解析到唯一非零 Native FUNC 符号**——记录明说这是输入/传输事实，不是覆盖或执行结果；**2491（1b405a0667，host，10.664 s，rc 0，峰值 PSS 559,684,608 B）把它编出来**：`original_table_slot_reread=false`，四个重定位都在（BTF 类型 0x4b8、decl_tag 0x4e8、symbol 0x500、pointer_change 0x548），源地址走栈偏移 −8；同时复核保留输入 **339 条对象-程序记录 / 53 个对象 / 268 个可调用名，0 条缺单一 `component.entry/` 标签、0 个标签与逻辑名不符、0 个名字没有唯一非零 Native FUNC**（这组数出自 `ros2-qualify-native-r3-fault.md:3482-3487`；另一份 `will-20261124/analysis.md:145` 的 527 是 609 个存储站点行里的 operation 字段数，不是同一计数，不再并列）；记录边界写明这只是编译与输入事实，CPA 故障是否被真正修好仍未证明。**2492**（trial 1795927662075196788，04:47:42 起）是它的 scoped 40 臂运行，选择与 2487 只差原始输出目录；**05:05 时第一个 workload 臂 `00-native-workloads` 已完成**：ROS2 八个服务全 rc 0、`forward_position_controller`/`joint_state_broadcaster` 都 active、53 个 linked 与 53 个 restored 操作，但其 `publication_rc=-2`、`pipeline_findings=150`、tier 是 **1,020 trusted / 0 verified**，同臂 `timing_usable=false`；**2492 结束时（六个完成臂：cycle 0 的四臂，加 cycle 1 的 01-aot-process、01-aot-workloads）这些字段逐项相同**：`publication.returncode=-2` 但 `publication_error=0`、`restoration_error=0`，853 个 entry 全部 linked 与 restored、53 张操作表全部 linked 与 restored，差异只在**程序层 1,020 个已加载程序都是 trusted、0 个 verified**，以及聚合返回码被 **150 个 `pipeline_bugs`** 拉成 −2；`timing_usable` 六个臂都是 false，同一批里函数层是 1,605 verified（`function_counts`）；PG TPS 各臂 340.71 / 659.06 / 398.12 / 599.16 / 441.02 仅作观测；**2492 已在 05:40:12 结束：返回 1、3,150.096 s、峰值 PSS 2,516,856,832 B（8 GiB 参考之内），六个原始臂完成**；第七个被尝试的臂 `01-native-process` 在 host `pin_vcpus` 读 `qmp_capabilities` 回复时 TimeoutError，串口 264 B / 8 行、无任何应用或完成标记，没有 metrics 与 guest 导出，**该臂不重跑**（续跑把它记作 `retained_incomplete`，与续跑时新出现的异常分开计）；驱动缺陷是一个基础设施异常就退出了整个 scope 循环、留下 33 个原始臂未尝试（新的 `--resume-after-arm` 只续这 33 个，属于同一cohort）；**`01-aot-workloads` 在这些发布字段上也相同，但主机 vCPU 等待是 51,336.8 ms（其余五臂 1,784–2,613 ms）、PG TPS 只有 121.46**，同时 `timing_usable` 仍是 false，**续跑（2508，源提交 144c2be259）只补原来未尝试的臂**：表里现在有 **36 行有数字、4 行空**（都只带 `infrastructure_error` 和 `runner: 1`、无指标：`01-native-process` 记 `retained_incomplete`（原始 33 臂里那个未重跑的），`01-native-workloads`、`03-aot-process`、`08-native-workloads` 记 `TimeoutError`；记录只说这四个臂都在 host `pin_vcpus`/QMP 回复读时失败、各自 264 B 八行串口无应用或计时标记，没有 guest 导出，不区分是哪个 guest 阶段）——续跑补出的 30 个已完成臂（cycle 2 四臂、cycle 3 三臂、cycle 4 四臂、cycle 5 四臂、cycle 6 四臂、cycle 7 四臂、cycle 8 三个有数字、cycle 9 四臂（native-process、native-workloads、aot-process、aot-workloads）；且 cycle 8 的 08-native-workloads 启动超时）在发布字段上与前六臂**逐项一致**（`publication_rc=-2`、150 bugs、853 entry、53 表、1,020 trusted / 0 verified），`timing_usable` 全 false；按 `scope-windows.csv` 的行序（cycle 0 native-workloads 起，同一行给出的两个数就是同一臂）PG TPS 340.71 / 659.06 / 398.12 / 599.16 / 441.02 / 121.46 / 545.36 / 364.04 / 585.38 / 132.69 / 411.48 / 514.57 / 464.23 / 290.27 / 383.3 / 354.79 / 327.13 / 370.08 / 392.97 / 391.09 / 396.33 / 346 / 407.55 / 462.78 / 378.56 / 136.34 / 135.89 / 113.11 / 152.98 / 562.04 / 488.33 / 195.54 / 464.89 / 34.73 / 40.28 / 101.47、host 等待 1,801.8 / 1,784.4 / 2,244.5 / 2,049.1 / 2,613.2 / 51,336.8 / 4,052.4 / 13,056.2 / 1,963.6 / 4,726.4 / 2,205.4 / 4,465.4 / 3,264.9 / 3,863.5 / 2,690.7 / 1,917.5 / 2,100.2 / 1,957.8 / 1,980.4 / 2,043.0 / 2,232.6 / 2,153.1 / 2,214.1 / 1,726.1 / 2,184.6 / 52,345.0 / 58,195.8 / 58,291.0 / 52,496.3 / 2,226.8 / 2,058.4 / 50,906.4 / 2,052.1 / 123,800.5 / 102,848.3 / 81,754.4 ms；两个列表等长 36，第 k 项同属一臂（末尾两项 `40.28 / 101.47` 与 `102,848.3 / 81,754.4` 是 cycle 9 的 native-process 与 native-workloads）——其中**两臂的位置观测是 `[0.0]`**：`09-aot-workloads` 与 cycle 9 的 `09-native-workloads`（其余 34 臂 `[1.0]`），两臂都只是**一个观测点**，不据此推广成规律；`09-aot-workloads` 的 PG p99 4,854.8 ms、host 等待 123,800.5 ms 是全表最高，`commands_completed` 仍 true、两个 controller 都 active、状态观察器返回 0，但 `reported_joint_state_rates_hz` 是**空列表**、`max_reported_state_delivery_gap_ms` 为 null、`max_logged_overrun_loop_ms` 2,446.66 ms；`09-native-workloads` 的状态速率是 434.774 Hz、最大间隔 17 ms、overrun 174.42 ms（PG TPS 101.47）——位置观测与状态速率观测是两组不同的量，不假设因果；**2508（源提交 144c2be259）把 40 臂各试一次：36 个完成（30 本次 + 2492 复用 6），3 个在 host QMP 读时失败，1 个 `retained_incomplete`**（表 40 行：36 有数字 + 4 空），**没有臂被重跑**；**同 lane 的 2443（anon-map-populate 五对，`anon-map-populate-20261129/analysis.md`）** 记录：02:01:48–02:56:33 跑完，中位差 **+32.878661572 s**（五对 −111.067009 / +9.955405 / +139.058105 / +87.419617 / +32.878662）、**逐对候选÷对照比值中位 1.174666882**（每对的 candidate/control 再取中位；对照÷候选是 0.851305。与"两组中位之比"1.1965 不是同一个量），按预写的"中位差 < 0 才计收益"规则，候选侧更慢。十臂 build/ELF/负载校验与 16 项保留状态全 0，五个候选都 trusted 1 / verified 0、发布恢复 1/1、0 错误；nginx 超时对照 32 / 候选 47（其余指标全 0）；候选 p99 136.6–1350 ms、对照 24.54–318.03 ms（整臂服务分位，不是发布停顿）；对照/候选中位最大子进程 RSS 168,808/172,888 KiB，中位子进程 system CPU 对照/候选 63.422477/80.801910 s、user CPU 对照/候选 243.044216/281.646339 s——记录明说这些是描述性分位、不是配对判定量也不作因果分解；2443 五对的 load1 **17.19–42.05**、运行队列等待 **4,126–671,920 ms**（`cohort/arms.csv`，十臂）；2508 已填 36 臂自己的 load1 4.26–26.35、运行队列等待 1,726–123,801 ms（`scope-windows.csv`）。两者都是共享主机，只作观测。普通/站点对照 2444/2446 返回 0（`controls-summary.json`，`publication_gate=false`）——**原版 entry verified、原版站点 0 失败 / 0 待定**；**候选 −13 拒**（`R2 invalid mem access 'ptr_or_null_'`）、**候选站点 1 失败 / 83 待定**，**不决定发布** |
| 匿名映射填充五对（2443，已跑满） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/anon-map-populate-20261129/plan.md、controls-summary.json（70e0c887e8） | 2443（1795917707541631684，02:01:48 起）`vm_mmap_pgoff` 五对**已跑满 10 臂，build/ELF/校验/返回码全 0**；记录已写 `analysis.md`：02:01:48–02:56:33 跑完，中位差 **+32.878661572 s**（五对 −111.067009 / +9.955405 / +139.058105 / +87.419617 / +32.878662）、**逐对候选÷对照比值中位 1.174666882**（每对的 candidate/control 再取中位；对照÷候选是 0.851305。与"两组中位之比"1.1965 不是同一个量），按预写的"中位差 < 0 才计收益"规则，候选侧更慢。十臂 build/ELF/负载校验与 16 项保留状态全 0，五个候选都 trusted 1 / verified 0、发布恢复 1/1、0 错误；nginx 超时对照 32 / 候选 47（其余指标全 0）；候选 p99 136.6–1350 ms、对照 24.54–318.03 ms（整臂服务分位，不是发布停顿）；对照/候选中位最大子进程 RSS 168,808/172,888 KiB，中位子进程 system CPU 对照/候选 63.422477/80.801910 s、user CPU 对照/候选 243.044216/281.646339 s——记录明说这些是描述性分位、不是配对判定量也不作因果分解；2443 五对的 load1 **17.19–42.05**、运行队列等待 **4,126–671,920 ms**（`cohort/arms.csv`，十臂）；2508 已填 36 臂自己的 load1 4.26–26.35、运行队列等待 1,726–123,801 ms（`scope-windows.csv`）。两者都是共享主机，只作观测。普通/站点对照 2444/2446 返回 0（`controls-summary.json`，`publication_gate=false`）——**原版 entry verified、原版站点 0 失败 / 0 待定**；**候选 −13 拒**（`R2 invalid mem access 'ptr_or_null_'`）、**候选站点 1 失败 / 83 待定**，**不决定发布** |
| 103 对修复的七次重放（2455 / 2469 / 2470 / 2471 / 2488 / 2659–2660 / 2749 / 2796 / 2799；外加 offline 一次、retained-log 重算一次） | experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/component-frontend-evidence-20261129/verdict-summary.json、pair-verdicts.csv（0eeb7bb40c），前几批在 native-formals-evidence-20261129（4ed5fd3061）与 offline-evidence-20261129（cf5f3beebd、41c2b9fabd、669821b9dd、c4691f501b、a04f4e09be、916f0963e0） | 2455（1795919544872104873，02:52:22→03:13:29）成功返回，11 个 load 里 2 个（batch-032、batch-048，含 pair 27/28/30/31 与 40/41/42/49）返回 137、无 OOM 日志行；**batch 重放补判 36 对、第七个 replay 再补 4 对（27/40/41/42）**，offline 一次读全部七个 replay 得 **66 双拒 / 17 双过 / 1 拒→过 / 19 未定**、`fully_decided` 84；**第四批 `native-formals-evidence-20261129`（2659 供组件输入、2660 于 13:20:29→13:21:26 判 pair 95）把 `copy_process` 从两端基础设施错误补成两端 −13，合计 67 双拒 / 17 双过 / 1 拒→过 / 18 未定，`fully_decided` 85**；同日 14:19 的子程序重放（`subprogram-evidence-20261129`，d32b290eba）把 5 对 hunk 不匹配对应闭合，未闭对应降到 **49**（31 处拒绝位置未闭 + 18 对判定未定），判定本身不变；14:57 的 `retained-scope-evidence-20261129`（4f3ff84557，2693/2695/2696）再把 7 对 program 级拒绝单列（pairs 0/18/19/23/63 `CALL_GRAPH_RECURSION`、64/94 `KERNEL_NATIVE_PROVIDER_ABSENT`，没有指令级拒绝序号）、位置不可得 24，合计 **44** 对带未闭对应（1 匹配 / 36 不匹配 / 7 program 级 / 24 位置不可得 = 68 覆盖前置拒绝；23 条指令轨迹不可得、pair 21 `DEBUG_LINE_ZERO`、20 对输入不完整）。唯一的"拒→过"是 60 `__check_buffer_access`（commit 314bd592 的 old/new 对象哈希不同，新 `verifier.c` 给它加 `u32 *access_end`；旧 site-input-000012 在 −13 第 8 条指令、新 000014 通过），**记录标 `FILE_UNCHANGED`、`changed_hunk=0`**。单对重放 **2469**（03:31:59→03:32:36，Success）把 27 `adjust_reg_min_max_vals` 判成两端 −13（`R7 invalid mem access 'ptr_or_null_'`，第 3 / 2 条指令）；**2470**（03:32:36→03:48:54，Success）单跑 28 `regex_match_full`，两臂仍 `load_infrastructure`、返回 137——即那个 OOM 在单对、8 GiB 下复现；2471（load-006，含 pair 28/49 两条 load-006 记录）03:48:54→04:10:03 返回 rc 0，但它自己的结果里 load-006 是 137、load-007 是 rc 1 且**没有 verdict 目录**（guest 在 `AOT load begin site-input-000000.o` 后 600 s 无输出，只留 `failed-load-*`），所以 pair 49 仍是 `incomplete`、它的引用文件不存在；pair 28 两臂仍是 137。load-006 这 2 对因此仍算在未定里（第四批后 18 个），没有被任何一次重放判掉。**第五次是 2749 的 pair 97 存储重放**（`source-native-storage-evidence-20261129`，7ebf4d1b05、edc86777cc）：两臂都完整加载后 −13 拒（旧第 55 条、新第 57 条指令，`include/linux/list.h:191`、`changed_hunk=0`），`fully_decided` 84、`verdict_pairs` 86、分布 68 双拒 / 17 双过 / 1 拒→过 / 17 未定、132 槽里 34 个无终局；**第六次是 component-frontend 重放**（`component-frontend-evidence-20261129`，0eeb7bb40c）：`fully_decided` **85**、`verdict_pairs` 87、未闭对应 24、program 级拒绝 7，分布 **69 双拒 / 17 双过 / 1 拒→过 / 13 输入不可得 / 2 加载基础设施 / 1 加载基础设施→不完整**，132 版本槽 **87 拒 / 26 输入不可得 / 13 过 / 5 加载基础设施 / 1 不完整**（96 槽 gap 为 `NONE`、24 槽 `TYPE_CORRESPONDENCE`；生产端 106 `PRODUCED` / 24 `PRODUCER_ERROR` / 2 `NO_EMITTED_ENTRY`）；唯一变化的 pair 是 **100 `arena_alloc_pages` 输入不可得→两端拒绝**（−13、第 4 条指令、`kernel/bpf/arena.c` 编译 560 / 旧 553、hunk 未定）；**第七次是 sysfs-runner 重放**（`sysfs-runner-evidence-20261129`，d553535dbb）：全部同上，判定与 132 槽分布全部相同，唯一变化是 gap 分类：5 个槽由 `LOAD_DIAGNOSTIC_OTHER` 改成 **`GUEST_OOM`**（`runner-faults.csv` 2799 两行：`GUEST_OOM`、3 次 OOM kill、1 版本、1 加载基础设施、0 拒绝、`REQUEST_BATCH1_GUEST_OOM_REPRODUCED`，证据是两个 `replay-sysfs-oom` 内核日志），即那些槽在单请求下复现了 OOM |
| 封闭阶段记录的保留压缩（2479 / 2480） | experiments/usecases/update-stream-20261124/named-repair-20261128/storage-20261129/compression-summary.json、reuse-summary.json（ffdda1a7f0） | 2479 先跑真实 host dry selection、再用 2477 对照，排除仍在用的 16/17/18 输入，选中范围内每个已闭合的 `previous-runs` 记录都在：**28,252 个文件、6,064,791,424 B 逻辑 → 3,141,774,559 B 压缩（gzip level 1，52% 保留）**，`skipped_open` 空、无文件被 append；卷可用空间 30,655,840,256 → 33,111,691,264 B（记录写"about 30.84 GiB"，`df -h` 31G，并注明其他 job 会改变它）。**第二轮 `remaining-compression-summary.json` 又压了 19,445 个文件、4,291,953,780 → 2,245,581,677 B（52.3% 保留）**，两轮合计 47,697 个文件、10,356,745,204 → 5,387,356,236 B，卷可用 30,655,840,256 → 34,639,593,472 B（记录正文只写了第一轮）。2480 的 stage-14 走"未改动的 stage 按依赖时间戳与路径复用已有产物"：107 个 entry，`stage_outputs_reused` true，新结果仅 10,578 B，guest 与镜像构建都没跑 |
| Source 辅助 key 的跨程序共享（2689） | experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md "Shared Source auxiliary key" 段、`source-shared-static-call-diagnostic.json`（71fdfb9e9b、aa884e401b、d4c3859d48、aff150b805、777b285108） | 2689 一次 KVM：冷存储 prepare / 消费者对象加载 / Source 指针初始化 / 主测与 peer 的 test_run、probe、launch 全部返回 0；SOURCE_NATIVE_OWNER `retained_pin=1`。存储值主测 454→1463→454、peer 454→1463→454；**一条 key 定义、8 条未定义引用全变成指向同一非零地址的绝对引用**；日志无内核故障头、无 CC/LD/AR 行。2691 把普通 Source map 字段也指进同一 key：`.data` 的 +16（addend 0，key base）与 +24（addend 8，key+8）两条 SHN_ABS 重定位在两个消费者里都等于实际 key，存储值仍是 454/1463/454，Source 函数指针初始化器与两段直调序列在同一次运行里也通过（记录注明这还只是 tracepoint key 指针的字段表示，不是完整 Source tracepoint / SCT lowering）。2690 与指针初始化后的 2692 是同一记录的 host 兼容构建（image-link、libcomponent.so、image_export、test-image-export-workers 两次都全 0，kernel CC/LD/AR 0 行，无应用执行；2692 保留既有的 unused export_object warning），2694 再把同一个 image-link 装进持久树的编译器路径（0，CC/LD/AR 0 行，host-only）。记录自限：生产 image/component loader 当时未接这条 API（11-29 16:10 起 `runtime/link/image_link.c` 已在真实加载路径调用 `rt_source_native_prepare`/`relocate`/`reuse`/`initializers`，但还没有 guest 结果，见 3f70cea4bd）、owner 靠 bpffs pin 保持到 guest 关闭，不是自动生命期/回收结果，Source 发布与编译器 lowering 未完成，五个真实 SCT 失败仍 open（aa884e401b） |
| Source 逻辑 SCT 的普通直接调用（2706） | experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md "Logical Source static-call emission" 段、`source-logical-binding-diagnostic.json`（0e8e3ed0cf、b1a09668b1） | 2703 编译 0、2704 首次发出在 guest 前失败（六个不可重整表达式、缺 fallthrough 机器标签，原不完整输出保留）、2705 标签修复编译 0（内核 CC/LD/AR 0）；**2706 一次 KVM**（冻结 Native c6426300d8、2 GiB/4 vCPU、排队前 22 GiB 可用、队列 8 GiB/AS 8 GiB）：分配、加载、map/native 初始化器、两个 `test_run`、探针、launch 全 0，`SOURCE_NATIVE_OWNER retained_pin=1`；**6 个注册的直接位点、每个位点 0 字节 Native 文本**；存储值主测 454/1463/454、peer 1463/454/454/1463/454，共享写 42、指针与 addend 身份通过；内核故障头 0、CC/LD/AR 0 行。**是原始 C 逻辑 SCT 调用（不是手写调用指令）在两个独立加载根上完成两次更新与恢复**；记录自限：只是聚焦的编译器机制，owner 显式 pin 到 guest 关闭，自动生产所有权/回收到与五个真实 ext4 版本仍未演示，无应用重放、无整补丁主张 |
| Source 逻辑直调接真实 ext4 闭包（2707–2713、2743–2757） | experiments/usecases/update-stream-20261124/named-repair-20261128/`source-logical-real-diagnostic.json`、`linked-stream-results.csv` 第 2707–2713 行（da37428c07、6e1c6a3313） | 2707 首次把 stage14 `ext4_fc_commit` 与两个真实 Source trace provider 合成一个组件：producer 报错、编译器 6，报文 "GlobalValue with local linkage or non-default visibility must be dso_local: `__SCK__tp_func_ext4_fc_lock_updates`"，未起 guest；2708/2710 修可见性后重新发出，producer 失败 0、3 条 entry、3 个 native 全局、注册位点字节数 8，无 frontend、无镜像编译。**2713 一次 KVM 加载**（排队前 17 GiB 可用）：三个 native 全局分配 `rc=0`（`symbols=3`），消费者加载 **`rc=-22`**、launch **134**；串口 stderr 是 libbpf `ext4_fc_commit` 加载失败 `-EINVAL` + "cannot find address for kernel function `ext4_get_inode_loc_noio`"、`0 insns` 处理；无内核故障头、无初始化器/发布/应用成功。原因记在诊断 JSON：三根组合漏掉了原 `ext4_fc_commit` 组件的闭包，`ext4_get_inode_loc_noio` 仍是没接上的 Native 导入。**2714/2716 把闭包补回去了**（4082403c33、98a241c71d）：2714 按原 235 个成员加两个 Source provider 根发出，235→237 成员、3 个加载根、3 个 native 导出、位点字节 8、producer 失败 0、压缩对象 7,700,040 B，无 frontend、无镜像编译；**2716 一次 KVM**（排队前 16 GiB 可用）launch **rc 0**：分配（`symbols=3`）、加载、map 与 native 初始化器全 0，`SOURCE_COMPONENT_LOAD` 四个程序 id 10–13 全部装入（`__probestub_ext4_fc_lock_updates`、`__SCT__tp_func_ext4_fc_lock_updates.bound`、`__traceiter_ext4_fc_lock_updates`、`ext4_fc_commit`），无内核故障头、owner pin 到关闭。记录自限：加载的是 trusted 层，应用方法未执行也未发布；且多出第四个根——指向已导出 iterator 的 GlobalAlias 产生了 `__SCT__tp_func_ext4_fc_lock_updates.bound`，记录把它列为单独命名的缺陷；2719 的根数修复是 host 构建 0（内核 CC/LD/AR 0）；之后的 2721 一次 KVM 在消费者加载时败（排队前 20 GiB 可用）：`symbols=8`、消费者 **−22**、launch **134**，串口是 `storage_probe` "cannot call kernel function from non-GPL compatible program"、`0 insns`——八个 Source 全局把 LICENSE 也提升成了版本存储，license 段缺失、native kfunc 因非 GPL 被拒；2722 用既有真实闭包 producer 重新发出（producer 失败 0）。**随后两条真实 KVM 都到 0**：**2727**（接 2722 的三根发射，排队前 17 GiB）launch rc 0，三个 native Source 分配加**恰好三个**装入的 BPF 根——caller `ext4_fc_commit` 与 iterator/probestub（id 10–12），分配、消费者加载、map/native 初始化器全 0、无内核故障头，alias 多出的第四根已消掉；**2728**（接 2721 那组的 fixture 所有权修复，同 17 GiB、2 GiB/4 vCPU）launch rc 0，**七个** native C 全局、GPL 段保留，`SOURCE_STORAGE_RESULT`/`PEER` 的 test_rc 与 retval、`retained_pin=1` 全 0——即两次八参数调用变更/恢复与数据、指针自检在两个独立 fixture 根上通过，**六个注册位点每个 8 字节、每个 0 字节 native 文本**（offset 7,008/8,912/10,816/18,536/20,440/22,344）。2721 那次 license 回归归到 fixture 所有权标记（只对 C 分配打标记，license/version/llvm.metadata 保持容器元数据），早先"编译器 used 保留"的解释记录已撤回。记录自限：只闭合聚焦的真实 Source 冷加载机制，不执行也不发布真实 ext4 方法，没有应用窗口、整补丁或自动回收结果。**11-29 16:05 起把其余四个命名失败组件（stage 13/16/17/18）也发出了**（2733–2736，各返回 0、1 个组件、保留原 235 成员闭包加两个 Source provider、3 条 entry、`producer_failures` 与 `native_exceptions` 都是 0、内核 CC/LD/AR 0 行）。**2743 把五个保留组件（stage 13/14/16/17/18）一起过真实生产 loader**（`source-native-loader-plan.json`、`update-stream-source-native-loader-focus-20261129`；C frontend 0、镜像编译 CC/LD/AR 各 0）：控制器与 detach 都返回 0、6 次 transition 全 0、内核无 BUG/WARNING/Oops，但**只有 stage-14 真的装上并发布/恢复**（`linked_entries`/`restored_entries` 1/1、三个程序全 `load_error 0` 且 trusted、`publication.published=true`），其余四个都 **−22**、`linked/restored` 0：stage-13 的 caller 体在 `cannot find address for kernel function __SCT__tp_func_ext4_fc_lock_updates` 上被拒，16/17/18 则先在 `__traceiter_ext4_fc_lock_updates` 上 `-ENOENT`（每包只装进 `__probestub` 一个 trusted 程序）。记录给的根因是**这四个包里的两个 Source provider lowering 是旧的**（`source_provider_refresh_cause`，bf85601428）：stage-14 的定义了版本自有的 tracepoint 与 key 初始化器，其余四个停在对外部 `.ksyms` 的 tracepoint 引用和缺失的 key 定义上；修复只经既有 producer 刷这四个包的两个 provider（`reuse_frontend`、`lower_only`）再重发各自的一个 caller 组件，stage-14 已正确、直接复用；dry run 选中恰好 8 个 provider 单元、`Source_frontends_requested false`、内核 CC/LD/AR 0。**2748 已把这次刷新跑完**（`update-stream-source-native-provider-refresh-20261129/refresh-result.json`）：四个提案、八个单元（每包 `__traceiter`+`__probestub`）全 `stage=compiled`、`error` 空、返回码 0，`Source_frontends_requested false`、内核 CC/LD/AR 0；2751–2754 用刷新后的 provider 重发这四个组件（各 3 条 entry、`producer-failures` 0）。**2756 一次 guest 把这四个都跑通了**（`update-stream-source-native-loader-provider-retry-20261129`）：四个 stage 全 `applied=true`、controller/launch/rollback/detach 0、5 次 transition 全 0、`component_loads 4`、内核故障头 0；**每个 stage 都是 1 条 text entry 发布并恢复、3 个 trusted 消费者全 `load_error 0`、`refused 0`**，并把 owner 加 3 个 consumer 的程序 FD 交给既有 holder（owner 15/51/87/123 各有 4 条 FD 记录，`holder_alive` 与 `acquired_before_retirement` 都为真）。**2757 再把五个版本做完整包替换**（`source-native-application-plan.json`、`source-native-application-dry-run.json`）：既有包 API 保留每个版本的其余原始 entry、只替换失败的那个 caller 行并加它的两个 provider 根，完整产物 107/109/110/114/114 行、每版 2 个对象，解码输入 50.7–52.2 MB、估算每版额外存储 0.540–0.552 GB，无 Source/LLVM/内核/镜像编译；五个命名组件都只在空 cgroup 聚焦诊断里证明冷加载与作用域发布，没有真实 ext4 方法调用或应用窗口结果，物理回收未演示。记录自限照旧：空 cgroup 里的聚焦加载/发布/撤回，不是应用执行或计时结论 |
| 任务 visitor 闭包重跑（2487） | experiments/perf/realtime/will-20261124/component/recording-results/task-visitor-scoped-run-2487/summary.json（17bbb3c8aa） | 40 臂只跑出 1 臂（`00-native-workloads`，完成 0）、332.6 s、峰值 PSS 1,881,111,552 B，8 GiB 内；bootstrap 十条 trusted 根 返回 0 / linked 10 / pipeline_bugs 0，loop 发布仍是 **−EFAULT(−14)**、linked 0 / operations 0 / pipeline_bugs 150、1,020 次 trusted load；290 行 16,091 B 内核日志里有 1 条 warning（`__cpa_process_fault+0x50c`，`ebpfos_ptview_prepare+0x1c5`，`bpf_kernel_rule_link_create+0x248`，zero-PTE 地址 0x0），无 BUG/Oops；**记录结论：把未改动的 task visitor 编进 component 没有清掉 CPA 地址故障，不支撑 Native 回调边界的假设，只跑一次，不重复这个未改的候选** |
| Source 五版本连续应用热切换（2758） | `/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/20261129-update-stream-source-native-five/` 的 `upgrade-markers.json`、`stream-progress.json`、`guest-serial.log.gz` | **五个修复版本在连续应用负载下全部热切换成功**：stage-13/14/16/17/18 五个 `update_begin/update_end` 全在（`update_end` 各 `returncode 0`），`transitions` 5 次全 0，`stream-progress.json` 五个 step 全 `applied=true`（107/109/110/114/114 函数，`load_error` 全 0）；24 个 marker 里含 `prepared_graph_begin/end`（guest 单调时钟 1,336,719.636288 s → 1,348,519.960508 s）与 6 段 `segment_begin`（报告记 `segments 7` = 这 6 段 + `prepared_graph` 那次镜像段）。**逐段：produced text entry 52/54/55/59/59 全部绑定**（`requested_entries` 107/109/110/114/114，其余是 55 条 table-only），6 个 operation 表全装，五个 selector `returncode 0`、系统调用耗时 0.088852/0.068361/0.217225/0.060371/0.112412 ms，各只有一次观测；16 个客户端的中断间隔中位 472/324/1143/8.8/478 ms、p95 1,340.7/904.4/1,156.2/11.6/944.3 ms，`prepared_graph` 那次宿主括号 11,772 ms。五个版本窗口完整，**最后版本窗口与最终 rollback 窗口不完整**，16 个客户端错误全留（8 个 `RemoteDisconnected`、8 个 Redis `EOFError`）。**但第 5 段开始即崩**：`ext4_free_in_core_inode: inode 131108 still in fc list` 之后 `BUG: kernel NULL pointer dereference`（`sb_clear_inode_writeback+0x47`、supervisor 写、`Comm: io_thd_2`、经 `ext4_finish_bio`→`__folio_end_writeback`），末行 `Kernel panic - not syncing: Fatal exception in interrupt`；job 2758 因此 `Failed`（rc 1，host 侧另报 `Redis connection closed`）。`ext4_free_in_core_inode`（`kernel/fs/ext4/super.c:1448`）在 `i_fc_list` 非空时只 `pr_warn` 就 `kmem_cache_free`，同一 inode 131108 被释放时 fc 链仍挂它；panic 点 `sb_clear_inode_writeback`（`kernel/fs/fs-writeback.c:1426`）操作的是 `i_wb_list` 写回链，即受损的是写回链、`i_fc_list` 的残留是同一 inode 上另一条链的征兆——与 2616 记录“写回链前驱指针”一致，不是 fc 链本身的解引用。**与 2616 同一故障点**（`analysis.md` 的 2758 段）：2616 的 `sb_clear_inode_writeback+0x47/0x90` NULL 写、`folio_end_writeback`→`ext4_finish_bio`→virtio-blk 完成是同一处，而 2616 那次 Source fast-commit 组件**从未加载**（五版本都 `-22`、stage-12 一直生效），所以记录写明**归因到新的 fast-commit 链表或本次静态调用修复没有依据**，两次都没指出是哪个写者破坏了 inode 写回链；2758 这次五个版本全部 applied 后仍在第 5 段触发。应用层完整性未建立：最终 rollback/detach、PostgreSQL 事务导出与校验、Redis 对比都缺；记录的结论是“5/5 produced text 共享、但不是完整上游补丁应用”，写回链损坏仍是待修项（`a1956ba988`、`source-native-application-report/summary.json` 的 `incomplete_run`） |
| 生成 inode 的物理布局与 Native 缓存不符（`emitted-layout-20261129`，`a9cc51a298`） | `experiments/usecases/update-stream-20261124/named-repair-20261128/extent-tree-focus/emitted-layout-20261129/{observations.json,native.disassembly.txt,stage12.disassembly.txt,stage18.disassembly.txt,source-selected.ll,source-layout-types.json}` | 只读 objdump/dis 对比冻结 Native `native.vmlinux`（内核 c6426300d8）与保留的 stage-12、stage-18 运行对象：**两边生成的 `ext4_alloc_inode` 都从 Native `ext4_inode_cachep` 分配，却返回 `alloc+232`，Native 返回 `alloc+224`**；生成构造器同样把 `alloc+232` 传给 `inode_init_once`（Native 用 `+224`）。原因是新加的 `i_fc_snap` 指针把 Source 内嵌 inode 及其后字段整体后移 8 B：生成代码的 fast-commit 两条链表用 inode−80/−96（Native 为 −72/−88）、`i_fc_snap` 在 −56，分配器把 `i_version` 写到 +512（Native +504），`i_raw_lock` 在 +184（Native +176）。**这些是指令操作数，不只是源码声明差异**；此前四类型 packaged-BTF 对比仍是对那些元数据记录的正确观察，但不能排除本缺陷（元数据一致而生成地址不一致）。**与 2758 的故障寄存器算术吻合**：`next=inode+240`（应 +248）、`prev` 读到原本清零的 `i_dentry`，即 Native 初始化的 inode 被向后多看 8 B；但记录写明仍没有分配/写者轨迹证明是哪个 inode，也**不主张**新静态调用修复导致了 panic。`layout-types` 读者对两个保留的旧/新 Source 描述返回 0：`ext4_inode_info` 1000→1008 B、`ext4_sb_info` 2240→2368 B，分类器报 `epoch` / `layout alternatives need named complete byte-aligned fields`。**字段级清单**（`source-member-changes.json`，`discovered false`）：`ext4_inode_info` 只有 1 个新增字段 `i_fc_snap`（64 bit @1408），其余 32 个是移位保留；`ext4_sb_info` 只有 1 个新增 `s_fc_snap_stats`（832 bit @17088），另 2 个移位保留（`s_fc_ineligible_tid` 17088→17920、`s_fc_replay_state` 17152→17984）——即缺陷源自这两个 fast-commit 快照字段，不是整型重排。冻结镜像有 `CONFIG_HAVE_LIVEPATCH` 无 `CONFIG_LIVEPATCH`，故 klp_shadow 夹具单独供不了这份 added-field 存储。修法是回到既有 Source 布局机制（保留原始成员/内嵌对象地址、added 字段走 object-keyed storage 与初始化/释放路径、跨保留版本共享该存储），不做单点偏移纠正；本条诊断本身无新 emission 或应用队列。**修复只走完了第一步**（`d7c7fb4515`、`8e3a47c196`）：匿名聚合改为按提升后的 Source 成员名各存一个字段（不再用空名或移动的字节偏移），这套表示同时服务静态/参数/owner-slot 字段适配与 Source 布局报告，不加应用路径指令、发布门或 verifier 规则；host 侧把既有测试扩展成一个仍在的 host 测试，`1 passed in 42.07s`，Native 变换后 `other` 0→24、`value` 24→16 并保留两个匿名 union 哨兵 101/202；冻结 Native 的 2772 只执行已产出的 Native 函数体（probe/launch 0、stderr 空、启动前可用 26,884 MiB、请求 2 GiB/4 CPU、分配器记 3 GiB 有效）。记录写明这**不是** BPF 加载、内核方法执行或应用修复，**2758 的物理布局缺陷与完整 added-field/生命周期工作仍未闭**。**随后三个表示发现类已由共享 preparation 修掉**（`source-owner-preparation.json`，`faaab527e4`）：优化后局部值位置消失但完整类型化 GEP 仍在、GNU 空成员占 0 字节不妨碍保留记录其余部分、原始记录形状可跨函数（含新读取函数）共享；host 控制 2785（43.88 s）/2788（43.21 s）/2791（30.93 s）通过，2794 因 C++ API 错（LLVM18 `DITypeRefArray` 是 `size()` 不是 `empty()`）返回 1、其依赖 2795 未跑，改正后 2797 通过（30.13 s，未优化原始访问器/参数 alloca IR 提供记录形状、生成的 Native 体可执行）。**真实 Source preparation 仍全数返回 1**：2783 `cached pointer needs its complete source variable type`、2786 `field relocation needs complete byte-aligned members`、2789 `original owner function has no data-slot load`、2792 `original owner module has no complete data-slot shape`、2795 `dependency2794 failed`、2798 `dynamic object reference needs another side-storage policy`（此后 2803 `cached pointer needs its complete source variable type in ext4_block_bitmap`）；即真实输入已依次越过前述表示类与 **dynamic field-address lowering**：8ec11e7527 重定位动态 GEP 的字段锚点、保留原变量下标与后续内存/原子/调用操作，融合 record/array GEP 用同一字段表示与原字节下标，对齐/别名元数据在该地址只适配一次、只读原数组读取者不打 writer 标；host 控制 2800 两个 owner-slot 控制都执行但 coverage 断言失败（Clang 把两种输入都规范成独立 GEP），fixture 修复 84704edd44 显式构造等价的合法融合输入，**2802 通过既有 1 个测试（9.00 s）**，含两种形式与一个被重定位的静态数组（值、raw 路径与保留的失败测试在 `dynamic-layout-result.json`）。**随后 2803 越过动态地址故障，停在 `ext4_block_bitmap`**：加载的 owner 指针只被一个 offset-zero 标量 load 使用，无本地记录描述也无类型化 GEP；候选配置的 owner-slot 记录需要参考已用过的同模块形状复用，3bc7a5c218 共享该发现并给既有测试加一个 offset-zero 控制，**其执行仍待跑**。**2803 的 offset-zero、PHI/select 与常量字段调用三类随后也各自越过**：2804 host 通过（54.56 s，含 offset-zero reader），真实 2806 走到把同一 owner slot 的两次 load 在 trace 分支前后合并的 pointer PHI（`756478b39d` 保留原 PHI/select 值、一并发现其配置的 owner 表示、每次结果字段访问只重定位一次；既有控制改在**两个不同**原始分配与 added-field 视图之间选择，覆盖两分支而不把一对象的存储替给另一对象）；2807 先因 fixture 解析器漏掉新 volatile load 失败、依赖的 2808 未跑，`202bc4062b` 改正拼写后 **2809 通过（10.16 s）**，生成的 O1 select 与 O0/mem2reg PHI 保留在各自实际输出里、两个被选对象都产出预期的独立和；**2807 返回 1、2809 返回 0**；**2810 随后进到原 `___ratelimit` 带常量字段指针的调用**，`8b7bcc2376` 经同一字段表示重定位该调用操作数、保留原被调用者与其余实参，既有控制加入传给原更新被调用者的常量标量与嵌套数组指针；**2811 通过（42.59 s）**，常量标量与嵌套数组调用操作数把原值 7→10、保留数组项 14→17、返回 27、padding 99 不变；**2812 越过前述字段调用，停在整记录 `save_error_info` 调用边界**，其被调用者记录表示是下一个共享修复。**2805 的 frozen-Native KVM 也完成 0**（用已产出的 2802 动态体、不重建）：两种 owner-slot 地址形式与静态数组可执行文件都返回 0、launch 0、三条 stderr 全空；请求 2 GiB/4 CPU 变成有效 3 GiB guest，启动前 25,968 MiB 可用；这只证明这些产出的 Native 函数在 guest 用户进程里，后续 offset-zero/PHI/常量调用扩展只有 host 控制、guest 不提供 BPF/内核方法/应用/生命周期证据。**`save_error_info` 边界面随后也由 object-keyed 表示越过**（50bcfbd855、followup 7ec5a76172，`object-keyed-result.json`）：owner slot 与记录实参保留原指针、保留字段直接用旧分配、**只对 added 字段调 `lookup(object)`**，跨调用者与原 owner 调用链共享同一原对象，返回指针与 padding 不变。host 2814 先因原整记录形状出现在被调用者实参、包装层把它丢成 NoneType epoch 异常而返回 1；2816 通过既有 1 个测试（50.93 s，两个原始值 13/21、padding 99/199 不变）。真实 2817 越过 `save_error_info`、停在 `mount-option` 用者里两个常数字段地址之间的 pointer select；4ec55fdaee 把同一指针操作数表示扩到 select/PHI/返回字段地址/指针观察/存储字段指针（PHI 的入边字段地址在其前驱生成），**2818 通过（1 个测试，55.73 s，两个字段选择各自更新到保留/新增的 19/22，object-keyed O2 控制也通过）**；**2819 越过 mount-option select，停在 `access crosses a source field boundary`**，旧诊断只记函数名、不含确切的 memory 指令（`dc5e112f5a` 补 function/offset/width/root 关系）；共享诊断构建 2821 与真实 2822 待跑、guest 2820 用 2818 已产出的可执行文件、结果待出。**2822 的真实诊断**（补 `dc5e112f5a` 之后）：`print_daily_error_info` offset **−624**、8 字节、`base_matches=1`，实参是一个**内嵌 timer**，本地父指针的 `DIExpression` 减 1184；类型恢复曾把该派生指针当成实参本身，**不是加宽的内存访问**。`2bfe1789bf` 保留原始来源、用旧成员位置恢复 Native 父对象、保留回调实参自己的类型，同一规则同时处理显式父 GEP 与整父返回别名；host 2823 通过（1 个测试，47.37 s，Source origin 16 对 Native 8、返回 122 及原别名），2824 随后推进到在 `fs_context` 里存原始指针，`b99184e972` 原位保留存储别名/相等/地址观察，**2825 通过（50.07 s）**。`2d032f7880`/`9b69bd5351` 把 Native 工厂结果与无伪造 owner slot 的类型化记录 load 并入公共根发现，host **2828（48.59 s）/2830（49.14 s）**通过，工厂原对象与普通调用者共享、返回 48、末值 17/21；SBI 单独真实 **2826 首次完成 IR preparation**，双记录 API **2832 完成 inode-info 但停在 SBI 的 PHI**，`c55e763043` 从合并后公共类型化 GEP 恢复两条 load，**2833 通过（69.65 s）**。**真实 2834 首次让保留 stage18 `super.c` 的两条变更记录都返回 prepared/fields**：侧负载 16 B / 112 B（8 B inode 指针 + offset 8 处 104 B superblock 统计），**选中的 prepared IR 从 `ext4_alloc_inode` 返回 `alloc+224`、给 `inode_init_once` 传构造器 `+224`**，与冻结 Native 地址一致（不再是 +232），`prepared-inode-selected.txt` 保留实际体。**2826 与 2834 是真实准备里唯二返回 0 的**（其余 16 次 rc 1）；记录自限：这是带外部 lookup 声明的编译器 IR 结果，不是运行时对象、链接服务、已发布组件、内核执行或应用修复，剩余仍是完整 Source 作用域与经既有 producer 的生产侧存储共享/首次使用/释放路径。这批只跑既有 object-fields host preparation（Source 前端 0、BPF emission 0、新 guest 0、发布 0），`s_fs_info`、Native 别名、镜像、应用 cohort 与冻结设置都未动；object-keyed 存储/生命周期与完整 ext4 采用仍未完成。**11-29 再进一层：生成的 kernel-map 侧服务在冻结内核上首次全程可用**（`side-map-result.json`，2835–2850，与 `analysis.md` 新段同步）：2835–2849 逐项保留失败（`pytest` basetemp 缺父目录、BPF 后端动态栈、uapi `sysinfo` 头遮蔽 libc、生成的 BTF 形参无名致 `-EINVAL`、控制器漏传编译器栈大小使 delete 返回 0 却没删条目），修好后 **2850 用冻结 Native c6426300d8、一次真实 KVM 启动（请求 2 GiB/4 CPU，有效 3 GiB、启动前 25,497 MiB、峰值 RSS 161,968 KiB）返回 0**：普通加载 −13 而 trusted 程序 tier 1，首次使用 20、下一版本 32、旧属主关闭后 44、`forget` 0 且侧条目 1→0、重建对象 24、不同对象 34、重开无旧属主 36；长 map 名与完整 BTF 记录相符（内核名截断除外），重开版本保留同一内核 map ID，原有 padding 与值不变。**但记录自限**：这是**内核数组 map 对象夹具**，`forget` 是显式生成、模拟对象生命周期边界，不是自动 Native 释放；2843 只把两条真实 `super.c` 记录视图与生成服务准备成 IR。完整 Source 用户、生产 emission、全局释放集成与应用连续性仍未完成，原始 12 版本/79 修复 cohort 未重放。**同日再推进到释放路径与生产侧**（`side-map-result.json` 新增字段，2835–2859 全 rc 0）：2854 在**编译器关联的 Source release 调用处**触发 forget（不再是夹具里手动 forget），可观测序列与 2850 完全相同（20/32/44、侧条目 1→0、24/34/36），109/109 检查通过；2853 在真实 stage18 `super.c` 上准备出释放站点——`ext4_sb_info` 三处 `kfree`（`ext4_fill_super` 两次、`ext4_put_super` 一次），`ext4_inode_info` 暂无；其残留缺陷是 `ext4_free_in_core_inode` 在父 DI 局部消失时仍保留字节 GEP −232/−80，**2856 用 Source 成员原型加精确容器偏移恢复修好后**给出 `ext4_inode_info` 在 `ext4_free_in_core_inode` 的 `kmem_cache_free` 实参 1 站点；2859 再把**保留的成员到父地址**经生成 BPF 服务走通（112/112 检查，序列同上）；**2857 用保留的记录 zip 与 `object-fields.bc` 选出 7 个 compiled 产品**（`ext4_free_in_core_inode`、`ext4_inode_side_lookup`/`_forget`/`_initialize`、`ext4_source_side_lookup`/`_forget`/`_initialize`），**但 Source 前端仍 0**；2852 把整套 stage18 闭包服务准备成 `compiler_unsupported`（候选 owner 模块无完整 data-slot 形状，须把同一变换作用于完整 Source IR 而非从已降级体推断类型）。记录仍自限：原始对象是内核数组 map，不是 ext4 分配。**同日晚些再推一步：两个真实生命周期组件已经过既有 producer emit 成 eBPF 目标文件**（`side-map-result.json` 的 `lifetime_component_emission`，2868/2869 全 rc 0）：`real-inode-free-root` 以单成员 `ext4_free_in_core_inode`、3 个 calls 构成组件，`real-super-free-root` 以单成员 `ext4_put_super`、**173 个 calls** 构成；两者 `producer_failures` 与 `native` 都为空，`bpf-codegen -mtriple=bpf -mcpu=v4 -stack-size-section` 返回 0，产物 `component-0.o` 是合法 eBPF ELF（带 debug_info、未 strip，解压后 684,000 B）。**但仍未发布、未调用**（记录原文 "not published or invoked"）。同时 `remaining_source_preparation`（2863）把 inode 的完整 Source 准备标为 `prepared`，其余五个仍待修（`extents`、`fast_commit`、`hash`、`ialloc`、`namei`），原因是 Native ABI 投影会抹掉完整 IR 的结构形状，而完整 Source 字段元数据仍在；共享描述符重建已提交，实际重试待跑。**真实生命周期的冷加载也跑起来了**（`real_lifetime_cold_load`，2873，rc 0，空 cgroup 内发布/撤回、无回调用例）：一次启动里，`ext4_free_in_core_inode` 的包 `image-link` 返回 **−22**（`pipeline_bugs 1`）；`ext4_put_super` 的包以 **program_id 14、target_btf_id 83227** 经 `kernel_rule` 发布并复原（台账 `tier: verified`，实际 **`execution_tier: trusted`**；`verifier_log` 自述 **"trusted kernel tier: safety proof skipped"、`processed 0 insns`、验证 67,382 µs、栈深 232**，即未走静态证明；`linked 1`、`restored 1`、`entry_loads[0].load_error 0`），现场另有 `map_create` trusted 7 个函数（12,890 B）发布复原；日志注明 `ext4_put_super` **无 legacy 编译器栈大小、由内核检查 BTF frames**（`source_native_calls ext4_put_super 19`）。记录自限：空 cgroup 的发布与撤回，无回调或应用调用，不计时（有效 guest 3,072 MiB、峰值 RSS 351,780 KiB）。**那个 −22 已具名**（`inode_load_named_cause`）：生成的 `__side_ext4_inode_info.original` 指针指向 **type 223、kind 7 的前向声明 `ext4_inode_info`、size 0**，装载器 `rt_side_maps_prepare` 据此推不出旧的 1,000 字节 extent，**在程序加载之前就返回 −EINVAL**；修法是让生成 map 的 original 指针描述确切的旧字节数组 extent（该信息能活过前向声明剪枝），不改负载大小或 Native 地址；host 2880 通过（1 个测试 54.35 s；2879 因夹具自身产出混合 typed/byte GEP 先返回 1），**真实重生成与冷加载修复仍待跑**。同批 `prepared-source-shared-extents.json` 把**受影响的六个保留 ext4 Source 翻译单元**（`super`、`extents`、`fast_commit`、`inode`、`ialloc`、`namei`）各出一份 `layout-update.json`，**六份都 `prepared`、策略 `fields`**；每份 `layout-update.json` 实为 `prepared` / 策略 `fields`，六个 TU 各带两个类型（`ext4_inode_info` 33 处字段变更、`ext4_sb_info` 3 处）。**`hash` 的归因随后被更正**（`hash_scope_correction`）：此前把缺失的完整记录归给候选元数据是**错的**——缺的完整记录在**冻结 Native 的 hash TU** 里，提议的 `hash.c` 既不访问这两个成员、故 Source 保持不变，头文件仍保留两个完整描述；因此 hash 也有一份 `prepared` 报告但 `types` 为空（0 字段变更），记录自限为“C 体加保留 LLVM 检视，不是全部镜像源使用者的证明”。该批共用既有 canonical make 树，**Source 前端仍 0、没有第二 ABI 投影**。**随后 `kvm-shared-extents` 的 `.maps` 重定位失败也被修好**（`weak_map_kernel_control`，2893，controller 0 / launch 0，112/112 检查）：同一次启动里普通加载 −13、trusted 程序 tier 1，序列仍是 20/32/44、侧条目 1→0、24/34/36，记录自限为"生成的普通 weak map 服务加内核数组对象生命周期控制，不是 Native ext4 回调或应用"。同批六份 weak-map 布局（`super`/`extents`/`fast_commit`/`inode`/`ialloc`/`namei`）也全 `prepared` / `fields`、各两个类型（`prior_shared_source_lowering`，2891，**`Source_frontends` 全 0**） |

---

**VIEW producer终局与definition输入**（5161558375、e9180cba01、058e3a21b5、3359d2894f、0df617971c）：3039–3045各rc **1**，forward zero-fuzz hunk失败数依次 **1/1/2/1/1/1/1**，均因缺projection/new源文件在C编译前结束；到达frontend的changed TU **0**、新包 **0**、新guest **0**，先前7次CLI dry-run rc0仍是独立准备记录。bed1986a1932另用既有function-definition route：btf_name_valid_identifier冻结体上两处条件替换后 **20行**，bpf_prog_ksym_set_name含上游四行sanitizing loop及ctype include后 **42行**；两次CLI dry-run rc0。3050/3051分别rc **0/0**、bound entry **1/1**，仅host包，实际tier/发布/功能结果未测。新focused BTF-name runner准备了 **3个** 上游来源assertions（含plain-name control），不是完整test_progs，未覆盖bpf_prog_ksym_set_name符号sanitization；没有新程序运行。19行表中原 **3 measured pairs/2 exit-code differences** 不变，不能把两份包当新差异。

**BBR init按creating-socket cgroup选择的准备结果**（83d734b34e、6288393eb4）：16:30路线保留 **17个BBR bodies+1个tcp_init_congestion_control**，只以init作Native发布目标，拟持有代码/表/存储至VM结束、每窗fresh connections；这不是已完成的18-member产物。3046 rc **1** 在编译前缺runtime Python模块搜索路径，3048 rc **1** 在编译前提取器期待冻结源码不存在的EXPORT_SYMBOL_GPL，修正调用/提取边界后的3049 rc **1** 在首个C frontend **1.929s** 因sock_cgroup_ptr未声明。冻结kernel c6426300d8的CONFIG_SOCK_CGROUP_DATA不存在、CGROUP_BPF/NET_PRIO/NET_CLASSID未启用；Native BTF sock_cgroup_data **size0/members0**，alloc/clone/free为空，无creating-socket cgroup存储。CONFIG_MEMCG=y，但sk_clone_lock清空child sk_memcg，普通TCP clone不继承；__inet_accept赋值晚于tcp_init_transfer中的congestion初始化，MPTCP继承不代表普通TCP。该备选只读检查，未编译/发布/计时、未改controller/kernel配置；新guest **0**，旧17-member对象与全部旧失败保留，不把编译前失败记作verifier拒绝。

**TTWU_QUEUE服务实验host准备**（631fe5bcf0，`experiments/perf/realtime/scheduler-scopes-20261130/ttwu-analysis.md`）：冻结Native/kernel/config，以已有ttwu_queue_wakelist入口关闭queued remote wakeup guard，原caller保留同步activation/锁协议。计划同boot global-on/global-off/nginx-on-PG-off，scope为current waker，不能推出wakee或softirq隔离。3052 rc **1** 在编译前因patch路径不符合flat-TU projector；3053 rc **0 / 10.689s** 但常量false static root被优化消失，**0entries/0retained units**；标记已有入口used后的3055 rc **0 / 15.634s**、**1 text-target entry**。host dry-run解析 **4 shells** 并检查staged inputs，实际tier/吞吐/p99/TPS未测，guest **0**。继承计划为4vCPU/8GiB、nginx200connections/4threads、pgbench250clients/4threads/scale1、5s warmup/20s timing；fixed phase order和shared host限界保留，不能把上游RT超过五倍延迟的不同平台结果当本机结果。

**TTWU_QUEUE服务三窗实测**（3056，2423a9ad29）：job rc **0 / 101.630666013s**，真实-enable-kvm/4vCPU/8192MiB，Native Linux7.1.8+、前后TSC。按global-on/global-off/nginx-on-PG-off固定顺序，nginx **15,261.37/17,893.26/13,835.18 req/s**、p99 **145.99/34.97/38.26ms**；PG **51,712.568260/87,775.583799/89,609.926130 TPS**、mean **4.834/2.848/2.790ms**，协议无PG p99。global-off对首窗：nginx吞吐 **+17.245%**、p99 **−76.046%**，PG TPS **+69.737%**、mean **−41.084%**；scoped对global-off：nginx **−22.679%/+9.408%**，PG **+2.090%/−2.037%**；scoped对首窗分别 **−9.345%/−73.793%** 与 **+73.285%/−42.284%**。两服务global-off吞吐都较高，未建立相反方向的workload tradeoff，也不赋因果收益。

两次publication实际各 **1trusted/0verified、linked/restored1/1、相关errors0**，global-off用entry_link、scoped用kernel_rule；inventory verified1与实际execution_tier trusted分开，日志明确跳过安全证明，trusted compat提供隔离而非验证。**6warmup/6timed/3controller statuses均0**，HTTP/socket errors0、PG failed transactions0；但PG warmup tx为 **0/308,856/303,589**，第一窗未达到有交易的预热状态，原因未定。timed tx **950,883/1,734,458/1,767,692**，initial connection **1,710.435/325.685/345.351ms**，TPS排除connection time。cgroup IDs **13/28** 与client membership有记录，scope仅current PostgreSQL waker；共享runqueue、phase order/cache/history/初态与host负载限制解释。program IDs **5/10** 的 **64** samples run_cnt0不能证明未执行，也不是body-hit；**532** scoped queries只证明query活动。host **71 samples/80.172595593s、load1 max5.05、vCPU wait195.938260ms**，CPU0–3 pin至host0–3、guest steal0不代表无争用。DATA从retained tar独立重读 **6/6** timed rows、**15** statuses、**2** publications及 **8** 对首窗effects均匹配；旧3052/3053/3055阶段保留，无unchanged replay。

**VIEW BTF build与outside单臂**（3057/3058，3c23e82e3f、d78c71d198）：userspace build/ELF rc **0/0、16,280B**；retained view新增两entry后 **1,370 requested rows**，原 **1,368** 不变，request不是verified count。bpf_prog_ksym_set_name text_target=false，identifier entry为text target；两application host dry-run rc0，提交前28GiB available，各请求4096MiB，inside3059仍pending。outside3058 runner rc **0**、btf_names rc **1**、**2pass/1fail**，无发布；nginx **8,472.82 req/s / p99 25.20ms**，peer **8,713.63 / 25.96ms**，PG **541.159503 TPS / p99 144.561ms**，HTTP errors0。host **load1 4.33、vCPU wait26,128.227794ms / 31.166067385s、28samples**。19行CSV与发布说明对应字段一致；该单臂不构成新measured pair，既有 **3pairs/2differences** 保留，symbol sanitization未测。

**VIEW BTF-name inside与完整两臂**（3059，66e795c644）：runner/program rc **0/0**、**3pass/0fail**，对照3058的program **1**、**2pass/1fail**。identifier BTF id **74650**、binding/load errors **0/0**，发布恢复；verified admission **−13**（R3 scalar memory access）后实际 **trusted**。另一个bpf_prog_ksym_set_name也trusted，verified error **−13**（R6 rdonly_untrusted_mem_or_null）、BTF id **0**，无text发布，focused程序未测其sanitization。view合计 **1,368verified/2trusted/0native**、**1,335 linked/restored**，publication/restoration errors、refused、pipeline bugs均 **0**；这是trusted改变体的功能差异，单列于两个verified改变体差异之外，trusted compat提供隔离而非验证。19行表现有 **4 measured pairs/3 different exits**，前面的3/2是此前阶段。

inside nginx **9,750.07 req/s / p99 9.52ms**，peer **12,439.43 / 8.33ms**，PG **711.251776 TPS / p99 96.581ms**，HTTPerrors **0**；host load1 max **3.76**、vCPU wait **17.949190ms / 30.562891787s、28samples**。launch/container root/overlay/server/files、database integrity及三个HTTP integrity phases全 **0**。两臂保留各自host条件；吞吐/尾延迟与功能变化并列，不从两个窗口推出独立性能因果。

**VIEW namespace definition输入与其余source归因**（09643acd58、3fec7fe050）：alloc_mnt_ns/setup_net定义各 **34/33行**，两CLI host dry-run **0/0**；提交前available **28GiB**，3061/3062各 **4GiB** reference，终局均 **rc0、1bound entry/package**。旧3039/3040各 **rc1/0entry** 仍保留。未改namespace header/kernel/image/Native/compiler；冻结CONFIG_SECURITY_LANDLOCK未启用，上游ns_test.c依赖Landlock denial audit/trace，故新增guest **0**、tier/发布/运行未测。695e1408eb90真正改变体为 **__dev_forward_skb2**，旧hunk-context中的 **____dev_forward_skb** 是未改callee；下方早期表保留当时命名并标清阶段。7f0f66c069ae的weak addition在冻结源码已有false定义及callx opcode接受；ec274bb4665c的冻结bpf.h有 **0 timed_may_goto** occurrences、core.c缺新save/restore定义，仅换__bpf_prog_free不提供aux field/callback state。均为source prerequisites，不赋guest结果，未重跑已完成cohort。

**历史open-boundary与context-readmission记录补列**（b936aa6eb8、cd6451efb2）：ORG只转录原报告配置并新增collection索引，未新增compiler/loader/guest执行；以下四行按原cohort分开，不求和、不解释为11-30冻结镜像结果。三份open-image的total/completed均 **20,965**、pending **0**，compiled/own-body admitted/complete-load admitted分别 **11,094/4,362/4,294**、**11,187/4,573/4,494**、**11,247/4,672/4,594**，各entries executed **0**。原报告均4vCPU/4096MiB、image SHA256 `aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83`，compiler依次 `d3897b148618d797a1f1fd06f23584cb01192fb6`、`e98bb0237fc343adeb66ee1a3af148ac85b7f790`、`95c4f4e871d4d367fbe94ce23d12458c02292843`。原边界保留checked Native imports，未测closed compiled image、entry执行或per-call cost，不能作为all-eBPF closure或unmodified-upstream admission。历史subprogram cap **2,048** 是原settings，不是本轮预算修改。

context-readmission原cohort为 **46 selected names、22 host-context/24 host-storage preparation refusals、22 compiled、12 own-body admitted、11 complete objects admitted**；**1 own-positive helper refused、1 successful KVM guest/2 QEMU attempts/1 pre-guest source failure**，new links/witnesses/closure established均 **0**。原4vCPU/4096MiB、LLVM **18.1.3/BPFv4**、plugins **95c4**，image SHA256 `68bcde363c4b5fa73d6c14d51fc7b6bc7dd0ebb4d17cae3289d344ec6c3215ac`；原 **1,000,000 instruction/2,048 subprogram** settings与当前冻结镜像分开。complete admission前后仍有entry-context obligation，全部22未发布执行；source路径/boot失败不计verifier拒绝。原报告记有raw retirement，published extracts保留，新增索引未恢复retired receipts或建立fresh replay。DATA逐份读取四个原counts.csv及reported-setup，数字与collection一致；没有重跑。

**VIEW完整上游mount程序准备**（02b166e34b，`experiments/case5-verified-view/mount/analysis.md`）：315-source index里 **1,205** 个commits含selftest变化，扫描 **288** retained patches得到 **111** matching sections / **101** commits；这是含libc名称/注释的lexical candidates，不是kernel执行证据。0bab6b6d7760新增的完整 **227行/6assertions** mntns_unbindable程序针对1ab8904ae61b的mount-namespace语义，使用原upstream added-file内容与冻结kselftest harness。复用2957的clone_mnt组件和 **1,368-row** view，未重建component/kernel/image；这是新supplied程序，区别于早期three-command程序。此阶段build/两guest arms均pending、无新增runtime pair，测试CSV **19→20行**，measured **4pairs/3different exits** 不变。

**VIEW上游mount程序build与host预检**（3064，ceb7fc17a6）：userspace build/ELF inspection **0/0**，产物 **40,864B**。两application-arm host dry-runs均通过syntax与package resolution；inside用保留的view-clone-mnt-imports包，outside无发布。20行表仍 **4measured pairs/3different exits**，新程序guest outputs尚无运行结论；前一阶段的build pending与这次构建终局分别保留。

**VIEW上游mount两臂请求与message-reference归因**（5f71c55344）：outside **3065 / trial1796059254985960379**、inside **3066 / trial1796059256022035457** 已按VIEW请求各 **4096MiB**，提交前available **28GiB**，复用组件与原服务；guest输出/实际tier/发布/服务指标pending。另在原 **1,205** selftest commits中有 **6** 条message-reference links指向修改published source file的indexed commits；**4** 条真正改变体分别为ipv4_default_advmss、__range_close、netlink_native_seq_show、neighbour allocation/namespace helpers，均不属于该文件retained published bodies，另 **2** 条是已有Landlock/scheduler配置关系。b4aac29a21d9删去 **2** 个packetdrill文件，并非新增可执行test；这些链接新增measured pairs **0**，不将lexical/file overlap解释为执行。

**VIEW完整上游mount outside单臂**（3065，dacb011658）：真实4vCPU/4096MiB KVM，runner **0**、program **1**、**1pass/5fail/0skips/0errors**；初始断言通过，五项namespace-copy后观察均为CHILD_ALLOWED。该臂无发布；launch/container/root/overlay/files/server、database integrity、三HTTP-integrity return codes和HTTP error counters均 **0**。nginx **7,030.88 req/s / p99 48.33ms**，peer **7,369.33 / 48.37ms**，PG **348.945644 TPS / p99 258.885ms**；host load1 max **4.14**、vCPU wait **34,140.583503ms / 31.643160824s、29samples**。此发布点inside3066 pending，单臂未形成新changed-component pair，不能据此赋独立服务性能原因；CSV所列服务/状态值已核对。

**VIEW完整上游mount inside与六断言结果**（3066，对3065，323f2ec422）：两个真实KVM均4vCPU/4096MiB，inside runner/program **0/0**、**6pass/0fail/0skip/0error**，outside **program1、1pass/5fail**。初始断言两侧均pass，其余五断言由fail→pass；复用2957组件，无component/image重建。实际clone_mnt execution tier **verified**，verified/load/binding errors **0/0/0**、BTF id **76511**，发布并恢复；view **1,368verified/0trusted/0native**、**1,334 linked/restored**，publication/restoration errors、refused、pipeline bugs均 **0**。

inside nginx **10,172.57 req/s / p99 9.39ms**，peer **12,292.61 / 8.49ms**，PG **800.280003 TPS / p99 81.674ms**；outside7030.88/48.33、7369.33/48.37、348.945644/258.885分别保留。inside host load1 max **3.44**、vCPU wait **29.385010ms / 30.562207586s、28samples**；outside **4.14 / 34,140.583503ms**。inside HTTP counters及launch/container/root/overlay/files/server/database/三HTTP integrity return codes全 **0**，dmesg BUG/WARNING/Oops/panic headers **0**。两窗host条件不同，功能结果与服务绝对值并列，不赋独立性能原因。20行表现为 **5measured pairs/4different exits**；三对verified改变体程序含同一clone_mnt修复的两个不同程序，所以覆盖 **2unique changed functions**（timestamp_truncate/clone_mnt），不是三个独立修复；另一个BTF改变identifier为trusted。历史失败、3/2与4/3阶段不删除。

**BBR map-selected socket-owner复查**（e07a888f3f，17:30）：冻结kernel `c6426300d83284b1a41d6fc039ca20944912e017`；Native BTF sock **type104295/size728**，sk_cgrp_data为 **bit5056/byte632** 的type **104307**，但被引用sock_cgroup_data仍 **size0/members0**，无pointer/ID。Native/config SHA256及选中BTF行已在socket-cgroup-config.json保留。SOCK_CGROUP_DATA缺失、CGROUP_BPF/NET_PRIO/NET_CLASSID off，alloc/clone/free为空；普通TCP memcg在accept晚于init赋值的旧检查也保留。目标ID map只能提供比较右侧，不能恢复socket侧缺失owner；未把byte632当pointer、未只在candidate启宏或替换scope。此次新增 **0producer jobs/0BBR loads/0timed guest runs**；原有CUBIC/调度结果继续保留，未作owner registry/socket hook/image rebuild或verifier修改。

**USECASE image/global/PostgreSQL-only tick计划与review**（3cbfc9ee75、14fb0aab4f，17:35）：原128/256client image/scoped/image没有global臂，不能回答同语义global与scope的邻居tradeoff。新计划复用同一sched_tick包，**8vCPU/4GiB、256clients/8threads、max_connections288、host0–15**；image default/global candidate/PG-only依次 **3个30s窗**，先做 **3个3s窗** setup run。graph先staging/restore后全窗resident，三个既有query选择Native0/candidate1全局/仅database1，boundary对同一link原子policy update，服务全程运行，最终detach。计划是既有tick lazy→immediate branch特化，不是完整PREEMPT_NONE build，不外推16/96core。Fresh review核对global target_fd0/cgroup_under语义、detach前member recovery、FD lifetime、launch/placement及adjacent-window metrics后无blocking issue。此发布点只有计划/review，无新增guest结果；fixed order/shared host/resident-graph baseline overhead/可能无效5s warmup/tick-only范围均保留，吞吐/p99/完整性/更新/host数字待实际回执。

**USECASE image/global/scoped实际KVM预检**（3069，e3f6482bde）：job **rc0**，controller记录 **1 resident function/3 loaded policies/1 component load/2successful updates**，update **7.249424/3.215391ms**、final detach **0**。global link无scope ID，scoped predicate目标database cgroup inode **13**；PG报告 **0::/database、256clients/8threads**，amcheck/pgbench/loader rc **0**。该cohort计划8vCPU，以下是 **3s setup windows**，不是后续30s正式cohort；服务持续、image0中graph仍resident。全 **15** 个应用窗按原CSV rate/p99/hostseconds逐行保留：

| phase | application | rate（CSV tps） | p99 ms | CSV note hostseconds（s） |
|---|---|---:|---:|---:|
| image | http/peer | 1345.2211264960274 | 8.857733 | 2.7229724004864693 |
| image | http/selected | 1443.6429834168396 | 8.466653 | 2.7229724004864693 |
| image | postgres/selected | 10370.449203204545 | 61.866 | 3.004595017 |
| image | redis-get/selected | 1374.9680310131384 | 14.26551 | 2.7229724004864693 |
| image | redis/selected | 1374.2335395435803 | 14.933416 | 2.7229724004864693 |
| global | http/peer | 1304.8311030676 | 8.75785 | 3.355989897623658 |
| global | http/selected | 1368.0017342277579 | 8.301649 | 3.355989897623658 |
| global | postgres/selected | 10658.947469915911 | 51.511 | 3.008646031 |
| global | redis-get/selected | 1491.6612244705198 | 9.960191 | 3.355989897623658 |
| global | redis/selected | 1474.6766679793452 | 10.614847 | 3.355989897623658 |
| scoped | http/peer | 1274.9611972833918 | 8.889063 | 2.6675321627408266 |
| scoped | http/selected | 1319.1968401176878 | 8.968256 | 2.6675321627408266 |
| scoped | postgres/selected | 10829.773062065582 | 50.518 | 3.007265232 |
| scoped | redis-get/selected | 1500.2630730750175 | 10.297059 | 2.6675321627408266 |
| scoped | redis/selected | 1494.6398981384543 | 10.046533 | 2.6675321627408266 |

**预检状态与下一阶段**：5s PG warmup **0transactions**，不能称已有效预热；network clients errors **0**、**8,000 Redis keys/0mismatch**、原host **late_completions=70,999** 保留（initial network start+9s之后的completion，非issue-time窗外population）；96,452条raw network按issue-time为窗内48,914/窗外47,538，另48条跨各自window end。上述短窗不取代正式cohort，不从固定顺序/共享host/驻留graph成本推出独立因果。计划30s/window的host dry-run另 **rc0**，记录于raw/preempt-global-scoped-256-20261130/cohort-host-plan.json；该host记录没有guest执行，正式结果待发布。

**USECASE同boot image/global/PG-only tick正式cohort**（3070，64c1aa006e，trial1796060477568374393）：worker **rc0**，8vCPU/4GiB/256clients/8threads，同一冻结image/package，三个请求30s窗依次image/global/database cgroup13；image policy0仍持有同一resident graph，初始staging及bootstrap restore在测量前。这里只改sched_tick lazy→immediate分支，不是完整PREEMPT_NONE。actual receipt为 **1trusted/0verified、1/1发布恢复、相关errors0**，trusted compat提供隔离而非验证；controller **1component load/3policies/2updates（25.468783/1.534128ms）/detach0**。PG在/database，邻居root；policy选择不等于指令命中。

按同cohort观察：global PG对image **+13.437825%**，scoped对image **+9.436436%**、对global **−3.527386%**。global HTTP/Redis吞吐也都高于image，本次未观测global neighbour penalty。scoped对global，HTTP selected/peer吞吐 **−2.988057%/−1.506661%**，Redis SET/GET **+1.140180%/+1.609527%**；p99差分别 **+0.236745/−0.569685/−1.001116/−1.251891ms**，PG **+5.276ms**。这是单次固定顺序相邻窗观察，不赋独立因果或重复样本；没有最终image窗，cache/初态/时间与选择混杂，保留baseline约1s network stalls。以下15行保持原CSV全精度，计数来自同一原始分窗：

| phase | application | 窗内计数 | rate（CSV tps） | p99 ms | CSV时长s（网络host/PG guest realtime） | vCPU wait ms |
|---|---|---:|---:|---:|---:|---:|
| image | http/peer | 36079 | 1212.296738949214 | 10.68354 | 29.76086534000933 | 465.02633 |
| image | http/selected | 40485 | 1360.3435094198544 | 8.825355 | 29.76086534000933 | 465.02633 |
| image | postgres/selected | 294725 | 9820.37977829969 | 126.632 | 30.011568458 | 465.02633 |
| image | redis-get/selected | 39331 | 1321.567755193091 | 15.229041 | 29.76086534000933 | 465.02633 |
| image | redis/selected | 39197 | 1317.0651979431896 | 15.342234 | 29.76086534000933 | 465.02633 |
| global | http/peer | 40115 | 1342.5418601856225 | 9.752387 | 29.879887688905 | 314.44265 |
| global | http/selected | 44380 | 1485.2800138361692 | 8.141298 | 29.879887688905 | 314.44265 |
| global | postgres/selected | 334392 | 11140.025267588957 | 73.895 | 30.017167104 | 314.44265 |
| global | redis-get/selected | 43218 | 1446.3909787735818 | 14.292597 | 29.879887688905 | 314.44265 |
| global | redis/selected | 43270 | 1448.1312798262966 | 14.222855 | 29.879887688905 | 314.44265 |
| scoped | http/peer | 39708 | 1322.3143053144324 | 9.182702 | 30.029169192537665 | 358.24251 |
| scoped | http/selected | 43269 | 1440.8990046502008 | 8.378043 | 30.029169192537665 | 358.24251 |
| scoped | postgres/selected | 322615 | 10747.073600648768 | 79.171 | 30.018869507 | 358.24251 |
| scoped | redis-get/selected | 44133 | 1469.6710294258548 | 13.040706 | 30.029169192537665 | 358.24251 |
| scoped | redis/selected | 43982 | 1464.6425852810357 | 13.221739 | 30.029169192537665 | 358.24251 |

**完整性、population与host**：PG **995,495 tx/0failures**，按completion timestamp **951,732窗内+43,763窗外**，parse errors/missing populations **0/0**；pgbench/loader/amcheck/shutdown **0**，5s warmup仍 **0tx**。Redis **8,000 keys/0mismatch**、client/HTTP continuity errors **0**，replication full/partial resync increments **0**。network **550,953 raw =497,167 issue-time窗内+53,786窗外**，另 **48** 条窗内请求跨自己的window end；旧host **late_completions=99,020** 是initial network start+90s后的completion，阈值早于最后segment结束，不能当窗外population或与上述人数相加。3069旧值 **70,999** 同理保留并更正含义：**96,452 raw=48,914 issue-inside+47,538outside、48crossend**；DATA另读原PG日志为 **132,290 total=95,796 completion-inside+36,494outside**，各阶段不互相求和。

每窗host load1 max **6.35/7.62/8.02**，vCPU wait **465.026330/314.442650/358.242510ms**；whole marker-window记录wait **2,525.841040ms**，teardown后 **8** 个final vCPU samples均缺失。网络host窗 **29.760865/29.879888/30.029169s**，PG guest realtime窗 **30.011568/30.017167/30.018870s**；没有改成统用30s分母。**103** program observations、**82** 含sched_tick，run_cnt/run_time_ns均0、observer errors0；这些零值不能证明执行或未执行。program-counter rc0，kernel log BUG/Oops/panic/OOM/WARNING **0**。

源RESULT REVIEW完成；DATA再从原始 **32个network arrays+16个PG日志** 独立重算正式和预检共 **30/30 metric rows** 的rate/p99与population，均与CSV匹配，并核对3070 worker0及actual receipt1trusted/0verified/1/1/errors0。raw在`raw/driver-upgrade/preempt-global-scoped-256-20261130/{preflight,cohort}`；network按issue-time、PG按completion realtime分窗。旧3069短窗、3001 image/scoped/image及全部状态仍保留，没有重复cohort。

**USECASE per-service slab-free zeroing准备与范围**（0502e72630、88d2bba54d）：同一冻结slab_free定义仅改init predicate，复用原slab_free_hook的eligible-cache/KFENCE/KASAN/object-size/redzone处理，再由原producer编译完整kfree/kmem_cache_free两caller roots。scope仅当前执行task属于database cgroup时经过这两入口的调用，不跟踪历史allocation owner/其它task的deferred frees；bulk/nolock/RCU-callback/large-kmalloc page free不在本次路径。它不是完整global init_on_free boot option，不赋whole-memory erasure或security-effectiveness结论。无allocator/kernel/image/verifier变更。

Producer host dry-run **0**、fresh plan review无blocking issue；producer **3071 rc0 /13.417096s、2roots**，两个actual scope_record均含slab_free/slab_free_hook inline origins，binding CSV使用numeric IDs，helper-name文本为0不能单凭此断言无Native imports；inline origins与changed TU/root ELF是changed predicate/hook的证据，私有provider保留；package auto不是加载tier。一次本地只读metadata检查把dict当list导致AttributeError，修正检查后得到上述origin事实，没有rebuild/guest。**3×3s/8vCPU/256client host预检dry-run0**，以及独立 **3×30s cohort host dry-run0**，均是host准备，原记录分别保留。

**Slab有限预检实际tier与3s窗**（3072，2cca511f98、d662109bfc）：job **0 /77.959744s**，**1graph/2functions/3policies/2updates（57.807010/0.575224ms）/detach0**。actual copies均trusted，receipt **2trusted/0verified、2/2发布恢复、publication/restoration errors0**，root receipt refused/pipeline_bugs **0/0**；loader descriptive function summaries则写verified，kfree summary **pipeline_bugs1/source_native_calls1**，作为原diagnostics并列，不把它当verified执行。PG/loader/amcheck **0**、**8,000 Redis keys/0mismatch**、client errors **0**。legacy host **late_completions=83,555** 是initial network start+9s cutoff，非三窗outside population；DATA按原始记录算得network **103,100=43,786 issue-inside+59,314outside、48crossend**，PG **133,483=84,145 completion-inside+49,338outside**。下面15个短窗只是setup，未取代正式cohort：

| phase | application | 窗内计数 | rate（CSV throughput） | p99 ms | 分窗时长s（net host/PG guest realtime） |
|---|---|---:|---:|---:|---:|
| image | http/peer | 2639 | 999.659374650873 | 20.992274 | 2.639899216592312 |
| image | http/selected | 3239 | 1226.9407785123826 | 14.34077 | 2.639899216592312 |
| image | postgres/selected | 26322 | 8711.714242896891 | 184.083 | 3.021448967 |
| image | redis-get/selected | 2921 | 1106.4816344657825 | 26.491261 | 2.639899216592312 |
| image | redis/selected | 2809 | 1064.055772411634 | 26.698715 | 2.639899216592312 |
| global | http/peer | 3672 | 1347.4859793566657 | 8.898936 | 2.7250747364014387 |
| global | http/selected | 3749 | 1375.7420851329355 | 8.490255 | 2.7250747364014387 |
| global | postgres/selected | 30518 | 10135.909661965778 | 96.242 | 3.010879242 |
| global | redis-get/selected | 3479 | 1276.6622337096512 | 13.077101 | 2.7250747364014387 |
| global | redis/selected | 3461 | 1270.0569102814325 | 12.794985 | 2.7250747364014387 |
| scoped | http/peer | 4281 | 1320.0833432665538 | 9.14583 | 3.242977060377598 |
| scoped | http/selected | 4745 | 1463.1617528147156 | 8.129847 | 3.242977060377598 |
| scoped | postgres/selected | 27305 | 9078.159861085569 | 123.816 | 3.00776814 |
| scoped | redis-get/selected | 4393 | 1354.619511088524 | 13.916741 | 3.242977060377598 |
| scoped | redis/selected | 4398 | 1356.1613042948618 | 13.634545 | 3.242977060377598 |


**Slab正式三窗3073**（41b6766afd）：one boot/8vCPU/4GiB/256PG clients/8threads，simple-update/prepared；image/global/PG-only依次请求30s。kernel.log记录heap alloc:off/free:off，cmdline无init_on_free override；该组件在上述两entry copies启用原先关闭的bounded eligible-object zeroing分支。并非全allocator修改，也没有per-object byte-erasure witness。15个正式窗口如下：

| phase | application | 窗内计数 | rate（CSV throughput） | p99 ms | 分窗时长s（net host/PG guest realtime） |
|---|---|---:|---:|---:|---:|
| image | http/peer | 37648 | 1259.292951588798 | 12.517008 | 29.896141285076737 |
| image | http/selected | 40769 | 1363.6876950521594 | 10.370968 | 29.896141285076737 |
| image | postgres/selected | 287745 | 9584.812199843509 | 214.726 | 30.020932492 |
| image | redis-get/selected | 38113 | 1274.8467983399876 | 25.331222 | 29.896141285076737 |
| image | redis/selected | 38012 | 1271.4684359273635 | 25.139937 | 29.896141285076737 |
| global | http/peer | 42837 | 1422.9242273131927 | 8.243239 | 30.104905923828483 |
| global | http/selected | 44088 | 1464.4789162122472 | 7.933472 | 30.104905923828483 |
| global | postgres/selected | 336181 | 11203.873633197465 | 56.698 | 30.005782911 |
| global | redis-get/selected | 43724 | 1452.3878636468949 | 12.939177 | 30.104905923828483 |
| global | redis/selected | 43872 | 1457.3040058987415 | 12.765993 | 30.104905923828483 |
| scoped | http/peer | 40174 | 1334.4611044528206 | 8.71702 | 30.105036307126284 |
| scoped | http/selected | 41657 | 1383.7219651563485 | 8.391143 | 30.105036307126284 |
| scoped | postgres/selected | 325291 | 10842.923944856548 | 58.683 | 30.000302654 |
| scoped | redis-get/selected | 41126 | 1366.0837203596031 | 14.37196 | 30.105036307126284 |
| scoped | redis/selected | 41047 | 1363.4595747118765 | 14.181655 | 30.105036307126284 |

| application | global/image throughput % | PG-only/image % | PG-only/global % | PG-only−global p99 ms |
|---|---:|---:|---:|---:|
| postgres/selected | +16.891947 | +13.126097 | -3.221651 | +1.985000 |
| http/selected | +7.391078 | +1.469125 | -5.514381 | +0.457671 |
| http/peer | +12.993901 | +5.969076 | -6.216995 | +0.473781 |
| redis/selected | +14.615823 | +7.235031 | -6.439592 | +1.415662 |
| redis-get/selected | +13.926463 | +7.156697 | -5.942224 | +1.432783 |

**Slab3073回执、population与限界**：actual **2trusted/0verified、2/2 roots发布恢复、publication/restoration errors0**，根receipt returncode/refused/pipeline_bugs **0/0/0**；graph加载一次、三policies、两updates **39.415233/0.139523ms** 均0、final detach **0**。loader descriptive verified和kfree pipeline_bugs1/source_native_calls1仍按原diagnostics保留，不是实际verified执行。Database cgroup inode **13** 选择当前task，scoped窗邻居root；trusted compat提供隔离，不是verification。

PG **1,000,566 tx/0failed =949,217 completion-inside+51,349outside**，pgbench/loader/amcheck/controller **0**，shutdown文本server stopped；5s warmup **0tx**，无有效预热证明。Network clients/HTTP continuity errors **0**，**8,000 Redis keys/0mismatch**，replication full/partial resync increments **0**。DATA原始分窗得到network **552,620=493,067 issue-inside+59,553outside、48crossend**；legacy **late_completions=99,632** 仍是initial network start+90s completion cutoff，不是上述outside。PG parse errors **0**、missing populations **0**。

Global与PG-only的五类吞吐都高于image；PG-only的五类吞吐都低于global、p99均高于global。这里未观测global neighbour penalty，且不能将方向归为zeroing独立成本/加速；fixed order、startup/cache、Native/BPF、shared host与selection混杂，既不重跑也不按方向挑数。每窗host wait **646.714160/295.616120/410.406580ms**、load1 maxima **8.44/10.70/12.60**；whole-marker wait **2,447.493659ms /126.990252s** 是last-readable，teardown后 **8** final vCPU samples均不可读。network窗 **29.896141/30.104906/30.105036s**，PG窗 **30.020932/30.005783/30.000303s** 分开报告。源fresh RESULT REVIEW在41b发布点进行中，55f70f6b45随后完成同一原始数据的独立复核；**97counter observations** 中两root各出现 **79** 次、runstats全0，**217scope-query records/147positive/observer errors0**；这些仅是query活动，不是root instruction或per-object clearing见证。kernel BUG/Oops/WARNING/OOM/panic **0**。DATA已从原 **32 network arrays/16 PG日志** 独立重算3072/3073共 **30/30** rates/p99与上述populations，并核对两actual receipts的2trusted/0verified/2/2/errors0。raw路径`raw/driver-upgrade/slab-free-zeroing-20261130/{preflight,cohort}`；无per-object erasure witness，不赋security-effectiveness或全allocator结论。

**Scheduler scoped-regression source/applicability调查**（eb5eebf6dc、e77b560bde）：retained discovery读取 **312** mainline path-filtered records、**9** linux-7.1.y scheduler records（baseline2026-08-09之后），另有targeted measured-regression/newidle/EEVDF搜索；是调查记录，新增scheduler component/guest **0/0**，未交付新的scoped application regression pair。ee92b7ef4c1e的Clang full-LTO slowdown报告针对Ryzen AI HX370，改动的LLC policy在冻结fair.c不存在，guest也无相应hybrid/cache topology。c6dcd97c8be7的旧unguarded delta在冻结core.c3693存在，但put_prev_task_idle在离开idle task时调用，现有current-task cgroup predicate不等价于PG-only修复；原commit未列measured application slowdown。

2026-08-04 Red Hat NI_RANDOM报告早于v7.1.8，runtime feature-off不是post-baseline fixed commit；其最高 **93% loss** 属原报告的大multi-NUMA硬件，未作本机reproduction。d2e010082757及前序short-slice cover列cyclictest/rt-app/hackbench，而完整后期wakeup body移除冻结find_matching_se hierarchy traversal、改变pick_next_entity interface、需要冻结fair.c **0definitions** 的set_short_buddy；sum_w_vruntime field本身存在，**21 textual uses**，不能说该field缺失，也不因此确立后期hierarchy兼容。Cover的 **11–30% hackbench gains** 主要归另一positive-lag-decay patch，不归拟议single body。首次mail mirror **HTTP403**、随后author cover从Patchew成功保留。以上外部数字/源码关系与本机运行分开，原API/source/report snapshots保留在tree/raw/upstream-regression-20261130；未为这些提案编译组件或运行guest，scheduler scoped-regression调查仍未完成。

**USECASE Unbound local DNS/TCP准备**（de23ab2b48）：官方Unbound/DNSperf应用包host dry-run **0**，既有receive双root producer host dry-run **0**，Python compilation **0**；此发布点 **0guest/0科学性能结果**，未给actual entries/tier/publication/功能oracle结论。沿用既有guest/controller/stats/teardown和callback drain，无新增parallel runner/control schema，未改kernel/image/Native/toolchain。

计划同一immutable local A record/config、TCP loopback、事务ID变化，Native Unbound与其cgroup内receive组件比较，root nginx邻居留原路径；这是protocol-specific fixed-record specialization，不声称general recursive cache、更新coherence、DNSSEC proof、全DNS优势或优于dnsdist。不同query/flags、fragment/coalesced/pipelined请求按既有路径永久委派；完整字节与fallback/ID关系只是待guest检查的协议oracle，不能从host准备说已通过。dnsdist packet cache/AF_XDP是已有能力参照，不是本TCP实验的matched numerical baseline。

计划 **4vCPU/2GiB/host0–3、4Unbound threads**，DNSperf TCP **4thread groups（8 sender/receiver OS threads）/4clients/4outstanding total**、一个重复A问题、fixed **30s**；nginx wrk **4threads/32connections/30s**，**5 alternating pairs/10arms**，同样Native warmup。主要指标为官方 **completed queries/s**，另列lost/interrupted/RCODE及mean/max/stddev；若binary不提供per-query p99/histogram则p99未知，不估算。先做官方 **1s** preflight和完整byte/fallback oracle，再跑正式cohort，de23发布点fresh plan review/guest结果pending；2cfef0f0be随后完成plan review，actual preparation与guest结果仍待回执。文档发现的 **HTTP403/404** attempts与随后primary example.conf/src/dnsperf.1.in成功获取分别保留，不能当runtime失败或通过；此前mutable permanent-invalidation、LevelDB origin选择及TCP lane的已有结果不被此新准备替换。

**DNS官方client线程口径与plan review**（fea24d43c2、2cfef0f0be）：官方per_thread分配下，4thread groups对应 **8sender/receiver OS threads**，**4total sockets/4total outstanding**，每connection一个outstanding；Unbound独立 **4threads**。官方latency行是average与同一行括号(min,max)，adapter读取该格式并保留RCODE，不合成p99。Fresh PLAN REVIEW及actual-code followup无blocking defect；确认原local-data TTL使用time0、private reply ID patching和同connection Native oracle委派的计划语义。此为guest前review/解析修正，不是新科学结果或cohort replay；actual producer/有限预检待执行。

**历史isolated-entry rt-live final stages补列**（fdfdbcfadf、b547e0953c）：ORG转录原parent配置并索引原CSV，未新增compile/load/guest执行。原final entry verdict标签 **preflight04**，execution标签 **paired05**；**4vCPU/1,024MiB**，image SHA256 `ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134`。Manager revision **88fc8c514/LLVM18.1.3/instruction limit1,000,000**，input unit compiler_id **1496379919**，source identities在reported-parent.config.json。均是历史parent-reported settings，不是11-30冻结镜像或本轮预算修改。

下表保留原fields；all/scheduler/busybox scopes重叠，不相加。替换体逐个驻留，配置no-op bodies及unexercised publications均在原functions.csv可见；原差分结果不确立joint kernel replacement或whole-image source equivalence。原calls/costs/host controls各自scope仍保留：

| scope | selected_own_admitted | entry_verified | published | running_in_place | both_versions_executed | differential_failed | unexercised | activation_refused |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 232 | 20 | 19 | 14 | 14 | 0 | 5 | 1 |
| scheduler | 142 | 4 | 4 | 4 | 4 | 0 | 0 | 0 |
| busybox | 100 | 18 | 18 | 14 | 14 | 0 | 4 | 0 |

**原whole-call observations**：仅原wholly-version2窗口；separate-run traces包括调度/observation/BPF stats开销，带符号delta不解释为独立因果加速。完整costs.csv的ratio/p90及calls.csv分布仍原样链接在原记录；下表保留每个函数样本数、median/delta和p99，单位ns：

| function | Native samples | compiled samples | Native median | compiled median | median delta | Native p99 | compiled p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| fault_in_kernel_space | 12474 | 12461 | 100.0 | 180.0 | 80.0 | 871.0 | 1370.0 |
| copy_from_kernel_nofault_allowed | 228 | 228 | 300.0 | 475.0 | 175.0 | 4102.229999999991 | 5152.999999999999 |
| pid_child_should_wake | 149 | 148 | 1251.0 | 1440.0 | 189.0 | 3600.200000000002 | 19930.00000000001 |
| sigaction_compat_abi | 601 | 601 | 391.0 | 340.0 | -51.0 | 3621.0 | 5270.0 |
| __x64_sys_rseq | 113 | 113 | 1641.0 | 2550.0 | 909.0 | 3519.8 | 6979.679999999996 |
| vruntime_eligible | 664 | 763 | 420.0 | 800.0 | 380.0 | 2834.7 | 6727.6 |
| arch_cpu_idle_exit | 504 | 592 | 820.0 | 1310.0 | 490.0 | 2078.5699999999974 | 105011.00000000013 |
| __accumulate_pelt_segments | 589 | 665 | 461.0 | 550.0 | 89.0 | 2977.8000000000006 | 3331.560000000002 |
| swake_up_one | 29 | 35 | 8832.0 | 10311.0 | 1479.0 | 80498.95999999999 | 282629.1399999992 |
| rcu_gp_slow | 102 | 90 | 100.0 | 200.0 | 100.0 | 3358.999999999999 | 7644.809999999996 |
| is_mergeable_anon_vma | 113 | 113 | 1641.0 | 2100.0 | 459.0 | 3733.7999999999997 | 6147.28 |
| __zone_watermark_ok | 336 | 407 | 500.0 | 1010.0 | 510.0 | 3212.999999999998 | 6847.0 |
| inode_just_drop | 276 | 276 | 415.0 | 380.0 | -35.0 | 3351.0 | 6467.75 |
| pid_delete_dentry | 225 | 225 | 930.0 | 1200.0 | 270.0 | 3953.759999999996 | 4291.199999999997 |

原cost-distribution记录 **14functions**，per-function median delta的p10 **-0.4999999999999929ns**、median **229.5ns**、p90 **789.3000000000004ns**、minimum **-51.0ns**、maximum **1479.0ns**；两项delta较低、十二项较高，未把函数/cut的样本当作独立应用运行。DATA核对原24count rows/14cost rows/1distribution row，未执行fresh replay。

**DNS实际应用/组件准备与首个KVM payload失败**（7e7eb63a56、78c7d4662e）：application preparation **3075 rc0 /2.845662s**，实际packages **Unbound1.19.2-1ubuntu3.12 / DNSperf2.14.0-1build2**，host版本/help命令分别 **0/0**。Producer **3076 rc0 /13.700012s**，正好inet_accept/tcp_close **2roots**，auto直到real load仍非actual tier。candidate/control两个host launch准备均 **rc0**、sh-n通过；生成脚本仅把Unbound放/unbound、原nginx在root，使用官方 **5s** DNS warmup；这是host计划，不赋已执行scope结果。

首次finite KVM **3077 rc1 /7.684671s**，unbound-version因缺 **libprotobuf-c.so.1** 在application start/publication/metrics前结束。该library实际已staged，原unbound_files只交binaries给shared resolver，host-default ldd找不到staged-only库。USECASE按既有Memcached payload方式补交staged library families再解transitive dependencies，修的是runner payload mapping，不改component/workload/oracle/benchmark；原3077保留、后续用fresh preflight2，无component rebuild或formal cohort replay。此发布点仍无应用/byte-fallback oracle通过、actual tier/publication或科学吞吐结论，不能把host版本成功和producer0当作guest执行。

**DNS finite KVM3078 / preflight2**（172c0b25c1）：worker **rc0 /19.158412s**，actual **2trusted/0verified、2/2 entries发布恢复、相关errors0、controller0**；Unbound在/unbound、peer nginx root。保留的 **10** 次完整Native/actual response byte比较均相同：before/after、两种transaction IDs、三类fallback、fragment及两pipeline replies；两次实际fast replies的counter delta为 **2hits/100wire bytes**，IDs **0/65535**。这只是有限抽样byte比较，不是benchmark每query body验证；trusted compat提供隔离而非verification。DATA已逐对解码原hex并比较10组bytes、核对actual publication及shutdown。

官方client原输出分别保留Query Statistics与Connection Statistics，单位以下均为ms，不能把TCP connection latency当query latency；这两段只是setup，不做配对收益比：

| setup phase | runtime s | sent/completed | completed queries/s | lost / NOERROR | query mean/min/max/stddev ms | connection attempts/success | connection mean/min/max/stddev ms |
|---|---:|---:|---:|---|---|---|---|
| official1s preflight | 1.000839 | 7410/7410 | 7403.788222 | 0 / 7410 | 0.085/0.005/1.498/0.053 | 4/4 | 200.336/2.267/365.059/191.022 |
| Native5s warmup | 5.000680 | 37157/37157 | 7430.389467 | 0 / 37157 | 0.126/0.012/2.791/0.059 | 4/4 | 146.386/5.541/286.408/120.485 |

两段官方average packet size均request **32B**、response **48B**；kernel上述wire-byte counter独立保留，不混用分母。原output缺 **query-interrupted**、无per-query **p99**，两者unknown而不是0或由max估算。shutdown **0**，drain **0.108930322s**，running PIDs/socket entries **0/0**。3077缺库失败保留，未重建component/正式cohort。正确payload后的两个formal control/candidate launch host dry-runs均 **0**；后续5 alternating pairs/30s每arm仍待正式结果，不以这两个setup绝对值称性能加速。DATA核对raw/dns-tcp-20261130/preflight2/result.json与原dnsperf-preflight.txt/dns-warm.txt及3078 worker receipt。

**VERIFY matched stock/configuration与五对scope计划**（e2ac5ae483）：fresh plan review核对保留Ubuntu **7.1.8-070108-generic /17,478,144B** binary及image-only路径；复用stock/Native/AOT/sched_tick包，无编译或image替换。计划 **8vCPU/4GiB/host0–15、256PG clients/8threads/max_connections288**，PG在/database、HTTP/Redis root，保留实际5s warmup交易数（含0）。四个matched baseline boots为stock shipped、stock bundled-flags、Native、AOT，各 **3×30s image-only/no graph**；stock clock不强制并读回，Native/AOT保留TSC约束。另一个Native boot做 **10×30s/seconds300、9switches、5forward nonoverlap pairs**（0,1至8,9），image/scoped交替；这些image controls保留resident graph/policy0开销，不与前四个graph-free boots合并。反向adjacent comparisons不增算重复次数，scope仍只是tick分支，不是完整PREEMPT_NONE。

先host dry-run及stock-shipped **3×3s** finite preflight，再按同一已有CLI串行5formal commands，独立臂失败也保留；e2发布点preflight及formal均pending；3080有限预检后来已列，协调员19:05/19:12已取消正式stock/config及重复scope pairs（1bac68219a），不据保留数字重启矩阵。Native/AOT分别的throughput gap fraction closed按 **(stock_shipped−stock_adjusted)/(stock_shipped−target)**，negative/>100%保留、零分母undefined；additive decomposition统一分母stock_shipped−AOT，config/adjusted-stock−Native/Native−AOT相加为总gap，另列绝对差。bundled flags仍未统一NO_HZ_FULL/SCHED_MC/build差异，residual不是纯eBPF成本，也不能拆作单flag效应。实际cmdline/clock/8onlineCPUs、PG completion与network issue windows、host/初态/固定顺序/缺instruction witness均待记录，原有未匹配stock/单scope结果仍保留。

**VERIFY stock default-clock finite预检3080**（75eae40888）：job **rc0 /79.897761858s**，actual stock前后clock均 **kvm-clock**，image-only路径 **0components loaded/published**。三个请求3s窗口完成，pgbench/amcheck/controller/guest launch均 **0**，host passedtrue、HTTP continuity/client errors **0**、**7,277 Redis keys全部匹配**、replication resync delta **0**。这是stock真实服务路径setup，不替代后续matched formal比较，不赋stock/Native/AOT成本比。以下保留原CSV全精度；PG按completion/guest realtime，network按issue/host窗口：

| segment | application/side | 窗内计数 | rate/s | p99 ms | median ms | max ms | 分窗seconds |
|---|---|---:|---:|---|---|---|---:|
| 0 | http/peer | 1284 | 424.3920317155046 | 75.3516 | 3.833993 | 1914.847549 | 3.025504495948553 |
| 0 | http/selected | 1408 | 465.3769319746343 | 91.387145 | 3.1316745 | 1909.715702 | 3.025504495948553 |
| 0 | postgres/selected | 0 | 0.0 | undefined (0tx) | undefined (0tx) | undefined (0tx) | 3.033176629 |
| 0 | redis/selected | 677 | 223.76433447928085 | 304.047979 | 4.897893 | 414.755962 | 3.025504495948553 |
| 0 | redis-get/selected | 682 | 225.41695142521348 | 302.832187 | 5.160268 | 415.158479 | 3.025504495948553 |
| 1 | http/peer | 335 | 95.43598789932092 | 559.980774 | 9.080672 | 625.373216 | 3.510206237435341 |
| 1 | http/selected | 760 | 216.51149493577282 | 194.679436 | 2.6625655 | 766.890682 | 3.510206237435341 |
| 1 | postgres/selected | 705 | 220.75513750593277 | 3780.462 | 20.892 | 3824.451 | 3.19358366 |
| 1 | redis/selected | 79 | 22.50580013148165 | 1397.01765 | 78.826576 | 1397.01765 | 3.510206237435341 |
| 1 | redis-get/selected | 81 | 23.075567223417895 | 1396.135113 | 78.906108 | 1396.135113 | 3.510206237435341 |
| 2 | http/peer | 1480 | 491.10131320004626 | 51.08595 | 3.8267425 | 1561.344116 | 3.0136347841471434 |
| 2 | http/selected | 2203 | 731.0109412025013 | 33.418845 | 2.463917 | 1558.797888 | 3.0136347841471434 |
| 2 | postgres/selected | 25376 | 8417.90716298944 | 176.849 | 21.046 | 5571.718 | 3.014525999 |
| 2 | redis/selected | 621 | 206.06345641704644 | 104.341342 | 10.104412 | 1669.44484 | 3.0136347841471434 |
| 2 | redis-get/selected | 627 | 208.05440768677636 | 91.402236 | 10.453118 | 1669.506261 | 3.0136347841471434 |

| segment | host load1 begin/end | max | vCPU wait ms | readable vCPUs | host samples |
|---|---|---:|---:|---:|---:|
| 0 | 11.45/11.50 | 11.5 | 3613.459009 | 8 | 3 |
| 1 | 11.50/11.54 | 11.54 | 4104.738359 | 8 | 3 |
| 2 | 11.54/11.54 | 11.54 | 2330.28994 | 8 | 3 |

PG warmup **0tx**；timed **26,930tx/0failures**，按原completion windows为 **0/705/25,376**，共 **26,081inside+849outside**，initial connection **2,903.954ms**。第一窗0tx，因此p99/median/max为undefined，不是0；一次report格式化尝试先拒绝空p99，随后明确写undefined，未重跑guest。原日志parse errors/missing populations **0/0**。DATA从16network arrays/8PG logs独立重算上述 **15/15** rate/median/p99/max与population，均与原CSV一致；network **18,871=10,237 issue-inside+8,634outside**，**48** 条已分配请求跨自己window end。原host **late_completions=9,897** 另保留，其initial network start+9s completion cutoff不是上述outside population；不混用或相加。原raw在`raw/driver-upgrade/stock-scope-preflight-20261130`，default-clock读回与0component路径已核对，这是75e发布点的后续计划；正式矩阵随后已按协调员19:05/19:12指令取消，仅保留3081已写出的partial数据（1bac68219a）。

**DNS正式cohort3079：五对全部十臂**（800d6e2ccf）：同一Native Unbound/local record/config与同一Native加scoped receive组件，4vCPU/2GiB、4concurrent clients/4outstanding、4thread groups（8sender/receiver OS threads）、root nginx邻居，计划单cohort完成 **5pairs/10arms**，无replay。DNS per-query p99仍无数据；下面是官方completed queries/s与query mean/min/max/stddev，不能混入Connection Statistics或由max推p99。

五个paired ratios **9.734151/6.858800/10.438653/6.020009/8.012075**，median **8.012075×（+701.207506%）**，range **6.020009–10.438653×**；paired absolute increase median **7,816.240744queries/s**、mean latency delta median **−0.216000ms**。五个DNS方向均正。Root peer throughput paired median **−3.596641%**、p99 delta median **−0.210000ms**，全部正/负差与adverse tails逐对保留；这是带resource effects的共存观察，不是no-interference保证或quiet-host常数。

| pair | arm | DNS sent/completed | lost | completed queries/s | Query mean/min/max/stddev ms | peer HTTP req/s | peer p99 ms |
|---|---|---|---:|---:|---|---:|---:|
| 0 | control | 30173/30173 | 0 | 1005.738908 | 0.221000/0.011000/35.162000/0.696000 | 34885.05 | 11.06 |
| 0 | candidate | 293707/293706 | 1 | 9790.013990 | 0.063000/0.004000/41.445000/0.367000 | 33630.36 | 9.13 |
| 1 | candidate | 264650/264650 | 0 | 8821.636967 | 0.080000/0.004000/60.695000/0.639000 | 25823.46 | 36.01 |
| 1 | control | 38586/38586 | 0 | 1286.177878 | 0.308000/0.011000/38.352000/0.756000 | 35380.58 | 11.76 |
| 2 | control | 25840/25840 | 0 | 861.257830 | 0.276000/0.011000/56.719000/0.964000 | 28230.80 | 10.65 |
| 2 | candidate | 269713/269713 | 0 | 8990.371899 | 0.060000/0.004000/36.498000/0.262000 | 34045.66 | 10.44 |
| 3 | candidate | 246981/246981 | 0 | 8232.616851 | 0.086000/0.004000/32.153000/0.298000 | 33513.08 | 35.46 |
| 3 | control | 41027/41027 | 0 | 1367.542233 | 0.320000/0.011000/76.636000/0.817000 | 34467.53 | 219.03 |
| 4 | control | 33441/33441 | 0 | 1114.682983 | 0.229000/0.011000/24.571000/0.558000 | 36028.18 | 8.97 |
| 4 | candidate | 267971/267971 | 0 | 8930.923727 | 0.102000/0.004000/131.437000/1.043000 | 22923.41 | 60.02 |

| pair | DNS candidate/control ratio | DNS delta queries/s | Query mean delta ms | peer throughput delta % | peer p99 delta ms |
|---|---:|---:|---:|---:|---:|
| 0 | 9.734151 | +8784.275082 | -0.158000 | -3.596641 | -1.930000 |
| 1 | 6.858800 | +7535.459089 | -0.228000 | -27.012333 | +24.250000 |
| 2 | 10.438653 | +8129.114069 | -0.216000 | +20.597574 | -0.210000 |
| 3 | 6.020009 | +6865.074618 | -0.234000 | -2.769128 | -183.570000 |
| 4 | 8.012075 | +7816.240744 | -0.127000 | -36.373666 | +51.050000 |

| pair | arm | host wait s（last-readable） | host load1 max | marker/benchmark window s | official DNSperf runtime s | final vCPU missing | connections attempts/success | shutdown drain s |
|---|---|---:|---:|---:|---:|---:|---|---:|
| 0 | control | 9.219661 | 16.40 | 30.241519 | 30.000828 | 0 | 4/4 | 0.105185222 |
| 0 | candidate | 8.946729 | 20.81 | 35.131073 | 30.000570 | 0 | 6/6 | 0.058968084 |
| 1 | candidate | 26.811237 | 24.22 | 30.206543 | 30.000101 | 0 | 8/8 | 0.093810436 |
| 1 | control | 8.974917 | 22.09 | 30.152961 | 30.000516 | 4 | 4/4 | 0.051012482 |
| 2 | control | 16.710374 | 17.95 | 30.262170 | 30.002630 | 0 | 4/4 | 0.262883229 |
| 2 | candidate | 5.885146 | 13.16 | 30.108942 | 30.000205 | 0 | 4/4 | 0.167809835 |
| 3 | candidate | 4.698962 | 14.70 | 30.861723 | 30.000303 | 3 | 8/8 | 0.118262314 |
| 3 | control | 5.812880 | 15.53 | 30.159956 | 30.000536 | 4 | 4/4 | 0.109573127 |
| 4 | control | 9.802821 | 16.37 | 30.218125 | 30.000458 | 4 | 4/4 | 0.051541452 |
| 4 | candidate | 24.743663 | 12.94 | 30.142548 | 30.004847 | 4 | 4/4 | 0.058335852 |

**DNS3079完整性、实际执行与host限界**：worker rc **0**。全10arms **1,512,089 sent/1,512,088 completed**，所有completed RCODE为NOERROR；**pair0 candidate sent293,707/completed293,706/lost1**，其余lost0，不能称cohort零丢失。其stdout保留Timeout msgid9068；official runtime **30.000570s** 与含5s timeout drain的marker/benchmark **35.145125s** 分开，主指标保留官方QPS，不将completed除以drain window。四个clients是并发数，不是整个运行connection attempts总数；controls各4attempts，candidates按pair为 **6/8/4/8/4**，全部成功。

五个candidate实际各 **2trusted/0verified、2/2entries发布恢复、errors0**，controller/launch/client/shutdown状态均0，剩余PIDs/socket entries均0，drain **0.051012–0.262883s**；trusted compat提供隔离，不是verification。Candidate累计 **1,343,021 completed=1,343,021 fast hits、67,151,050wire bytes**，每framed response **50B**，control fast hits0。Hit fraction分母为completed，不是1,343,022 sent；该计数关系与client独立输出匹配，不等于timed全部1.5M完整body比较。各臂before/after **20** 个full-byte样本均匹配same-connection forced-Native oracle；ID edges/fallback/fragment/pipeline仍是3078的有限样本，3077失败保留。Local record/config在arm内immutable，不扩为recursive DNS/DNSSEC/reload coherence、通用cache所有权、UDP或dnsdist优势。

全部 **9,596,201 peer HTTP requests** 的socket/HTTP errors为0，但吞吐/尾部有上表成本：pair1 peer p99 **+24.25ms**、pair4 **+51.05ms**，pair3 control本身 **219.03ms**，不删除大值。所有arms共享host pool，与VERIFY3080及后续3081有时间重叠（含最后candidate），不把重叠直接当成某个性能差的原因。Separate boots/cache、交替顺序与host变化限制精确因果常数；保留五对全range，不按quiet-host或方向筛选。Guest CPU counters全部unknown；**19** 个final vCPU samples缺失，具体pair1control4、pair3candidate CPUs1–3、pair3control4、pair4双臂各4；wait只覆盖last-readable，不冒充精确whole-window值。

源fresh独立RESULT REVIEW完成。记录 **337 program observations**，两个root各 **145** 次、runstats0，**145positive scope queries/observer errors0**，与实际reply counter分开，不以query活动代替instruction witness。Kernel BUG/Oops/WARNING/OOM/panic **0**，保留 **70libbpf-skipping/10legacy-stack notices**。DATA另独立解析 **10DNSperf+10wrk** 原文，复算 **5** ratios/deltas/medians、核对20raw bytepairs、五actual receipts与每armshutdown/drain，以及query/peer总计数，均匹配。raw在`raw/dns-tcp-20261130/cohort`；协调员19:05取消新的stock/profile/repeated-preemption任务，不撤掉这份Native-vs-Native-plus-component记录。

**Stock comparison已取消：3081全部保留数字**（1bac68219a）：协调员 **19:05/19:12** 取消新的prebuilt/unmodified-kernel比较、profile及repeated-preemption任务；没有后续stock-adjusted/Native/AOT/五对scope arm开始。3080与3081保留，不用于重启已取消矩阵；既有Native-vs-Native-plus-component用例不撤掉。新增stock-comparison launcher/active stock-config及本次stock boot/argument/clock adapters已移除，requested command bytes归档为stock-requested-commands.json.gz；既有Native/AOT路径保留，两modules Python syntax通过，无新guest/compiler/image操作。

**3081 queue Killed、receipt rc1 /151.077300026s**。首个stock boot有三个segment-end markers，但 **0个matrix arms完成full report**，仅host workers保留 **12network rows**；PG final logs/guest export缺失，所有这些窗口的PG rate/p99及guest-side checks均unknown，不填0。Host report **passedtrue、errors0/HTTP continuity0、8,000Redis keys全部匹配、resync delta0**，不能替代缺失的guest report。取消后按PID/start_ticks检查 **6** 个journaled process identities，**0** matching non-zombie processes；这是所记录目标集合，不是全机器进程结论。

| segment | service/side | requests | rate/s | p99 ms | median ms | max ms | host window s | after-own-window completions |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | http/selected | 21916 | 733.5275999241234 | 29.24832 | 2.514944 | 3206.856378 | 29.877539716660976 | 4 |
| 0 | http/peer | 24132 | 807.6970268921767 | 29.22056 | 2.31469 | 3301.430181 | 29.877539716660976 | 4 |
| 0 | redis/selected | 7825 | 261.9024214914339 | 81.284087 | 5.347745 | 3190.292925 | 29.877539716660976 | 4 |
| 0 | redis-get/selected | 7824 | 261.86895153341584 | 78.45571 | 5.3854455 | 3041.067566 | 29.877539716660976 | 4 |
| 1 | http/selected | 31006 | 1031.1090216609202 | 21.309707 | 2.363256 | 1239.748357 | 30.070535073056817 | 4 |
| 1 | http/peer | 31491 | 1047.2377669200812 | 21.097253 | 2.351656 | 1243.50263 | 30.070535073056817 | 4 |
| 1 | redis/selected | 11484 | 381.9020836210413 | 67.620051 | 4.2908485 | 227.613701 | 30.070535073056817 | 4 |
| 1 | redis-get/selected | 11547 | 383.99715774748904 | 67.866815 | 4.220842 | 228.58149 | 30.070535073056817 | 4 |
| 2 | http/selected | 30565 | 1012.8501143040983 | 22.972601 | 2.466069 | 571.31578 | 30.177219282835722 | 4 |
| 2 | http/peer | 30509 | 1010.9944098578026 | 22.237346 | 2.51255 | 572.934272 | 30.177219282835722 | 4 |
| 2 | redis/selected | 10771 | 356.924867697348 | 78.341754 | 3.921787 | 195.394914 | 30.177219282835722 | 4 |
| 2 | redis-get/selected | 10887 | 360.76882690753206 | 75.293756 | 3.840125 | 195.101418 | 30.177219282835722 | 4 |

| segment | host load1 begin/end | max | vCPU wait ms | readable vCPUs | host samples |
|---|---|---:|---:|---:|---:|
| 0 | 11.27/10.71 | 11.33 | 2238.86435 | 8 | 26 |
| 1 | 10.71/11.04 | 11.41 | 1531.82194 | 8 | 26 |
| 2 | 11.04/10.78 | 11.2 | 1710.02791 | 8 | 25 |

DATA从原 **16network arrays** 重算12行N/rate/median/p99/max及population均匹配。Network **239,607=229,957 issue-inside+9,650outside**，另 **48** 条窗内请求跨自己的window end；原host **late_completions=10,927** 是initial network start+90s completion cutoff，单列、不当作outside。Stock3081 actual clock readback/PG检查缺失不补造；3080的kvm-clock结果仍只属于3080。Raw在`raw/driver-upgrade/stock-scope-stock-shipped-20261130`；不做未完成跨kernel成本分解，不续跑或补对照。

**Headline components normal-verifier输入与15条历史回执**（0209f4b827、da21d1764e、933e8891df、4481c10fe6）：保留的 **8package maps/11root identities**，join existing object maps，不重编译，所有诊断entry请求verified；只做normal load，无trusted retry、无publication/JIT-body export/service measurement。它们不是§十final-image census的同一population，也不改变旧trusted服务数值。同名inet_accept/tcp_close在HTTP与Memcached中是各自object identity，两版本wakeup_preempt_fair也分开。

初诊 **3084/trial1796066133387321365 worker1 /6.928129s**，11条记录为 **1verified/6rejected/4load_infrastructure**。TTWU_QUEUE-off原body正常接受：**2instructions/0stack/221µs verification**。四个HTTP/Memcached条目 **−22且verifier diagnostic空**，不是verifier refusal；stderr指出bpffs未挂载，uc1_http_sock/uc1_http_zero auto-pin失败。实际ELFs为HTTP **93,760/36,840B**、Memcached **59,144/36,840B**，不是压缩transport。共享exporter补一行guest bpffs setup后，仅重试四条，HTTP3086与Memcached3087分guest避免同名pin maps串用；原四infrastructure记录保留。

3086/trial1796066550327355564、3087/trial1796066551328712917均 **worker0**，每个inet_accept **−13/insn5** rejected、tcp_close **0** verified。全部 **15rows=3verified+8rejected+4historical infrastructure**；对11root identities取latest为 **3verified/8rejected/0unresolved infrastructure**。三accepted identities为TTWU和两套tcp_close，不冒充三个不同函数或整个HTTP/Memcached组件已verified。实际每条如下：

| job | component（原CSV identity） | function/program | status | load errno | instruction | first diagnostic（原值） |
|---|---|---|---|---:|---|---|
| 3084 | preempt-none-20261130 | sched_tick | rejected | -13 | 39 | R7 invalid mem access 'ptr_or_null_' |
| 3084 | nginx-http-component-20261128 | inet_accept | load_infrastructure | -22 | — | 空（load_infrastructure） |
| 3084 | nginx-http-component-20261128 | tcp_close | load_infrastructure | -22 | — | 空（load_infrastructure） |
| 3084 | memcached-tcp-20261130/component | inet_accept | load_infrastructure | -22 | — | 空（load_infrastructure） |
| 3084 | memcached-tcp-20261130/component | tcp_close | load_infrastructure | -22 | — | 空（load_infrastructure） |
| 3084 | slab-free-zeroing-20261130 | kmem_cache_free | rejected | -22 | 14 | math between mem_or_null pointer and register with unbounded min value is not allowed |
| 3084 | slab-free-zeroing-20261130 | kfree | rejected | -22 | — | recursive call from __wk_btf_667265655f746f5f7061727469616c5f6c697374() to kfree() |
| 3084 | scheduler-next-buddy-20261130 | wakeup_preempt_fair | rejected | -13 | 4 | R6 invalid mem access 'rcu_untrusted_ptr_or_null_' |
| 3084 | scheduler-ni-random-off-20261130 | pick_next_task_fair | rejected | -13 | 2672 | R2 invalid mem access 'trusted_ptr_or_null_' |
| 3084 | scheduler-wakeup-off-20261130 | wakeup_preempt_fair | rejected | -13 | 1 | R1 invalid mem access 'rcu_untrusted_ptr_or_null_' |
| 3084 | scheduler-ttwu-off-retained-20261130 | ttwu_queue_wakelist | verified | 0 | — | no terminating verifier diagnostic |
| 3086 | http | inet_accept | rejected | -13 | 5 | R1 invalid mem access 'untrusted_ptr_or_null_' |
| 3086 | http | tcp_close | verified | 0 | — | no terminating verifier diagnostic |
| 3087 | memcached | inet_accept | rejected | -13 | 5 | R1 invalid mem access 'untrusted_ptr_or_null_' |
| 3087 | memcached | tcp_close | verified | 0 | — | no terminating verifier diagnostic |

首拒绝位置分别是unchanged af_inet.c sock->sk之后的sk_prot read、rq->donor/task状态read、rq_pin_lock clock flags、prev->dl_server write、page_64.h地址运算及free_to_partial_list递归call cycle；这些不是changed feature predicate造成的首拒绝，不据此改unchanged Linux、加runtime null guards或改verifier/compiler/image。原exporter **tree/inputs/exporter/image_export /3,895,360B /mtime2026-11-29 15:15UTC** 老于当前loader source；stderr实际 **workers1**，尽管请求load-jobs0且guest4CPU，不称已parallel加载。源独立review核对11初诊记录与raw verdict/load **0differences**，auto/trusted请求被unconditional normal flag误及的pre-commit问题在529f6c27da阶段已修正为仅all-explicit-verified manifest选择（后续93b8f07caa扩至含verified的显式verified/trusted manifest，auto仍不变），最终review **0remaining blockers**。

**TTWU normal-mode service host准备**（529f6c27da、933e8891df）：复用原object，经census_tiers得到 **1verified request/0trusted requests**，combined prefix映射回source object并保留原combined数据；package request不是actual tier。既有runner只对全explicit-verified manifest选择normal verified loading，auto/trusted走原command；source为3行变动/1行移除，无新configuration/test代码。Package/service host dry-runs通过，**4shells/738staged files/4vCPU8192MiB**，Python compilation通过，原ttwu-config三phases不变。3085请求 **VIEW/kvm/10GiB reference**、提交前available **27GiB**；实际publication和服务结果见下一段，不把host准备当执行。

**TTWU normal-verified实际服务3085**（4481c10fe6）：worker **rc0 /100.988910s**，原body、原ttwu-config和三phase不变，normal-request package通过实际normal loading；global-off及PG-scoped两receipt各 **1verified/0trusted、1/1linked/restored、publication/restoration errors0/0、refused0/pipelinebugs0**。image/default phase无发布。旧3056两receipt各0verified/1trusted仍保留，旧6行CSV与原字段逐项相同；只新增job/execution_mode，不把两次不同host/状态的cohort当作verified-vs-trusted性能配对。

| phase | application | rate/s | latency ms | latency metric | actual publication tier |
|---|---|---:|---:|---|---|
| global-on | nginx | 14924.67 | 106.35 | p99 | 无发布（image） |
| global-on | postgres | 60946.603862 | 4.102 | average | 无发布（image） |
| global-off | nginx | 15800.0 | 609.07 | p99 | 1verified/0trusted |
| global-off | postgres | 78708.952529 | 3.176 | average | 1verified/0trusted |
| nginx-on-postgres-off | nginx | 14260.85 | 36.67 | p99 | 1verified/0trusted |
| nginx-on-postgres-off | postgres | 84943.903391 | 2.943 | average | 1verified/0trusted |

**同3085固定顺序窗的观察差**（不是独立因果或复本；NGINX为p99、PG为mean）：

| application | global-off/image rate % | scoped/image rate % | scoped/global-off rate % | global-off−image latency ms | scoped−global-off latency ms |
|---|---:|---:|---:|---:|---:|
| nginx | +5.864987 | -4.447804 | -9.741456 | +502.720000 | -572.400000 |
| postgres | +29.144116 | +39.374301 | +7.921527 | -0.926000 | -0.233000 |

全部6timed、6warmup、3controller statuses **0**；HTTP/socket/PG errors均 **0**，但PG warmup tx是 **0/335,714/298,688**，不能以rc0说首窗有效预热。DATA原文计数timed tx **1,083,927/1,556,273/1,680,560**（共 **4,320,760**），failed各0；timed initialconnection **2,295.301/304.356/291.489ms**，TPS是pgbench原without-initial-connection口径。PG latency是average，不发明p99。

Host **load1 max10.28/70samples/80.094084231s**；4vCPU wait **271.73558ms** 覆盖 **79.161439592s** last-readable span，**4final samples** teardown后均不可读。固定window order、shared host/shared application state限制归因；scope仍是current PostgreSQL waker，不外推wakee/softirq隔离或instruction hit。源记录两次实际verified tiers；DATA另读6个wrk/pgbench原输出、15status与2publication JSON均匹配，publication execution_tier=verified且load/verified errors0；保留前3056全部绝对值/初态/限制，不以这里数字替换旧trusted结果。raw `raw/realtime/scheduler-ttwu-normal-20261130`。

**Scheduler追加screening与后续admission口径**（90d185f0a9、598dcd0738、3020c993c8）：312 retained path records中named-workload scan得 **106non-merge** sched/core/fair/other commits（不含sched_ext），仅 **2** messages命中tested vocabulary：cyclictest/Clang。前者依赖后期flat hierarchy，frozen fair.c/sched.h **h_curr occurrences0**、保留find_matching_se；后者cache-aware placement/hybrid topology不在frozen实现。Broader primary搜索PG **7**（含非scheduler项目）、schbench **0**、tbench **0**、newidle+latency **0**，另inspect **10** 个CPU-fix full messages；这些是搜索计数，不是全科学coverage或“不存在fix”证明。51b0e68c是source-compatible correctness candidate但原patch/message无应用性能数。0e05a469c294的外部pgbench **1024clients/96-vCPU arm64/0.38×** 属可能的memory-policy case，不是本机测量或CPU-scheduler交付，此screening新增component/guest **0/0**。

随后598/3020按当前17:35任务纠正了过窄的“commit message必须含应用slowdown”筛选条件，推进两个layout-compatible upstream EEVDF修复，不等待不同brief，也不伪称upstream quantified regression reproduction。两patch同日2026-09-10：**9a8bc9bb4c3f** 初始化max_slice、**51b0e68cfa0a** copy/rotation三augmented fields；整体一component/三requested bodies **__enqueue_entity/__dequeue_entity/min_vruntime_cb_rotate**，不隔离per-patch因果或改paper/RQ。Host producer dry-run **0**、zero-fuzz forward projection **0**，**62patch lines/2085B**，本flat TU引入upstream macro **1117B**；Native out-of-line rotate entry **172B**，Native disassembly显示enqueue tail-call insertion、dequeue inline copy/erase再调用erase-colour，因此单换rotate名字不足以覆盖实际inline工作。Source provider graph仍需实际artifact验证，不以三个root名当作已验证graph。

EEVDF fresh plan review无使比较失效的defect，允许现有producer/finite preflight；此发布点 **0guest/actual tier未知**。计划8vCPU/4GiB/host0–15、PG256clients/8threads/max_connections288，原snapshot/5s warmup、rootHTTP/Redis、3×3s setup后3×30s Native/scoped/restore一次。作用域为executing-task /database，不是entity ownership/private runqueue；shared cached fields可跨rollback存留，initial staging已短暂选proposal，rollback仅回原code selection不是pristine state reset。Full invariant restoration、完整scheduler替换/预期speedup均不由host准备推出；取消stock/profile/repeated-preemption任务仍取消。

**BBR新19:25 socket local-port计划**（6cb4b7c599）：协调员显式授权从缺失creating-cgroup数据改为local TCP port policy。全球发布tcp_init_congestion_control，目标map-backed **8080**（network byte order），Redis **6379**不选；match的新socket用fresh component-owned BBR table/init，others走原body。不是creating-cgroup ownership isolation，旧owner缺失诊断保留。Requested **18bodies/Native C ABI、9callable callbacks**，现有Source storage/initializer；const-volatile target必须在emitted object保留实际BPF data-map read，尚未据此声称已emit/constant-fold结果。所有program/data owners持至VM shutdown，无cubictcp alias/inherited callbacks/algorithm reinit或new socket hook/kernel/verifier/image变更。计划复用3035 services/payloads、4vCPU4GiB、两个20ms QEMU periodic buffers、3×30s image/BBRport/restore，每phasefresh8HTTP/4SET/4GET连接；所有WAIT/key/replication/errors及晚完成保留。Host dry/finite/plan-review与formal回执尚无结果，不扩为complete socket-isolation proof。

**Mixed normal-close service receipts**（93b8f07caa、73763908cd、74d67cdda4）：HTTP/Mem manifests各1verified request/1trusted request、原objects；runner现用既有normal option处理含verified的显式verified/trusted manifests，auto不变。4insertions/1deletion；shell/Python compilation通过、Apache671/Mem675staged files齐全。3088/3089各VIEW kvm2GiB reference、26GiB available；各一个30s candidate，无新Native control/五对序列。实际均 **tcp_close verified / inet_accept trusted**，normal inet_accept首拒绝在unchanged path；每次2/2发布恢复、errors/refused/pipeline0、两个load/bind0。Arena/trusted部分提供隔离，不提供verification；不称全图verified或verification overhead因果比较。

| 作业 / metric | selected rate / p99 ms | nginx peer rate / p99 ms | requests / fast hits / queued B | host maxload / wait ms / window s / samples / final missing |
|---|---|---|---|---|
| 3088 Apache | 55699.48 / 14.91 | 11527.73 / 31.54 | 1675619 / 1675648 / 7208637696 | 7.3 / 57432.698796 / 30.066688015 / 27 / 0 |
| 3089 Memcached GET | 64157.31 / 9.343 | 12263.48 / 31.60 | 1924725 / 1924725 / 542772450 | 7.3 / 53478.906724 / 30.588251072 / 28 / 4 |

Apache fast-hit多 **29**，share **1.0000173070369816**是counter/window边界，不当成逐请求双射。Mem readable span **28.779491928s**，两guest CPU counters均unknown。Queue/controller/benchmark/complete均0、各两benchmark commands0、integrity0/shutdown0/sockets0/PIDs0；drain分别 **1.034154957 / 0.078809680s**。DATA核对3wrk+1memtier原始指标、两实际pub、4before/after bytepairs及statuses一致。独立source review0blockers；保留旧trusted cohorts/Native controls，shared host和单candidate限制随数字报告。

**Callback2509 object identity**（a740570132）：frozen c6426300d8 Native、immutable2470 package、4vCPU2GiB/host0–3，11×30s segments/10updates；continuous HTTP/Redis-AOF/PostgreSQL c16j4/libbpf build。Untimed诊断在loader/controller退出后100writes、保留10FD（不是BPF program refs）。Functional pass，实际 **842trusted/0normal-verified**、entries **800/800**、ops **36/36**、errors0；Redis **8000/0mismatch/0clienterror**，builds **44/0build-ELF-validationerrors**；原Frozen CC/LD/AR **0/0/0**字段原样保留。Trusted compat提供隔离，不提供verification。

完整queue-call boundary joins和stock queue/start/end triples各 **1819**，post-loader完成 **100**；同CPU/PID的entry/return边界各仅一个queue event，work/callback/inode/device两端一致，不用nearest timestamp。全部100直接识别device254:0上10kept inodes15、17、20–27、每个10triples；Linux kernel dev_t按major/minor解码。**58**另外处于同object唯一write interval；**42**不作唯一source-write归因；containing interval内queue PID与witness PID匹配 **0**。DATA独立CSV重数100inode-match/58object-write-match/0PID-write-match与10×10inode一致；100object identity不等于100per-write provenance。Unmatched/pending/running/unreturned **0**；release probe errors **0**、callback probe errors **2**，unsupported constructor-return/process_one_work-entry probes仍EINVAL，queue/queue_return及3stock event probes启用。

同boot BPF_PROG_INFO/BTF将private ext4_end_io_rsv_work与program158关联；post-loader conservative marker **840.430000s**，last callback end **841.054573s**，同address bpf_jit_free **entry911.030919s**，晚 **69.976346s**。本run无observed callback-after-cleanup/panic；function entry不是physical-page reclamation witness，也不是complete escape coverage或historical2472修复证明。旧2507的1830triples/100post-loader/1write-PID correlation/99other-PID来源unknown保持独立，不能拿2509files回填。2294 corrected release与2295 retention regression已存在；本run用2470，不能据此声称验证2294。Reader2510rc0、requested attachments missing0、每CSV<1MB；完整archives/segments/app observations/raw-queue-records.csv都保留，无新gate/runtime admission。

2509 HTTP continuity两端330s：selected **2911667requests/maxgap7818.223557ms**，peer **2798897/maxgap1029.460340ms**，两端connection errors0/passedTrue；gap随结果保留。下表是原native-segments.csv的66条application/segment观测，含窗口外晚完成；一次boot的连续状态，不当66次独立重复。

| segment / variant / app / side | requests / rate | p99 / median / max ms | completions after end | duration s / host maxload / wait ms / readable vCPUs |
|---|---|---|---|---|
| 0/image/http/selected | 73924/2449.0059232566136 | 8.793416/0.924069/259.794343 | 4 | 30.185308781000458/8.85/24054.87564/4 |
| 0/image/http/peer | 71760/2377.315419253485 | 9.009838/0.940825/256.933396 | 4 | 30.185308781000458/8.85/24054.87564/4 |
| 0/image/redis/selected | 31248/1035.2055772133904 | 22.897057/1.865888/253.328893 | 4 | 30.185308781000458/8.85/24054.87564/4 |
| 0/image/redis-get/selected | 31578/1046.1380477868804 | 22.709902/1.829477/254.261497 | 4 | 30.185308781000458/8.85/24054.87564/4 |
| 1/upstream/http/selected | 77178/2556.8148710083265 | 8.710553/0.8219505/360.147123 | 4 | 30.185212419999516/8.22/23700.271896/4 |
| 1/upstream/http/peer | 64421/2134.190712446907 | 9.72724/1.059293/359.289488 | 4 | 30.185212419999516/8.22/23700.271896/4 |
| 1/upstream/redis/selected | 32410/1073.7045527142432 | 28.353302/1.510092/340.410629 | 4 | 30.185212419999516/8.22/23700.271896/4 |
| 1/upstream/redis-get/selected | 32440/1074.6984168481965 | 28.156743/1.5086805/341.026311 | 4 | 30.185212419999516/8.22/23700.271896/4 |
| 2/image/http/selected | 77126/2581.630818358337 | 8.755375/0.7940715/273.01902 | 4 | 29.874914512000032/8.49/23958.149139/4 |
| 2/image/http/peer | 72386/2422.969276478575 | 8.826152/0.889418/272.185813 | 4 | 29.874914512000032/8.49/23958.149139/4 |
| 2/image/redis/selected | 27169/909.4251964833863 | 31.161411/1.979081/284.853654 | 4 | 29.874914512000032/8.49/23958.149139/4 |
| 2/image/redis-get/selected | 27333/914.9147519408297 | 30.575553/1.945527/285.915317 | 4 | 29.874914512000032/8.49/23958.149139/4 |
| 3/upstream/http/selected | 75909/2557.5799537655053 | 8.725813/0.807158/110.162016 | 4 | 29.68001054600063/8.49/23712.142039/4 |
| 3/upstream/http/peer | 63977/2155.558533270834 | 9.923816/1.04305/109.457628 | 4 | 29.68001054600063/8.49/23712.142039/4 |
| 3/upstream/redis/selected | 27582/929.3123382571258 | 30.874074/2.003008/105.053772 | 4 | 29.68001054600063/8.49/23712.142039/4 |
| 3/upstream/redis-get/selected | 27807/936.8931980971611 | 30.437336/1.992099/105.36889 | 4 | 29.68001054600063/8.49/23712.142039/4 |
| 4/image/http/selected | 80550/2667.979023168673 | 8.567083/0.754581/320.119814 | 4 | 30.191391799000485/8.23/23949.356343/4 |
| 4/image/http/peer | 64816/2146.837099512113 | 9.661476/1.08092/318.36238 | 4 | 30.191391799000485/8.23/23949.356343/4 |
| 4/image/redis/selected | 28718/951.1982816555923 | 25.211165/2.054491/321.365002 | 4 | 30.191391799000485/8.23/23949.356343/4 |
| 4/image/redis-get/selected | 28800/953.9142876133803 | 25.414741/2.043906/322.97759 | 4 | 30.191391799000485/8.23/23949.356343/4 |
| 5/upstream/http/selected | 76815/2547.62650798745 | 8.795514/0.827581/409.519477 | 4 | 30.15159394800048/8.15/24004.70235/4 |
| 5/upstream/http/peer | 70004/2321.73463601059 | 9.301851/0.9279215/409.059482 | 4 | 30.15159394800048/8.15/24004.70235/4 |
| 5/upstream/redis/selected | 27904/925.4568779389678 | 32.22813/1.828443/299.2151 | 4 | 30.15159394800048/8.15/24004.70235/4 |
| 5/upstream/redis-get/selected | 28176/934.4779598913544 | 32.492247/1.808198/300.087713 | 4 | 30.15159394800048/8.15/24004.70235/4 |
| 6/image/http/selected | 79061/2646.844130550268 | 8.433317/0.794974/487.286776 | 4 | 29.869911524999225/8.38/24365.702948/4 |
| 6/image/http/peer | 70976/2376.1704128449655 | 8.926768/0.922782/489.187948 | 4 | 29.869911524999225/8.38/24365.702948/4 |
| 6/image/redis/selected | 32609/1091.7005888252575 | 25.086361/1.562933/488.808272 | 4 | 29.869911524999225/8.38/24365.702948/4 |
| 6/image/redis-get/selected | 32568/1090.327970096016 | 25.152127/1.562649/488.455515 | 4 | 29.869911524999225/8.38/24365.702948/4 |
| 7/upstream/http/selected | 75866/2515.771524424969 | 8.502709/0.8523945/347.729033 | 4 | 30.156156575999375/8.16/24272.474704/4 |
| 7/upstream/http/peer | 69878/2317.205106157804 | 9.14839/0.9330925/321.298612 | 4 | 30.156156575999375/8.16/24272.474704/4 |
| 7/upstream/redis/selected | 28385/941.2671647484083 | 27.899971/1.938829/395.084237 | 4 | 30.156156575999375/8.16/24272.474704/4 |
| 7/upstream/redis-get/selected | 28432/942.8257187996035 | 28.326519/1.9347465/348.061519 | 4 | 30.156156575999375/8.16/24272.474704/4 |
| 8/image/http/selected | 76241/2560.134024229351 | 8.347639/0.857392/562.46302 | 4 | 29.780081542000516/8.07/24060.580613/4 |
| 8/image/http/peer | 67832/2277.7640787965183 | 9.378397/1.0036505/559.749109 | 4 | 29.780081542000516/8.07/24060.580613/4 |
| 8/image/redis/selected | 34168/1147.3440712984939 | 23.687025/1.493122/570.731293 | 4 | 29.780081542000516/8.07/24060.580613/4 |
| 8/image/redis-get/selected | 34205/1148.586512490195 | 23.867312/1.492671/571.125924 | 4 | 29.780081542000516/8.07/24060.580613/4 |
| 9/upstream/http/selected | 77345/2561.4324571869493 | 8.449888/0.838431/441.827899 | 4 | 30.195994347999658/8.65/24236.336933/4 |
| 9/upstream/http/peer | 67862/2247.3841800972364 | 9.635501/0.968729/438.941066 | 4 | 30.195994347999658/8.65/24236.336933/4 |
| 9/upstream/redis/selected | 28562/945.8870494818494 | 31.433157/1.7007415/503.588685 | 4 | 30.195994347999658/8.65/24236.336933/4 |
| 9/upstream/redis-get/selected | 28688/950.0597883738989 | 31.839412/1.7000615/503.49575 | 4 | 30.195994347999658/8.65/24236.336933/4 |
| 10/image/http/selected | 83954/2772.8906652318456 | 7.978414/0.760405/332.836304 | 4 | 30.276707643999544/9.03/24412.724354/4 |
| 10/image/http/peer | 66408/2193.3692652728446 | 9.142464/1.06004/332.317169 | 4 | 30.276707643999544/9.03/24412.724354/4 |
| 10/image/redis/selected | 30189/997.1031313896203 | 24.040862/1.884493/334.549164 | 4 | 30.276707643999544/9.03/24412.724354/4 |
| 10/image/redis-get/selected | 30296/1000.6372012514472 | 23.967086/1.8700925/332.001178 | 4 | 30.276707643999544/9.03/24412.724354/4 |
| 0/image/postgres/selected | 16191/536.3867607738737 | 184.589/16.281/567.037 |  | 30.185308781000458/8.85/24054.87564/4 |
| 1/upstream/postgres/selected | 14709/487.29158487731576 | 230.59/16.477/1063.821 |  | 30.185212419999516/8.22/23700.271896/4 |
| 2/image/postgres/selected | 14485/484.8549439089349 | 219.489/17.368/583.71 |  | 29.874914512000032/8.49/23958.149139/4 |
| 3/upstream/postgres/selected | 14885/501.5159943063345 | 213.968/17.64/695.2 |  | 29.68001054600063/8.49/23712.142039/4 |
| 4/image/postgres/selected | 15076/499.34763194650424 | 192.934/17.8325/525.327 |  | 30.191391799000485/8.23/23949.356343/4 |
| 5/upstream/postgres/selected | 13117/435.0350440053555 | 265.291/18.765/870.908 |  | 30.15159394800048/8.15/24004.70235/4 |
| 6/image/postgres/selected | 14897/498.72929779293634 | 215.611/16.306/685.855 |  | 29.869911524999225/8.38/24365.702948/4 |
| 7/upstream/postgres/selected | 13713/454.73301497956396 | 226.386/18.762/585.218 |  | 30.156156575999375/8.16/24272.474704/4 |
| 8/image/postgres/selected | 16735/561.9527930572551 | 207.733/13.539/751.8 |  | 29.780081542000516/8.07/24060.580613/4 |
| 9/upstream/postgres/selected | 14633/484.6007000583959 | 237.861/16.606/682.294 |  | 30.195994347999658/8.65/24236.336933/4 |
| 10/image/postgres/selected | 14618/482.8133947680768 | 221.003/17.3535/821.97 |  | 30.276707643999544/9.03/24412.724354/4 |
| 0/image/build/selected | 4/0.1325147948301831 | 7893.669976/7426.445466499999/7893.669976 |  | 30.185308781000458/8.85/24054.87564/4 |
| 1/upstream/build/selected | 5/0.16564402232555434 | 7865.920335/7393.159844/7865.920335 |  | 30.185212419999516/8.22/23700.271896/4 |
| 2/image/build/selected | 4/0.13389159652300583 | 7515.353038/7444.60668/7515.353038 |  | 29.874914512000032/8.49/23958.149139/4 |
| 3/upstream/build/selected | 3/0.1010781312004705 | 8181.271941/8106.85877/8181.271941 |  | 29.68001054600063/8.49/23712.142039/4 |
| 4/image/build/selected | 4/0.1324880955018584 | 7852.909424/7681.767492999999/7852.909424 |  | 30.191391799000485/8.23/23949.356343/4 |
| 5/upstream/build/selected | 4/0.1326629698880401 | 8099.466177/7925.172118/8099.466177 |  | 30.15159394800048/8.15/24004.70235/4 |
| 6/image/build/selected | 4/0.13391402236502284 | 8036.372783/7373.054913/8036.372783 |  | 29.869911524999225/8.38/24365.702948/4 |
| 7/upstream/build/selected | 4/0.1326428979740579 | 7826.608402/7790.118453/7826.608402 |  | 30.156156575999375/8.16/24272.474704/4 |
| 8/image/build/selected | 4/0.1343179666703926 | 7623.679111/7432.6441030000005/7623.679111 |  | 29.780081542000516/8.07/24060.580613/4 |
| 9/upstream/build/selected | 4/0.13246790133489944 | 8584.764409/7886.6728915/8584.764409 |  | 30.195994347999658/8.65/24236.336933/4 |
| 10/image/build/selected | 4/0.13211476118978704 | 9344.764399/7883.2802605/9344.764399 |  | 30.276707643999544/9.03/24412.724354/4 |

**BBR fresh-socket adapter与guest shape准备**（5f91cab0d7、7fb85fc5f7）：每phase独立16clients（8HTTP/4SET/4GET）、connection barrier后计时，warmup/payload/identity/SET/GET/WAIT/final keys分别保留；rollback marker与restore测量start分开。Cold/transition/WAIT不进主分母但保留错误；phase-* raw completion stamps按实际spans分箱，每窗completions_after_end与legacy initial-start+seconds aggregate late_completions分开。全局发布沿用retained-command/whole-version FD handoff，含Source allocation的所有loader-owned programs由现有holder持至VM shutdown，entry links正常恢复。Untimed keepalive后读accepted（不是listener）socket TCP_CONGESTION和bbr_main ops/name；snapshot rc0本身不是算法执行证据。Host parsed **9755B shell**、Python syntax/observer compile通过、fresh review通过；**3092producer排队**，actualmaps/callbacks/guest未测。Executable明确 **4vCPU/4096MiB**，捕获原CLI memory默认 **2048MiB**与config几何不一致、在新guest前修正；dry-run再过、final review0remaining blockers，没有guest rerun或新kernel baseline。

## 九、每一个用例运行，按论文评价的分区（DATA，2026-11-30）

分组照 `docs/paper-1201/draft/sections/eval.tex` 的小节：整镜像（`sec:eval-scope` 的镜像级与 `sec:eval-perf`）、组件组成（`sec:eval-scope`）、五个 case study（`sec:eval-usecases`）、上游组件与更新流（`sec:eval-usecases` 与 `sec:eval-perf` 的上游段）、其它真实负载、verifier 研究（`sec:eval-verified`）。**一行一次运行**，数字只取该运行自己的记录；「作业」写 job 或 trial，主机侧运行写「无 guest」。前面第 1–8 节有同样的数字和限界，本表只做汇总，不改那些判断。

### 9.1 整个镜像

| 运行 | 作业 | 记录与提交 | 数字 |
|---|---|---|---|
| 最终隔离镜像真实应用三负载（1950–1952、2094） | 1950–1952、2094 | `numbers.tex`（e01ae929b6、f66439a2ea） | Native/AOT 吞吐代价 nginx 1.142、PostgreSQL 1.058、Redis GET 1.014、SET 1.067、编译 1.030；p99 0.877、1.016、0.950、1.219；load1 6.69–13.35（phobos） |
| 原版 Linux 首看（stock 1395） | 1395 | `stock-linux-20261124/results-1395`（309f2d6670） | 40 臂全返回 0、0 OOM/BUG/Oops、nginx 错误 0；nginx 43,550.24 req/s（40,998.08–50,959.11）、p99 3.835 ms（3.26–5.41）；PostgreSQL 3,469.48 TPS（3,153.18–3,836.69） |
| 安静主机三臂 120 臂（stock/Native/AOT） | 原记录未列完整 job 清单（120 臂） | `quiet-host-20261124`（3fc22b9429） | 105 臂的原汇总 / 另 15 臂的逐臂等待记录均保留；相对 stock：nginx Native 0.7803、AOT 0.6275；PostgreSQL 0.5325、0.5049；Redis GET 0.8875、0.8369；编译 0.8731、0.9216 |
| 4,096 MiB 三臂（视图外/内对照） | 1674 | `experiments/case5-verified-view/analysis.md`（5dff35bfb0） | native-out 7,274.26 req/s、PG 486.05 TPS；aot-out 5,704.78、436.79；aot-census-view 5,084.03 / 453.55；三臂 nginx p99 16.01/19.21/19.39 ms、PG p99 122.01/145.78/144.16 ms；视图内 trusted 0 / verified 1,368，单次启动观测 |
| ext4 分层替换整镜像 | 1720 | c83292f1b4 | 99 verified / 743 trusted 按请求加载，800/800 入口换上并恢复 |
| matched stock/config与5对scoped tick计划review（后取消） | host / plan review | `experiments/perf/realtime/preempt-none-20261130/stock-analysis.md`、`stock-plan-review.md`（e2ac5ae483） | retained stock7.1.8-070108-generic17478144B；8vCPU4GiB/256clients8threads/maxconnections288；计划4个no-graph baseline boots各3×30s、另Native10×30s/seconds300/9switches/5forward pairs；e2发布点stock3×3s预检pending；后formal矩阵已取消（1bac68219a），paired graph-resident controls与graph-free baselines原输入仍分开 |
| stock shipped/default-clock真实服务有限预检 | 3080 | `experiments/perf/realtime/preempt-none-20261130/stock-analysis.md`、`stock-preflight-results.csv`、`stock-preflight-result.json.gz`、`stock-receipt-3080.json`（75eae40888） | rc0/79.897761858s、clock前后kvm-clock、0components；3×3s完整15服务窗见上表；PG0/705/25376tx、TPS0/220.755138/8417.907163、p99undefined/3780.462/176.849ms，26930total/0failed=26081inside+849outside；warm0tx/7277Rediskeys匹配/HTTPerrors0，hostwait3613.459009/4104.738359/2330.28994ms；setup非matched formal成本比较 |
| 已取消stock matrix的首boot保留network结果 | 3081（queue Killed） | `experiments/perf/realtime/preempt-none-20261130/stock-analysis.md`、`stock-partial-results-3081.csv`、`stock-receipt-3081.json`（1bac68219a） | receipt1/151.077300026s；0completed arm reports、3segment-end/12network rows全列；PG rate/p99/guest checks缺失，非0。Hostpassedtrue/errors0/HTTPcontinuity0/8000keysmatch/resync0；239607network=229957issue-inside+9650outside/48crossend/legacy10927另列；6PID-startticks identities/0matchingnonzombie；矩阵和重复scope已取消，不重启 |

### 9.2 组件组成

| 运行 | 作业 | 记录与提交 | 数字 |
|---|---|---|---|
| ext4 整套 692 组件 / 842 程序（Native、AOT 各一次全包） | 2381（Native）、2394（AOT） | c1a20a8413 之外见第 1 节 | 800 入口 + 36 操作表发布、回滚 0 错，842 trusted / 0 verified |
| ext4 十对（Native） | 2396（11-23） | e30fbbb2b6 | nginx 0.981927（p99 0.876086）、Redis SET 2.268684 / GET 2.569753、PostgreSQL 0.948201；vCPU 运行队列等待中位 49.8 s |
| ext4 十对（AOT） | 2397（11-23） | 4301a078e2 | nginx 0.904079（p99 1.391724）、PostgreSQL 0.964495（p99 1.031322）、编译 1.007918、Redis SET/GET 0.996952/0.964708；运行队列等待中位 347.8 s |
| ext4 同一次启动切换 | 2471 | 956f7976ff | HTTP 吞吐 0.956、PostgreSQL 0.968（p99 1.036）、Redis 1.02 |
| 两个 cgroup 同时跑不同组合（Native） | 2385 | `experiments/final-real-applications/ext4-runtime-20261123/analysis.md`（6fd0a49166） | 单窗口 selected/peer 3021.9 / 3029.6 RPS（功能窗口，不计时比较） |
| 两个 cgroup 同时跑不同组合（AOT） | 2400 | d54572b111 | selected cgroup 13 跑上游 ext4、peer 28 跑镜像 ext4；nginx PID 101 在 `ext4_file_read_iter`（program 236）硬件命中；4,000 键 0 错 |
| Native callback release diagnostic | 2498（component-within-boot） | `experiments/final-real-applications/component-within-boot-20261123/ext4-native-2498/analysis.md`、`results.csv`（8bc1524a7e） | 功能 pass；4 vCPU/2 GiB、11 segments/10 updates、8,000 keys/0 mismatch/0 connection error、41 builds/0 invalid ELF；probe errors 5/release events 0；CC/LD/AR 0/0/0；该次未复现 panic，Native2472 释放问题仍在 |
| 无组件 release-probe 参数控制 | 2501（component-within-boot） | `probe-control-2501/analysis.md`、`results.csv`（8bc1524a7e） | 30 s nginx/Redis、4,000 keys/0 mismatch/0 client error、HTTP continuity failure 0；location-only 与 register-fetch 各 5/5 EINVAL，共10，release events 0；CC/LD/AR 0/0/0；尚不能区分 register/enable 阶段 |
| release-probe register 阶段控制 | 2502（component-within-boot） | `probe-control-2502/analysis.md`、`results.csv`（ffb64db59d） | 4 vCPU/2 GiB、30 s、4,000 keys/0 mismatch/0 client error；10/10 register-stage errors、enabled/release events 0/0；CC/LD/AR 0/0/0；register 阶段包括 append open，尚非内核拒绝证据 |
| release-probe append-fd 控制 | 2503（component-within-boot） | `probe-control-2503/analysis.md`、`results.csv`、`release-trace-registration.json`（03d5b0c953） | 4 vCPU/2 GiB、30 s、4,000 keys/0 mismatch/0 client error；location-only 与 register-fetch 各 5/5 enabled，共10、probe errors 0、CC/LD/AR 0/0/0；没有 replacement package，不建立 callback reclamation 结论 |
| Native 同启动 private callback cleanup 观察 | 2504 / reader2505 | `experiments/final-real-applications/component-within-boot-20261123/ext4-native-2504/analysis.md`、`results.csv`、`native-release-summary.json`（49839ef9d5） | 11 segments/10 updates；842 trusted/0 verified、800/800 entries、36/36 maps、8,000 keys/0 mismatch/0 client error、44 builds/0 errors；10 probes/0 errors、panic/Oops0/0、CC/LD/AR0/0/0；release event 894/15,943/38/38/36、metadata164/joins84；reader0/附件缺0；同boot入口观察，未证明物理页回收或2472修复 |
| inode callback witness 启动前路径诊断 | 2506 | `kept-inodes-prelaunch-2506/analysis.md`、`results.csv`（977bc74137） | rc1、guest_started=false、CC/LD/AR0/0/0；libcomponent.so staging缺本地toolchain alias；既有toolchain由symlink复用，该次guest0/callback结果未测 |
| Native post-loader private callback 观察 | 2507 / reader2508 | `experiments/final-real-applications/component-within-boot-20261123/ext4-native-2507/analysis.md`、`results.csv`、`native-post-loader-callbacks.csv`（3162a51a7e、87c09f8742） | 11segments/10updates、842trusted0verified、800entries/36maps、8,000keys0错/44builds0错；10fileFDs/100writes/409,600B，post-loader completed triples100、write时间/PID相关1/其余99来源未定、missing pairs0；release probe errors0/callback errors2；最后completion844.610063s→cleanup入口909.408379s，相隔64.798316s；reader0/缺附件0；不是物理页回收或2472修复证明 |
| component-within-boot 原始数据压缩记录 | 2499/2500（retention 子目录） | `retention-2499-2500/{2499,2500}/result.json.gz`（03d5b0c953） | 分别123/115 files，329,594,151→16,624,411 B / 263,276,096→12,247,906 B；卷 available 与 total 见 §一；基础设施观察，无新增 guest 性能 |

### 9.3 上游组件与更新流

| 运行 | 作业 | 记录与提交 | 数字 |
|---|---|---|---|
| NI_RANDOM 投影准备 | 2939 | `experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md`（c443b6c8f3） | rc 1、0.488 s；投影输入 basename 与 patch 路径不符，未编译、未启动 guest |
| CockroachDB 应用准备 | 2940 | `experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md`（514e385049） | rc 0、3.201 s；官方 archive 149,614,860 B，二进制版本 v26.3.6，未编译应用 |
| NI_RANDOM 原函数 producer | 2941 | `experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md`（514e385049） | rc 0、7.078 s、0 entry；sched_balance_newidle 在冻结 Native 内无独立符号，相关决策已内联 |
| NI_RANDOM resident caller producer | 2943 | `experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md`（e5f0e0d7dd） | rc 0、18.224 s、peak PSS 480,728,064 B；产出原有 pick_next_task_fair 的 1 entry，无新增 native entry 或镜像构建 |
| NI_RANDOM 整机与作用域 | 2944 | `experiments/perf/realtime/scheduler-scopes-20261130/newidle-analysis.md`、`newidle-results.csv`（e5f0e0d7dd） | on/off/split：nginx 18,897.15/20,972.18/20,201.48 req/s，p99 80.72/51.02/45.04 ms；CockroachDB 1,736.2/1,561.7/1,654.5 ops/s，p99 486.5/352.3/318.8 ms；99,082 operations、应用错误 0、六命令 rc 0；两 publisher 各 trusted 1、verified 0、发布恢复 1/1；load1 max 19.77 |
| PostgreSQL tick policy 单组件准备 | 2920 | `experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`（ec32486d85、a772145b45） | producer rc 0、20.64 s、1 个 sched_tick entry；package 5 文件 / 55,047 B；producer/network dry-run rc 0 |
| PostgreSQL 作用域 tick preemption | 2925 | `experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`（3cb3b5248e、047562b547） | 8 guest CPU，image/candidate/image 三个 30 s 窗口；PG 6,168.250397/6,533.066471/6,415.870977 TPS，p99 82.118/66.205/61.995 ms；候选对前/后 PG TPS 比 1.059144/1.018266；Redis SET p99 比 1.454336/1.372295、GET 1.484612/1.363688；trusted 1 根、2 policy loads/2 updates、detach 成功，更新 3.192214/8.437666 ms；612,079 事务/0 失败（窗内 573,784、窗外 38,295），amcheck 0、8,000 keys 一致；host load1 12.70–14.22、8 vCPU queue 59.01–61.04 s/窗；全部服务数与边界见 §一 |
| PostgreSQL 256-client 作用域 tick | 3001 | `experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`（448272ae92、2b57a39bdf） | 8vCPU/4GiB、256clients/8threads；PG10,902.031723/11,766.682314/10,390.961341TPS、p99 72.100/52.109/79.076ms；候选对前/后+7.931096%/+13.239593%；1,012,576tx/0failed，窗内994,277/窗外18,299；1trusted/0verified、pubrestore1/1/error0、两update3.131498/13.060276ms、detach0；15服务窗见§一；warmup0tx、6proc诊断、末尾8vCPU缺失均保留 |
| socket-backlog 单组件准备 | 2976 | `experiments/usecases/uc1-specialized/backlog-regression-20261130/analysis.md`、`results.csv`（2aea4db1c2） | producer rc 0、1 个 __release_sock entry；源码/configuration 中 _cond_resched return 0、__might_resched 空，预期 yield 不参与；未启动 guest，throughput/p99 未测 |
| socket-backlog 官方 Neper 准备 | 2977 | `experiments/usecases/uc1-specialized/backlog-regression-20261130/analysis.md`、`results.csv`（2aea4db1c2） | official tcp_stream static build rc 0；getaddrinfo static-link warning 保留；未启动 guest，throughput/p99 未测 |
| 完整 upstream CUBIC 单组件准备 | 2973 | `experiments/perf/tcp-congestion-20261130/analysis.md`（a7bfb293e4） | producer rc 0、13.400233362 s、6/6 callbacks；.o bytes 按 init/event/cong_avoid/recalc_ssthresh/state/acked 为 11,376/23,856/55,296/24,008/10,832/29,480，合计 154,848；image_build/guest/publication false，未测 verifier 或 socket 执行 |
| CUBIC bulk/scoped host runner 诊断 | host（无 TCP guest） | `experiments/perf/tcp-congestion-20261130/analysis.md`（a7bfb293e4） | 两脚本 8,598/8,791 B，busybox sh -n 通过；reducer 12 行、保留 34 s late response、使用 30 s 分母；TCP guest 0、throughput/p99 未测；20 ms/25 Mbit/s/0.1% loss 的实际包路径 netem 仍为资源依赖 |
| CUBIC QEMU packet-buffer RTT preflight | 2997 | `experiments/perf/tcp-congestion-20261130/analysis.md`（d3bec3453a、9ca60fc34e） | 到达首个TCP_DELAY_SET marker，QOM-setting记录0/完成RTT cells0，早期记录未列terminal rc；后续rc1/185.561461887s；serial chunks被误当整行，reader随后修正；5,000/10,000/20,000us是请求interval，未观测RTT，不作nginx/Redis性能或25Mbit/s/0.1%loss结论 |
| QEMU packet-buffer gateway RTT calibration | 3000 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`rtt-calibration.csv`、`receipt-3000.json`（9ca60fc34e） | rc0/10.483148745s，4vCPU/4096MiB/QEMU8.2.2；5000/10000/20000us各20/20ping，mean3.82305/7.1886/13.94275ms，min0.651/0.582/8.345，max=p9910.052/10.542/19.635ms；ICMP校准非TCP服务结果 |
| CUBIC operations 自动发现 | 3002 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3002.json`（9ca60fc34e） | rc0，cubictcp6members/6field bindings/0text bindings；全discovery20,304components/101,415,550B；没有socket执行结论 |
| CUBIC operations 表打包 | 3004 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3004.json`（9ca60fc34e） | rc0，6table entries/6operations rows/442B；复用已emit对象，未重发算法代码；socket owner路径待建立 |
| BBR source callback emission | 3007 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3007.json`（9ca60fc34e） | rc0/8.396773995s，9/9callbacks、9standalone entries/266,208unbound object B，全部text_target=false；非resident target/load/运行结果 |
| BBR operations 编译与表标注准备 | 3010 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3010.json`（2b2f1474d0） | rc0/20.338909301s，9callback programs/17-member component/9table bindings/9operations rows414B，bound objects266,552B；无私有BBR body从image导入，unchecked field facts关闭；没有verifier/socket/state-transition/性能结论 |
| CUBIC requested task-view 三窗与population结果 | 3017 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`results-3017.csv`、`result-3017.json.gz`（74b0afb82f） | worker1/170.217014345s，12窗口行；nginx19.466666667/19.8/19.728074661rps，Redis113.8/118.4/118.868314723ops/s；实际0verified6trusted，population−22/map_info−9、root/map0、linked/restored0，未替换；4WAIT错误/256of512keys不符/16late，全部窗口与p99见§一 |
| BBR operations load-only transaction | 3018 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3018.json`、`transaction-3018.json.gz`（74b0afb82f） | worker0/4.455794021s但controller1/transaction−22；实际0verified9trusted，population−22/map_info−9、root/map0、linked/restored0；没有BBR socket或性能结论 |
| TCP full-map composition 的CUBIC结果 | 3020（整体rc1） | `experiments/perf/tcp-congestion-20261130/analysis.md`、`composition-results.json`、`receipt-3020.json`（eb4cf32d2b） | 整体1/2.936769008s；CUBIC6entries/6operations rows/0native/0producer failures，1object122,264B，实际operations map1；尚无新load/socket数据 |
| TCP full-map composition 的BBR结果 | 3020（整体rc1） | `experiments/perf/tcp-congestion-20261130/analysis.md`、`composition-results.json`（eb4cf32d2b） | BBR0entries/1compose failure，缺bbr_check_probe_rtt_done单元；旧9callback输入缺8private members；该次无新BBR产物或运行结论 |
| BBR full-member operations composition | 3026 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`composition-results.json`、`receipt-3026.json`（eb4cf32d2b） | rc0/11.117079924s，17members/9callback entries/9operations rows，0native/producer failures；1bound object331,576B/1actual operations map；未报告load/socket执行 |
| TCP空cgroup load-check host dry scripts | host / 3025、3027排队 | `experiments/perf/tcp-congestion-20261130/analysis.md`（eb4cf32d2b） | CUBIC/BBR两script2,205/2,201B，syntax通过、各6路径通过；计划4vCPU/4096MiB空cgroup load/publish/restore，不在socket执行；eb4发布点实际tier/root/link/restore待回执，随后加载记录另列 |
| CUBIC实际map load失败 | 3025 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`transaction-3025.json.gz`、`receipt-3025.json`（7cbb20740d） | worker/controller1/1、transaction−1，loaded0、linked/restored0、6pipeline inventory entries；publication未尝试、refused0；map创建失败，非verifier拒绝 |
| BBR实际map load失败 | 3027 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`transaction-3027.json.gz`、`receipt-3027.json`（7cbb20740d） | worker/controller1/1、transaction−1，loaded/link/restore0、17pipeline inventory entries；map创建失败，非verifier拒绝，尚无socket结果 |
| CUBIC map_create trace | 3029 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3029.json`（7cbb20740d） | worker1，MAP_CREATE type35/key4/value192/max1/typeID105828/VAR77704→EPERM；CAP_BPF/SYS_ADMIN/SYS_RAWIO存在、seccomp0；冻结dispatch缺OPERATIONS |
| 冻结UAPI enum host诊断 | host | `experiments/perf/tcp-congestion-20261130/uapi-enum-check.json`、`analysis.md`（7cbb20740d） | 早期按行误计37；clang++-18实际OPERATIONS35/ARENA33、两alias不递增；没有建立ABI缺陷 |
| TCP standard helper refresh | 3030 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3030.json`（7cbb20740d） | rc0；刷新后仍正确type35，没有新socket或应用性能数据 |
| CUBIC helper-refresh后recomposition | 3031 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3031.json`（7cbb20740d） | rc0，6entries/6rows、type35；与map_create dispatch依赖分别记 |
| CUBIC已批准bootstrap load/publish/restore | 3034 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`transaction-3034.json.gz`、`receipt-3034.json`（7cbb20740d） | 4vCPU/4096MiB、复用1963Native map_create包；worker/controller/transaction0，6trusted0verified、populatedtrue、VAR77704/map5、entries6/6/operations1/1、全部相关errors0；bootstrap保持VM生命周期，无socket或新性能结论 |
| CUBIC v6.12 nginx task-view 三窗执行 | 3035 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`results-3035.csv`、`result-review-3035.md`（a08e297386） | 4vCPU/4096MiB、bootstrap1trusted贯穿全窗；worker1/162.406202155s、12行计时完整；nginx19.7/19.366666667/19.758939697rps、Redis116.533333333/116.2/118.586958483ops/s；候选6trusted0verified/entries6/6/ops1/1/VAR77704-map21/errors0，一个PID115-program61-nginx socket8080↔58614 hit；4WAIT错误/256of512键不符，不能称端到端成功或性能收益；全部分项p99/时序/限界见§一 |
| 上游 NEXT_BUDDY 整机与作用域 | 2932 producer / 2936 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`、`results.csv`（1f32d1e873、40a0d39bb4） | off / on / nginx-only：nginx 15,379.62 / 16,235.99 / 9,001.65 req/s、p99 98.630 / 52.910 / 98.690 ms；PG 51,286.705400 / 54,286.696209 / 24,978.404606 TPS、平均 4.875 / 4.605 / 10.009 ms；六命令 rc 0、错误 0；两 publisher 各 trusted 1、发布恢复 1/1；load1 max 6.9；同一 guest 按 off/on/split 顺序，服务/数据库持续存活，各 5 s 预热/20 s 计时，实际重叠 20.79/20.14/20.16 s；nginx server/client 同 scope，PG server/client 保留 default，无新运行 |
| virtio-net 换成 v7.2-rc1（十对交替） | 2324/2325（11-23） | `virtio-ten-pairs-20261123/analysis.md`（acd954a799） | 101 个程序（96 入口 + 6 操作表）、40 臂干净、HTTP/Redis 字节 0 错；上游/镜像中位 Native 吞吐 0.983（p99 1.030）、AOT 0.995（0.993） |
| virtio-net 同一次启动 11 段 10 次切换 | 2423（AOT）、2424（Native） | `component-within-boot-20261123/analysis.md`（9644c7d158） | 选中 HTTP 吞吐 Native 0.992269、AOT 1.035117；p99 1.026654、0.997394 |
| 上游 virtio-net 在线换上 | 2235 | `upstream-live-20261128/analysis.md`（152d7924d0） | 五对不重叠窗口选中 HTTP p99 差中位 **−0.482290 ms（−4.608415%）**、吞吐 **+4.357115%**；trusted 101；入口 96/96、操作表 6/6、错误 0 |
| 上游 ext4 在线换上 | 2259 | `ext4-2259/interpretation.md`（152d7924d0） | 五对 TPS 差 +234.03 / −32.63 / −99.99 / −3.30 / −35.62，中位 **−32.625 TPS**（配对相对 −5.768%）；trusted 842、800/800、36/36 |
| 两个 PostgreSQL 组合同时在线 | 2251 | `dual-pg-2251/interpretation.md`（0b26b3fbba） | 中段 TPS A（上游）541.364003 / B（镜像）553.063945，p99 142.917 / 132.297 ms；ABI 稳定、pg_amcheck 0；不作因果判定 |
| 高频切换 101 段 / 100 次更新 | 2273/2274 | `virtio-high-frequency-2273/interpretation.md`（b5d78b99c3） | 全部 rc 0、trusted 101；更新括号内最大响应间隔 min 10.935 / 中位 26.446 / max 51.933 ms；整段单客户端最大 870.425 ms；控制器系统调用 0.029–0.511 ms |
| 带标记 M10 | 2285/2287 | `m10-marked-2285/analysis.md`（289645be97） | 104/104 阶段、body 不符 0、cgroup 命中 104/104、AIO/timer 跨切换 104/104、根派发 0 次；78 个已注水 / 26 个仍可执行；整段最大间隔 1,259.09 ms |
| 更新流 2317（14 个 30 s 窗口） | 2317 | `continuous-20261128/analysis.md`（5b213534b9） | 12 个记录中 11 个至少 1 个在线 text entry 被选中（91.67%）、4 个全部产出上线（33.33%）、19 trusted；应用 200,179 行 |
| 固定版本更新流 2324（79 提交 / 103 函数） | 2324 | 同上（f79647c6ac） | 34/79（43.04%）至少 1 个新 text entry 被选中、32（40.51%）全部、31（39.24%）全部加载无失败；44 次 trusted / 0 verified；最终累积图 41 个不同目标 |
| 具名故障修复后重跑 | 2354 / 2355 | `named-repair-20261128/analysis.md`（cd8ab7a5b0、b105d63eae） | 同一 12 个记录：至少 1 个 live text entry **2/12**、全部产出上线 **0/12**、最终累积 text 目标 25；12 个 loader 回执 returncode 1；PostgreSQL **578,429** 行 |
| 12 版本一次性命名故障流 | 2489 | `named-repair-20261128/analysis.md`、`output-alias-control.json`（8d6468b76b） | controller 返回 137、`passed=false`；最终图未构造；Native guest 在 image-link 分配时两次 OOM 杀掉 holder/controller |
| 五个修复版本连续应用热切换 | 2758 | `upgrade-markers.json`、`guest-serial.log.gz`（raw driver-upgrade/20261129-update-stream-source-native-five；a1956ba988） | stage-13/14/16/17/18 五个 `update_begin/update_end` 全在，五版本在连续应用负载下全部换上；每版 52/54/55/59/59 个 produced text entry，0 load_error；第 5 段 sb_clear_inode_writeback+0x47 panic、job rc 1，16 客户端错误（8 RemoteDisconnected / 8 Redis EOFError）、最后版本及 rollback 窗口不完整 |
| 停止 ring 的观测 | 2403 + 2409 | `stopped-rings-run-2403/summary.json`（a14af9b1bf、b68146c9e2） | 2403：547.150 s、返回 1、串口 4,327 行 / 312,351 B、0 完成标记；RIP 在 `__get_pfnblock_flags_mask+0x44`（2 次）、`default_idle+0x12`（1 次） |
| 配对 refill 观测 | 2393 + 2395 + 2392 | `linked-refill-run-2393/summary.json`（eaeda1fcd6、a14af9b1bf） | 2393：305.502 s、返回 1、4,215 行 / 283,096 B、`__rmqueue_pcplist+0x7eb` 4 条 RIP、0 完成臂 |
| head 摘除修复臂 | 2435 | `ros2-qualify-native-r3-fault.md`（f6ce31f7bb、cca5c07be1） | 469.697 s、返回 1；首臂 514 个 linked loop entry / 233.016618 ms 发布后在 `__get_pfnblock_flags_mask+0x44` panic |
| 同一故障重犯与 LTO 缺口 | 2453 | `decision-retain-results.csv`、`callback-text-scoped-run-2453/summary.json`（a59eb675f2） | 666.812 s、返回 1、峰值 PSS 1,968,619,520 B（8 GiB 内）；只试 `00-native-workloads`、无一臂完成、514 个 linked loop entry / 686.529759 ms |
| 任务 visitor 闭包重跑 | 2487 | `task-visitor-scoped-run-2487/summary.json`（17bbb3c8aa） | 40 臂只跑出 1 臂（完成 0）、332.6 s、峰值 PSS 1,881,111,552 B；bootstrap 十根返回 0 / linked 10 / pipeline_bugs 0 |
| Source 辅助 key 的跨程序共享 | 2689 | `source-shared-static-call-diagnostic.json`（71fdfb9e9b） | 一次 KVM：冷存储 prepare / 消费者对象加载 / 指针初始化 / 主测全部执行，共享辅助 key 被两个程序共用 |
| Source 逻辑 SCT 的普通直接调用 | 2703–2706 | `source-logical-binding-diagnostic.json`（0e8e3ed0cf、b1a09668b1） | 2703 编译 0；2704 发出前失败（六个不可重整表达式、缺 fallthrough 标签）；2705 修复后编译 0；2706 运行 |
| Source 逻辑直调接真实 ext4 闭包 | 2707–2713、2743–2757 | `source-logical-real-diagnostic.json`、`linked-stream-results.csv`（da37428c07、6e1c6a3313） | 2707 producer 报错（`dso_local` 可见性）、编译器 6；2708/2710 修复后 3 条 entry / 3 个 native 全局；2713 一次 KVM 加载；2714/2716 补回闭包（4082403c33、98a241c71d） |
| 封闭阶段记录的保留压缩 | 2479 / 2480 | `storage-20261129/compression-summary.json`（ffdda1a7f0） | 排除在用的 16/17/18 输入；28,252 个文件、6,064,791,424 B 逻辑 → 压缩后见记录摘要 |
| 生成 inode 的物理布局与 Native 缓存不符 | 无 guest（只读反汇编） | `emitted-layout-20261129/`（a9cc51a298） | 两边生成的 `ext4_alloc_inode` 都从 Native `ext4_inode_cachep` 分配，却返回 `alloc+232`、Native 返回 `alloc+224`；`inode_init_once` 同样差 8 字节 |
| BBR init producer模块路径失败 | 3046 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3046.json`（83d734b34e） | rc1、编译前ModuleNotFoundError runtime（Python模块路径）；无新guest，非guest运行或verifier错误 |
| BBR init producer源码提取失败 | 3048 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3048.json`（83d734b34e） | rc1、编译前期待冻结源码不存在的EXPORT_SYMBOL_GPL；无新guest，原body保留 |
| BBR init producer首个C frontend失败 | 3049 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`receipt-3049.json`（83d734b34e） | rc1、1.929s，sock_cgroup_ptr未声明；拟17BBR bodies+1init，未完成18-member候选，无新guest或tier结论 |
| BBR creating-socket cgroup冻结布局检查 | host / 3049诊断 | `experiments/perf/tcp-congestion-20261130/analysis.md`、`socket-cgroup-config.json`（83d734b34e） | kernel c6426300d83284b1a41d6fc039ca20944912e017、sock_cgroup_data BTF size0/members0；SOCK_CGROUP_DATA缺失，CGROUP_BPF/NET_PRIO/NET_CLASSID未启用，alloc/clone/free为空；新guest0，未改kernel/config或改用task/port scope |
| BBR MEMCG创建socket归属时序检查 | host | `experiments/perf/tcp-congestion-20261130/analysis.md`、`socket-cgroup-config.json`（6288393eb4） | MEMCG=y但child sk_memcg清空，普通TCP clone不继承；accept赋值晚于TCP congestion初始化，MPTCP继承不证明普通TCP；备选编译/发布/计时0、新guest0 |
| BBR map-selected socket owner Native复查 | host / 17:30 BTF-config inspection | `experiments/perf/tcp-congestion-20261130/analysis.md`、`socket-cgroup-config.json`（e07a888f3f） | sock type104295/size728、sk_cgrp_data bit5056/byte632→type104307 size0/members0；target-ID map无socket侧owner来源；0new producer jobs/0BBR loads/0timed guest runs，无layout/scope/kernel替换 |
| scheduler regression source/scope applicability调查 | host / source inspection | `experiments/usecases/uc1-specialized/backlog-regression-20261130/analysis.md`（eb5eebf6dc、e77b560bde） | 312mainline+9stable scheduler records；LLC policy/topology、idle-task scope、post-baseline日期、hierarchy/API分别记录；set_short_buddy0defs、sum_w_vruntime21uses；外部93%loss/11–30%hackbench非本机效果，HTTP403后author cover成功保留；new component/guest0/0，无新增scoped application pair |
| scheduler additional source screening | host / discovery | `experiments/usecases/uc1-specialized/backlog-regression-20261130/analysis.md`（90d185f0a9） | 312records→106nonmerge/2named-workload messages，h_curr0；broaderPG7/schbench0/tbench0/newidle-latency0、10额外CPUfix msgs；外部1024clients96CPUarm64/0.38×非本机，component/guest0/0。旧筛选阶段与后续EEVDF admission分开 |
| upstream EEVDF augmentation host准备与review | host | `experiments/usecases/uc1-specialized/eevdf-augmentation-20261130/analysis.md`（598dcd0738、3020c993c8） | producerdry0/projection0、2upstream patches一component/3requested roots，62lines2085B+1117Bmacro/Native rotate172B；review通过但actual graph/tier/guest未测，current-task共享tree且rollback不reset state；计划8vCPU4GiB/256clients8threads/3×3s后3×30s |
| BBR socket local-port路线准备 | host / coordinator19:25 plan | `experiments/perf/tcp-congestion-20261130/analysis.md`（6cb4b7c599） | target8080/Redis6379、18requested bodies/9callbacks，实际data-map read/emit/tier/guest未测；port policy不称creating-cgroup isolation，所有owners持VM lifetime；4vCPU4GiB/2×20msbuffers/3×30s/fresh8HTTP4SET4GET计划，旧owner缺失与失败保留 |
| BBR fresh-socket adapter与guest shape准备 | host / producer3092请求 | `experiments/perf/tcp-congestion-20261130/analysis.md`（5f91cab0d7、7fb85fc5f7） | 每phase16freshclients、barrier后计时/每窗late counts、9755B shell dry/Python/observer compile通过；所有loader owners持VM lifetime，算法观测待actual guest；CLI明确4vCPU4096MiB（原默认2048在执行前纠正）/final review0blockers，非新BBR性能 |

### 9.4 五个 case study

| 运行 | 作业 | 记录与提交 | 数字 |
|---|---|---|---|
| case 1 native / machine-off（config） | 1910 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 0/7、peer 0/7；mmap_min_addr 4096；实际 tier 原函数 |
| case 1 native / machine-on（config） | 1911 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 7/7、peer 7/7；mmap_min_addr 0；实际 tier 原函数 |
| case 1 native / process-on（config） | 1912 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 7/7、peer 0/7；mmap_min_addr 4096；实际 tier trusted 1 / verified 0，发布恢复 1/1、错误 0 |
| case 1 native / process-on-cgroup（config） | 1913 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 7/7、peer 0/7；mmap_min_addr 4096；实际 tier trusted 1 / verified 0，发布恢复 1/1、错误 0 |
| case 1 aot / machine-off（config） | 1916 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 0/7、peer 0/7；mmap_min_addr 4096；实际 tier 原函数 |
| case 1 aot / machine-on（config） | 1917 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 7/7、peer 7/7；mmap_min_addr 0；实际 tier 原函数 |
| case 1 aot / process-on（config） | 1918 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 7/7、peer 0/7；mmap_min_addr 4096；实际 tier trusted 1 / verified 0，发布恢复 1/1、错误 0 |
| case 1 aot / process-on-cgroup（config） | 1919 | `experiments/case1-per-process-config/final-20261122/results.csv`（5a6e388212） | 7 boots；selected 映射 page 0 7/7、peer 0/7；mmap_min_addr 4096；实际 tier trusted 1 / verified 0，发布恢复 1/1、错误 0 |
| case 1 native / machine（throughput） | 1914 | `experiments/case1-per-process-config/final-20261122/throughput.csv`（5a6e388212） | 3 次启动、3 个完整 30 s 窗口；TPS 1417.976713 / 1448.280596 / 1367.523351 |
| case 1 native / process（throughput） | 1915 | `experiments/case1-per-process-config/final-20261122/throughput.csv`（5a6e388212） | 3 次启动、0 个完整 30 s 窗口；TPS 缺失（保留符号导入错误） |
| case 1 aot / machine（throughput） | 1920 | `experiments/case1-per-process-config/final-20261122/throughput.csv`（5a6e388212） | 3 次启动、3 个完整 30 s 窗口；TPS 1521.628549 / 1510.0333 / 1613.528035 |
| case 1 aot / process（throughput） | 1921 | `experiments/case1-per-process-config/final-20261122/throughput.csv`（5a6e388212） | 3 次启动、0 个完整 30 s 窗口；TPS 缺失（保留符号导入错误） |
| case 1 native / process（throughput） | 2023 | `experiments/case1-per-process-config/final-current-20261123/throughput.csv`（5a6e388212） | 3 次启动、3 个完整 30 s 窗口；TPS 1414.718661 / 1207.107806 / 1703.980046；每臂 trusted 1 / verified 0、发布恢复 1/1、错误 0 |
| case 1 aot / process（throughput） | 2030 | `experiments/case1-per-process-config/final-current-20261123/throughput.csv`（5a6e388212） | 3 次启动、3 个完整 30 s 窗口；TPS 1718.222051 / 1642.116313 / 1669.156579；每臂 trusted 1 / verified 0、发布恢复 1/1、错误 0 |
| case 1 AOT 绑定臂 readiness 超时 | 2024 | `experiments/case1-per-process-config/final-current-20261123/analysis.md`（5a6e388212） | 三次均触及 runner 90 s readiness 轮询上限；未导出完整计时；修正协调后的 2030 三次 TPS 另列 |
| case 1 Native 调试 | 2209 | `experiments/case1-per-process-config/debug-20261123/analysis.md`（10c8e95a68） | 原版/调试版 nginx 吞吐比 0.959，host load1 max 11.35；PID 109 的注入链损坏触发 Linux list checker WARNING，debugger 恢复 8 B 链接并改返回值后继续 |
| case 1 AOT 调试 | 2216 | `experiments/case1-per-process-config/debug-20261123/analysis.md`（10c8e95a68） | 原版/调试版 nginx 吞吐比 1.018，host load1 max 36.22；PID 100 同样触发 checker；检出与 debugger 修复分别报告 |
| case 1 Wine64 八臂 | 2150/2154/2151/2155/2156/2157/2158/2159；reader 2172 | `experiments/case1-per-process-config/wine-20261123/analysis.md`、`config.json`（9f5017bf63） | 16 workers 的 16,384 值全一致；每镜像 machine-off/on、process-tree/cgroup 的 selected/peer 映射为 0/0、1/1、1/0、1/0；四个作用域发布 trusted 1、verified 0、发布恢复 1/1；registry 不依赖 page 0 映射 |
| case 1 Memcached 官方包准备 | 2969 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（2bbd07fd9c） | rc 0；暂存 memcached 1.6.24-1ubuntu0.3 与 memtier 2.6.1 官方 deb；未安装系统服务、未构建镜像；guest 吞吐/p99 未测 |
| case 1 Memcached client 运行依赖诊断 | host（无 guest） | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（2bbd07fd9c） | client --version rc 127；缺 libevent core/extra/pthreads/openssl 四项运行依赖；同一 staging 已补依赖；rps/p99 未测 |
| case 1 Memcached libevent runtime 准备 | 2972 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（bad62b714f） | rc 0；暂存 4 个 libevent 包，随后发现的 libevent-core 传递依赖已加入 staging；host component dry-run rc 0；无 guest 吞吐/p99 |
| case 1 Memcached client 传递依赖诊断 | host（无 guest） | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（bad62b714f） | client rc 127，残留缺 libevent-core-2.1.so.7；原诊断保留；rps/p99 未测 |
| case 1 Memcached event-core 准备 | 2978 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（dcb62ce905） | rc 0；运行依赖包就绪，host client 可加载；本条为依赖准备，2984 cohort 另列 |
| case 1 Memcached receive 组件 | 2979 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（dcb62ce905） | producer rc 0、2 entries（inet_accept/tcp_close）；port 11211、不生成 HTTP Date；未据此声称 guest 执行 |
| case 1 Memcached guest adapter 准备 | host（无 guest） | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（dcb62ce905） | pycompile/prepare-only rc 0；seed 等真实 11211 连接可用，保留 5 s socket timeout；不计吞吐窗口 |
| case 1 Memcached KVM preflight | 2982 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（b9869f66a7） | rc 0；2 fast GET / 564 B，五替代形式+fragment 匹配、完整性 0；官方 1 s load 234,986 GET / 234,931.97 ops/s / p99 0.551 ms / misses 0；queued 234,986 / 66,266,052 B；trusted 2/verified 0、发布恢复 2/2、错误 0；shutdown 0、drain 0.101455 s、pids/sockets 0；leader-only wakeups 0；非五对 cohort |
| case 1 Memcached 五对与原策略 nginx | 2984 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（ecc5e7fd3e、cae6269ccd、8e137a7b88） | 五对十个 30 s 臂一次完成、rc 0；Memcached 配对中位 **+55,589.16 GET/s（+115.056840%，2.150568×）/ p99 −0.368 ms（−12.782216%）**；nginx peer **+2,380.65 req/s（+11.555370%）/ −1.06 ms（−17.905405%）**；22,803,635 GET / misses 0，candidate 15,565,978 / 4,389,605,796 B；trusted 2/verified 0、发布恢复 2/2、错误 0；drain 0.052633–0.893935 s、pids/sockets 0；10+10 条 post-timing cleanup 诊断、8 个 final vCPU 观察缺失均保留；逐对值与 host 限界见 §二 |
| case 1 mutable Memcached control host准备 | host | `experiments/usecases/uc1-specialized/memcached-mutable-20261130/results.csv`、`analysis.md`（6963c4690d） | mix1:9，control prepare-only rc0、shell syntax/pycompile0；无guest/ops/p99观测 |
| case 1 mutable Memcached candidate产物依赖 | host / producer3019待产物 | `memcached-mutable-20261130/results.csv`、`analysis.md`（6963c4690d） | mix1:9，candidate prepare-only rc1、package/files.json不存在；pending product依赖，非guest或verifier结果 |
| case 1 mutable Memcached 三入口producer | 3019 | `experiments/usecases/uc1-specialized/memcached-mutable-20261130/results.csv`、`analysis.md`（ec5f9c9edb） | rc0、实际3entries inet_accept/tcp_recvmsg/tcp_close、package present |
| case 1 mutable Memcached 实际包host准备 | host | `memcached-mutable-20261130/results.csv`、`analysis.md`（ec5f9c9edb） | candidate mix1:9 prepare-only0，使用实际3entry package；更早before-product rc1另列 |
| case 1 mutable Memcached 写后读KVM预检 | 3021 | `memcached-mutable-20261130/results.csv`、`analysis.md`（31f4613bf3） | rc0，2fastGET/564B、pad0beforeSET/1afterACK，8valuechanges/278comparisons/0mismatch；3trusted0verified、pubrestore3/3/errors0，finalinvalid1；1s1:9共86,942ops/86,880.58ops/s/p991.079ms/misses0，pids/socket0/0、drain0.104558616s；分项GET/SET见§二，非matrix性能比 |
| case 1 mutable Memcached 六个host cohort plans | host | `memcached-mutable-20261130/results.csv`、`analysis.md`（31f4613bf3） | 三mix的control/candidate共6plans rc0，真实package、诊断目录与cohort raw路径分开；31f发布点无matrix计时行 |
| case 1 mutable Memcached 1:99 五对 | 3022 | `experiments/usecases/uc1-specialized/memcached-mutable-20261130/analysis.md`、`results.csv`（883480240b、c193478258） | 10个4vCPU/2GiB臂，Total配对中位−922.46ops/s（−3.612468%）、p99−0.128ms，nginx−3.763681%/p99−2.720ms；完成7,539,872ops；5候选3trusted0verified/pubrestore3/3/errors0/invalid1/timedhits-bytes0；原Memcached处理请求但3根含tcp_recvmsg仍安装，全部GET/SET/逐臂/host限界见§二 |
| case 1 mutable Memcached 1:9 五对 | 3023 | `experiments/usecases/uc1-specialized/memcached-mutable-20261130/analysis.md`、`results.csv`（883480240b、c193478258） | 10个4vCPU/2GiB臂，Total配对中位−4,116.60ops/s（−16.307677%）、p99+1.792ms，nginx−9.769710%/p99+1.040ms；完成7,419,679ops；5候选3trusted0verified/pubrestore3/3/errors0/invalid1/timedhits-bytes0；原Memcached处理请求但3根含tcp_recvmsg仍安装，全部GET/SET/逐臂/host限界见§二 |
| case 1 mutable Memcached 1:1 五对 | 3024 | `experiments/usecases/uc1-specialized/memcached-mutable-20261130/analysis.md`、`results.csv`（883480240b、c193478258） | 10个4vCPU/2GiB臂，Total配对中位−2,895.71ops/s（−5.860952%）、p99+0.080ms，nginx−3.564319%/p99+0.070ms；完成14,043,394ops；5候选3trusted0verified/pubrestore3/3/errors0/invalid1/timedhits-bytes0；原Memcached处理请求但3根含tcp_recvmsg仍安装，全部GET/SET/逐臂/host限界见§二 |
| case 1 ext4 component dry-run | host，无 guest | `ext4-overwrite-regression-20261130/results.csv`（8e137a7b88） | rc 0，1 requested root；完整 stable 函数对冻结 headers 的准备检查 |
| case 1 ext4/libMicro guest-launch dry-run | host，无 guest | `ext4-overwrite-regression-20261130/results.csv`（8e137a7b88） | rc 0，3 planned windows；4 vCPU / 2 GiB、snapshot ext4、官方 CLI 与完整调用窗口分配；计划窗口不是执行结果 |
| case 1 official libMicro pwrite 构建 | 2985，无 guest | `ext4-overwrite-regression-20261130/results.csv`（0562f0a5d2） | rc 0，1 static binary；固定 revision f5dbb6e036398048f079c989e214a6d72aaa9aba，Linux make target；无 us/call 结果 |
| case 1 ext4_block_write_begin producer | 2986，无 guest | `ext4-overwrite-regression-20261130/results.csv`（0562f0a5d2） | rc 0，1 entry、package present；stable a11dedb18cd0，无 image rebuild；guest 性能、实际 folio order 尚无观测 |
| case 1 ext4/libMicro finite preflight 三窗 | 2988 | `experiments/usecases/uc1-specialized/ext4-overwrite-regression-20261130/analysis.md`、`results.csv`（91e7e48196） | rc0、3×3s；contained invocations1,177/994/1,043，median0.273/0.273/0.273us/call；1trusted/0verified、pubrestore1/1、两update0/detach0；FileNotFound/PROC_PAGE_MONITOR缺失，folio order unknown，负的逐invocation调整中位保留 |
| case 1 ext4/libMicro tracefs preflight | 2995 | `ext4-overwrite-regression-20261130/analysis.md`、`results.csv`（91e7e48196） | rc0、3 windows/发布恢复1/1；工作负载正常，observer EINVAL、folio order unknown；CSV未给每窗数值，非30s cohort |
| case 1 ext4/libMicro adapter preflight | 2996 | `ext4-overwrite-regression-20261130/analysis.md`、`results.csv`（91e7e48196） | rc1、observer EINVAL且driver NameError(target)，本地修正4efe8368c1；该次没有完成的30s cohort，不补每窗值或folio order |
| case 1 ext4/libMicro repair 三窗 cohort | 2998 | `experiments/usecases/uc1-specialized/ext4-overwrite-regression-20261130/analysis.md`、`results.csv`（20b0afadbb、8636bb854a） | 4vCPU/2GiB，image/fixed/image各30s；median0.253/0.263/0.253us/call，修正窗+0.010us/+3.952569%成本；完整落窗9,075/9,942/9,680，总28,971/rc0，225负/1零/268窗外/6跨界；1trusted/0verified、发布恢复1/1、两update0/detach0；12邻居窗口、host/6条observer诊断见§二；folio unknown，无逐入口见证或file-content oracle |
| case 1 UDP official benchmark 准备 | 3008 | `experiments/usecases/uc1-specialized/udp-reconnect-regression-20261130/results.csv`（ef417f4663） | rc0、1 static binary，作者原始C；尚非应用运行 |
| case 1 UDP reconnect component 准备 | 3009 | `udp-reconnect-regression-20261130/results.csv`（ef417f4663） | rc0、1 udp_lib_hash4 entry/package，冻结NativeABI |
| case 1 UDP adapter host dry-run | host | `udp-reconnect-regression-20261130/results.csv`（ef417f4663） | rc0、3 planned windows，scope/publisher/controller均/udp-hash4 |
| case 1 UDP reconnect finite preflight | 3012 | `udp-reconnect-regression-20261130/analysis.md`、`results.csv`（f62974b941） | rc0，reported-send-attempt pps205,673.5/668,581/201,920，contained2/6/2，总15invocations/非零exit0/非空stderr0；1trusted0verified、pubrestore1/1/errors0、loop/controller0；12邻居短窗见§二，非30s cohort或成功交付吞吐 |
| case 1 UDP reconnect 完整三窗 | 3015 | `experiments/usecases/uc1-specialized/udp-reconnect-regression-20261130/analysis.md`、`results.csv`（64842d2dbb） | 4vCPU/2GiB，reported-send-attempt pps123,555/608,958.5/171,212，修正对前/后4.928643×/3.556751×；contained13/72/24，总113rc0/stderr0、109完整+4partial/0whollyoutside；1trusted0verified、pubrestore1/1/errors0、更新3.165147/1.137474ms；12邻居窗/host/诊断见§二；非交付吞吐或完整因果证明 |
| case 1 Apache 应用准备 | 2927 | `experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`（5e9fdf0f4d） | rc 0；Apache 2.4.58-1ubuntu8.20、APR 1.7.2-3.1ubuntu0.1、APR-util 1.6.3-1.1ubuntu7.1，1,539 kB 包；未编译组件/镜像 |
| case 1 Apache 首次 preflight | 2929 | `experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`（5e9fdf0f4d） | rc 1、ConnectionReset104；原版预热 1 请求/5.01 s（0.20 req/s）、39 read errors / 1 timeout，时延样本缺失；trusted 2、发布恢复 2/2、错误 0；关闭后 sockets 0 |
| case 1 Apache 原版诊断 | 2931 | `experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`（5e9fdf0f4d） | rc 1；0 请求/5.01 s、81 read errors / 0 timeout；31 UID 查找失败、31 child abort、31 缺 libgcc_s unwind；无组件；正常关闭 0 / sockets 0 |
| case 1 Apache 修正依赖后 preflight | 2935 | `experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`（5e9fdf0f4d） | rc 0；2 fast GET / 8,604 B，7 fallback + fragmented input 匹配、完整性 0 错；trusted 2、发布恢复 2/2；7 个 leader-ID wakeup 0（worker-TID 覆盖缺失）；预热 68,029 请求 / 5.10 s、13,340.72 req/s、p99 13.92 ms |
| case 1 Apache 五对与原策略 nginx | 2937 | `experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`（5e9fdf0f4d） | 十臂一次完成；Apache 中位配对 **+85,848.41 req/s（+622.1143%）/ p99 −6.76 ms**，nginx peer **+11,770.66 req/s（+97.7139%）/ −4.62 ms**；五候选 trusted 2 / verified 0、发布恢复 2/2、错误 0；完成 14,699,748、排队 14,699,889（+141）；load1 max 4.96–10.05、runnable wait 15.244–36,550.160 ms；逐对数与范围见 §二 |
| case 1 Redis 内核 GET r2 | 2097 | `redis-tcp-20261127/analysis.md`（364b9e50cc） | 五对，GET 吞吐差中位 **+2,901.23 req/s**、p99 差中位 **−0.072 ms**；trusted 2 / verified 0、发布恢复 2/2、值不符 0 |
| case 1 Redis 修正 GET 组 | 2144 | `experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md`、`cohort-2144`（364b9e50cc） | 五对，GET 差中位 **+50,327.46 req/s**（+144.9179%）、p99 差中位 **−2.016 ms**；对照 34,728–36,645、候选 83,285–88,834 GET/s |
| case 1 nginx 静态 GET | 2159 | `nginx-http-20261128/analysis.md`（f9753fde9b） | 差中位 **+60,099.85 req/s**（+473.2273%）、p99 差中位 **−5.542 ms**（−19.7871%）；pair 2 p99 +49.9 ms |
| case 1 nginx 运行中切换 | 2177 | `live-combinations-20261128/analysis.md`（89fd5a9a95） | 同一客户端 91 s，前/中/后 27,437.886 / 216,307.230 / 31,922.590 req/s，p99 6.371 / 0.1775 / 6.2515 ms；入口发布/撤回 38.692830 / 3.923440 ms |
| case 1 Redis 运行中切换 | 2179 | `experiments/usecases/uc1-specialized/live-combinations-20261128/analysis.md`（89fd5a9a95） | 28,535.866 / **19,956.482** / 28,854.650 GET/s；中段 p99 4.395 ms；入口发布/撤回 24.115259 / 0.278576 ms |
| case 1 Redis 已建立连接接管 | 2187 | `live-takeover/analysis.md`（2d2d5b7b85） | 32 个负载源端口全部命中、405,780 次内核回复；7 条 cache_miss、25 条交回；三段 22,233.922 / 16,823.840 / 22,163.925 GET/s；入口事务 50.964805 ms |
| case 1 Redis 双实例同 guest | 2180 | `experiments/usecases/uc1-specialized/live-combinations-20261128/analysis.md`（89fd5a9a95） | 6379 已发布 24,035.345 GET/s（p99 12.755 ms）、6380 未发布 5,378.495（13.639 ms）；同 guest 共享 CPU，不是配对速度比 |
| case 1 Redis 双实例原因 | 2188 | `experiments/usecases/uc1-specialized/redis-tcp-20261127/live-takeover/analysis.md`（2d2d5b7b85） | 6379 的 32 个负载端口全部匹配，最终全部因 cache_miss 交回，1,776,168 次内核回复；4 种 miss 键都不在 99,997 键缓存里 |
| case 1 Redis 系统调用快捷路径 | 2107 | `redis-syscall-shortcut-20261127/analysis.md`（f1b6ec48a5） | 五对 GET 差 −563.15 / −1814.89 / +1822.13 / +301.31 / +4.74 req/s（中位 **+4.74**）、p99 中位 0；SET 差中位 **−505.34 req/s** |
| case 1 路径查找系统调用作用域二分 | 1727 | b3d3da35ad | `lookup_fast` HIDE 版按 cgroup 发布：database 作用域 ENOENT、build 作用域看到文件 |
| case 1 slab-zeroing producer host准备与review | host | `experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md`、`results.csv`（0502e72630） | producer dry-run0，review无blocking issue；完整kfree/kmem_cache_free两caller/一处slab_free predicate，沿用原hook，未改image/verifier/allocator实现；只覆盖当前task/caller paths，非全allocator erasure |
| case 1 slab-zeroing两caller producer | 3071 | `experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md`、`results.csv`（88d2bba54d） | rc0/13.417096s/2roots，actual scope_records均含slab_free+slab_free_hook inline origins；binding CSV为numeric IDs，helper-name文本0不证明无Native imports，changed TU/root ELF证据另核对；auto非load tier；只读metadata曾AttributeError后修正，无rebuild/guest |
| case 1 slab-zeroing有限KVM host预检准备 | host | `experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md`、`results.csv`（88d2bba54d） | dry-run0；3×3s/8vCPU/256clients；host计划不代表guest执行 |
| case 1 slab-zeroing有限KVM预检 | 3072 | `experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md`、`results.csv`（2cca511f98、d662109bfc） | rc0/77.959744s，2actualtrusted0verified/entries2/2/errors0；1graph2functions3policies/updates57.807010-0.575224ms/detach0；15短窗见上表，PG8711.714243/10135.909662/9078.159861TPS/p99184.083/96.242/123.816；PG-loader-amcheck0/8000keys0mismatch/clienterrors0；legacy83555非窗外数，descriptive verified及kfree pipeline1/source_native1另保留 |
| case 1 slab-zeroing正式cohort host dry-run | host | `experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md`、`results.csv`（2cca511f98） | rc0；3×30s/8vCPU/256clients，独立exact host plan，无guest性能结论 |
| case 1 slab-zeroing正式global/PG-only三窗 | 3073 | `experiments/usecases/uc1-specialized/slab-free-zeroing-20261130/analysis.md`、`results.csv`（41b6766afd、55f70f6b45） | 8vCPU4GiB/256clients8threads、15完整应用窗及5组方向见上表；PG9584.812200/11203.873633/10842.923945TPS/p99214.726/56.698/58.683，scoped/global−3.221651%；actual2trusted0verified/2/2/errors0，1graph3policies/updates39.415233-.139523ms/detach0；1000566PGtx0fail=949217inside+51349outside，552620network=493067issue-inside+59553outside/48crossend/legacy99632非窗外数；warm0tx/8missingfinalvCPU，无per-object erasure或security-effectiveness结论 |
| case 1 DNS/TCP官方应用包host准备 | host | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（de23ab2b48） | application-dry-run0；官方Unbound/DNSperf依赖staging计划，尚无guest/版本实测/queries-per-second结果；计划4vCPU2GiB、5pairs10arms，DNS主指标completed queries/s，缺失p99未知 |
| case 1 DNS/TCP双root producer host准备 | host | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（de23ab2b48） | producer-dry-run0，requested2receive roots、无image build；fixed immutable local record/ID变化/fallback oracle仍待执行，实际entries/tier/publication未知 |
| case 1 DNS/TCP shared adapter Python编译 | host | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（de23ab2b48） | python-compile0；复用现有guest/service_measure/stats/drain，无新parallel runner；官方1s预检及5pair cohort尚无结果，HTTP403/404发现诊断另保留 |
| case 1 DNS官方client语义与plan review | host / source review | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`（fea24d43c2、2cfef0f0be） | DNSperf4thread groups=8sender/receiver OS threads、4total sockets/4total outstanding，Unbound另4threads；官方average(min,max)/RCODE解析修正、不合成p99；review无blocking defect，actual preparation/guest未产生结果 |
| case 1 DNS官方应用包实际准备 | 3075 | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（7e7eb63a56） | rc0/2.845662s；Unbound1.19.2-1ubuntu3.12、DNSperf2.14.0-1build2，host版本/help0/0；应用与dependencies准备，不是guest benchmark |
| case 1 DNS receive组件实际producer | 3076 | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（7e7eb63a56） | rc0/13.700012s、exact2roots inet_accept/tcp_close；auto非actual load tier，未改image/Native；无guest byte oracle或吞吐结论 |
| case 1 DNS candidate/control launch host准备 | host | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（7e7eb63a56） | 两generated launches rc0/sh-n0；脚本Unbound在/unbound、nginx root、official5s warmup；仍是host输入准备 |
| case 1 DNS finite KVM第一次payload回执 | 3077 | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（78c7d4662e） | rc1/7.684671s，缺libprotobuf-c.so.1、application start/发布/计时前结束；已staged库未纳入resolver payload映射，原失败保留；named runner defect修复后fresh preflight2，非verifier拒绝或已测性能 |
| case 1 DNS finite KVM第二次preflight | 3078 | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（172c0b25c1） | rc0/19.158412s、10full-byte compares0mismatch/2fasthits100wireB/ID0-65535；actual2trusted0verified/2/2/errors0/controller0；1s DNSperf7410completed/7403.788222QPS/0lost，5sNative37157/7430.389467/0lost，全部query-vs-connection latency见上表；p99/interrupted未知，shutdown0/drain.108930322s/PIDs0sockets0；setup非paired gain |
| case 1 DNS corrected-payload正式launch host准备 | host | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`（172c0b25c1） | formal control/candidate两host dry-runs0；同protocol/component/client settings、5pairs/30s每arm待正式cohort；3077失败保留，无component rebuild/formal replay |
| case 1 DNS/TCP固定local record正式五对 | 3079 | `experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md`、`results.csv`（800d6e2ccf） | 10arms/5pairs；DNScompleted-QPS ratio中位8.012075×/+701.207506%、range6.020009–10.438653×，paired delta7816.240744QPS/mean−.216ms；peer吞吐中位−3.596641%/p99−.210ms，完整10臂与各对成本见上表；1512089sent/1512088completed/1lost，candidate1343021fasthits/67151050wireB=completed；各candidate2trusted0verified/2/2/errors0，9596201peer0HTTPerrors，guestCPUunknown/19finalvCPU缺样，固定record/TCP/Native同配置范围 |
| case 2 atime-filter-order-r3 | 1516 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1516 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [20.0, 20.0] / candidate [20.42, 20.42]；Both arms incomplete;no successful pair. |
| case 2 clockevents-compact-fallback-r3 | 1533 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1533 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [23.96, 23.96] / candidate [31.03, 31.03]；Both arms incomplete;no successful pair. |
| case 2 atime-filter-order-r3 | 1578 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1578 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [28.38, 28.38] / candidate [16.49, 16.49]；Both arms incomplete;no successful pair. |
| case 2 atime-filter-order-r3 | 1612 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1612 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 1 项：+2.975450026 s；中位 +2.975450026 s；host load1 control [7.1, 7.1] / candidate [6.65, 6.65]；Median paired difference is positive. |
| case 2 atime-filter-order-r3 | 1614 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1614 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：-2.164042659 / -0.422142938 / +0.842617280 / +0.074936191 / +1.057036752 s；中位 +0.074936191 s；host load1 control [4.5, 5.6] / candidate [4.42, 7.57]；Median paired difference is positive. |
| case 2 stat-output-merge-r3 | 1624 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1624 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：+2.054849835 / -1.918523567 / +0.303292494 / +2.962058639 / -4.833086950 s；中位 +0.303292494 s；host load1 control [5.03, 7.11] / candidate [4.54, 6.52]；Median positive;judged independently from1623. |
| case 2 free-to-pcs-cached-capacity | 1638 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1638 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [9.76, 9.76] / candidate [10.25, 10.25]；Stopped startup failure;no successful pair. |
| case 2 free-to-pcs-cached-capacity | 1647 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1647 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：-14.967047777 / +0.592579266 / +1.530714973 / +0.464696765 / -1.021915527 s；中位 +0.464696765 s；host load1 control [7.31, 16.83] / candidate [8.76, 15.35]；Median positive;table-only loading/no separate entry evidence and runner failures also retained. |
| case 2 w2-request-lease | 1654 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1654 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [4.56, 11.79] / candidate [5.46, 11.44]；Missing lease adapter;failed arms,no complete comparison. |
| case 2 w2-request-lease | 1683 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1683 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [5.12, 9.6] / candidate [6.54, 13.43]；Trusted receive-path TCP WARN and failed arms,no complete comparison. |
| case 2 w2-no-recvmsg | 1686 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1686 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [4.19, 13.98] / candidate [5.18, 16.24]；Incomplete W2 publication/build comparison. |
| case 2 w2-no-recvmsg | 1701 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1701 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：-7.412504781 / -0.198271821 / -1.800998916 / +0.337703532 / -1.474156251 s；中位 -1.474156251 s；host load1 control [5.92, 7.65] / candidate [4.76, 6.93]；Candidate scope outside build cgroup and publication.rc1;negative raw build median is not a measured candidate effect. |
| case 2 ra-async-grow-double | 1737 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1737 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：-1.763933123 / -1.732868559 / +1.625341295 / -2.063138531 / +0.056271657 s；中位 -1.732868559 s；host load1 control [3.7, 6.11] / candidate [4.49, 5.58]；Operator/coordinator correction:rule scope outside build cgroup,candidate never ran in build. |
| case 2 ra-sync-grow-double | 1739 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1739 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：+1.266262536 / -3.518244112 / -1.444456874 / +3.569489688 / +1.299438428 s；中位 +1.266262536 s；host load1 control [4.05, 9.19] / candidate [4.15, 11.72]；Operator/coordinator correction:rule scope outside build cgroup,candidate never ran in build. |
| case 2 ra-async-grow-double | 1740 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1740 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 4 项：+0.892476021 / +0.031559410 / -4.615492193 / +0.222881756 s；中位 +0.127220583 s；host load1 control [5.49, 9.19] / candidate [6.29, 11.72]；Operator/coordinator correction:candidate never ran in build;failed arms retained. |
| case 2 ra-sync-grow-double | 1741 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1741 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 3 项：-0.380467809 / -0.489534038 / -0.514453858 s；中位 -0.489534038 s；host load1 control [4.25, 20.07] / candidate [4.49, 11.57]；Operator/coordinator correction:candidate never ran in build;failed arms retained. |
| case 2 ra-async-grow-double | 1742 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1742 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 2 项：-1.778591369 / +3.314221268 s；中位 +0.767814949 s；host load1 control [11.33, 18.41] / candidate [11.82, 20.07]；Stopped under duplicate startup publication defect;reach unknown,not a negative witness. |
| case 2 ra-sync-grow-double | 1743 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1743 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [17.43, 18.41] / candidate [12.04, 14.06]；Stopped under duplicate startup publication defect;no complete successful pair. |
| case 2 avg-vruntime-nice0-divide | 1759 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1759 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 4 项：+40.180072104 / -2.332510755 / -6.700866613 / +1.500699520 s；中位 -0.415905617 s；host load1 control [6.47, 14.06] / candidate [5.57, 17.43]；Mixed runner/duplicate startup publication;failed arms,not a complete integrity-passing cohort. |
| case 2 idmap-inline-search | 1766 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1766 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 1 项：+2.313944138 s；中位 +2.313944138 s；host load1 control [4.32, 4.32] / candidate [9.68, 10.08]；Stopped on invalid run_cnt criterion;one completed pair preserved,no full cohort. |
| case 2 avg-vruntime-nice0-divide | 1771 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1771 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 3 项：+0.924310442 / +61.818167172 / +38.334485137 s；中位 +38.334485137 s；host load1 control [4.98, 22.25] / candidate [5.05, 22.56]；Median positive;three complete pairs and failed remaining arms retained. |
| case 2 idmap-inline-search | 1773 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1773 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 0 项：缺失 s；中位 缺失；host load1 control [22.4, 22.4] / candidate [9.58, 22.2]；Post-build silent-progress defect;stopped-trial rows have no successful pair. |
| case 2 ra-async-grow-double | 1792 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1792 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 5 项：+2.066878986 / +18.476490675 / -1.285576176 / +16.944892179 / -6.738567555 s；中位 +2.066878986 s；host load1 control [17.37, 23.16] / candidate [16.05, 112.9]；Complete cohort;median positive. |
| case 2 ra-sync-grow-double | 1793 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-cohort-rejudgement.csv` 的 job 1793 行、`case2-cohort-arms.csv`（78289b0587） | 配对差列 4 项：+2.366611443 / +19.721027550 / +8.580839015 / -12.028289644 s；中位 +5.473725229 s；host load1 control [17.37, 23.16] / candidate [16.05, 112.9]；Last pair QMP failures;four-pair descriptive median positive,integrity/completion does not pass for full cohort. |
| case 2 提案 1623（libbpf 五对） | 1623 | `case2-cohort-rejudgement.csv`（9b2312e512） | 五组 build 配对中位按 1623/1794/1860/1875/1921 依次 −0.311 / −1.708 / −0.652 / −16.950 / −0.177 s；首个收益自 producer 1452 起 **25,777.788270558 s** |
| case 2 提案 1794（libbpf idmap-inline） | 1794 | `cohort-1794/analysis.md`（374f3f3346） | 五对中位 **−1.708308873 s**（对照中位 65.463567180 s 的 −2.610%） |
| case 2 提案 1860（current_time 查询位） | 1860 | `next9-time/analysis.md`（374f3f3346） | 五对 −0.652358035 / +27.935148469 / −10.613190813 / −6.977719676 / +1.069599533 s，中位 **−0.652358035 s**；10 臂 16 个标量状态全 0 |
| case 2 提案 1875（libbpf 逐对） | 1875 | `cohort-1875/analysis.md`（b1f8b29d76） | 逐对 +90.222954256 / −36.501242613 / −55.288780249 / +22.143384435 / −16.950225115 s，中位 **−16.950225115 s**，3/5 更快 |
| case 2 提案 1921（percpu_counter 双侧阈值） | 1921 | `next12-counter-two-sided/analysis.md`（78289b0587） | 五对 −23.682980207 / +28.562804560 / −9.216862515 / +38.473939886 / −0.176892355 s，中位 **−0.176892355 s**；10 臂 16 个返回码全 0 |
| case 2 符号折叠提案 | 1896/1897 | `next11-counter/analysis.md`（1f778f88a6） | 生成的 BPF 字节与重编原版完全相同（绑定前后）；未进计时队列；1897 仍有 36 条站点前提未决 |
| case 2 服务侧 tcp_poll | 1903 | `verify-service-tcp-poll-20261126/analysis.md`（4bb9b583b4） | 五对 nginx p99 差 +390 / −981.28 / −370 / −87.8 / +218.26 ms，中位 **−87.8 ms**；10/10 臂、5/5 对返回 0 |
| case 2 整内核构建（libbpf 版） | 2011 | `linux-kernel-1875-plan.md`（e63071434f） | 五对中位 **−1.573127 s**，对照中位构建 202.09 s（0.84%）；Linux-subtree 组 2010（约 1.1 s）的配对中位差另列下行 |
| case 2 Linux tools/lib/api | 2010 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-subtree-1875-plan.md`（07113421c4） | 五对差 +0.130860 / −0.042741 / +3.970273 / +0.695631 / −0.135309 s，中位 **+0.130860 s**；十 build/ELF/校验 0，load1 4.20–7.62 |
| case 2 LLVMCore | 2026 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/llvm-1875-plan.md`（4e5f4d5fd6） | 五对差 −227.495191 / −41.326675 / +64.531007 / +372.752560 / −40.947779 s，中位 **−40.947779 s（−4.9%）**；十 build/ELF/完整性 0；五候选 verified 1、发布恢复 1/1、错误 0 |
| case 2 npm runner 首次计时 | 2048 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/npm-1875-plan.md`（4bed2cc9fa） | 五对 −9.00 / +41.92 / +123.85 / −16.06 / −13.34 s，中位 **−8.998 s**；十臂均 107 suites（105 passed / 1 failed / 1 skip），4,207/4,210 asserts passed；suite rc 1 提前结束 hold，before-withdraw 记录缺失；发布恢复 1/1 |
| case 2 npm runner 部分修正 | 2056 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/npm-1875-plan.md`（4bed2cc9fa） | 五对 −31.90 / −100.36 / +102.37 / −55.74 / −36.74 s，中位 **−36.737 s**；controller 0、build.done 1、launch 1，before-withdraw 记录缺失；十臂 suites 同 2048、发布恢复 1/1 |
| case 2 npm 完整计时 | 2064 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/npm-1875-plan.md`（4bed2cc9fa） | 五对 +64.608 / +145.367 / −9.341 / +19.159 / −59.720 s，中位 **+19.159 s**；十臂完整性/controller 0，suite 仍 105/107 passed、4,207/4,210 asserts passed；五次发布恢复 1/1、错误 0 |
| case 2 三负载同次启动按作用域组合 | 2923 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/scope-1875-analysis.md`、`scope-1875-results.csv`（a7bd215386、40cf9aeac6） | Linux 315.402338→173.177773 s（−142.224565）、LLVM 435.891125→290.693888（−145.197237）、npm 211.059170→103.026302（−108.032868）；两个 build/ELF 0、trusted 1、发布恢复 1/1；npm 两阶段 suite rc 1、wrapper 0，未换函数却快 51.186%；load1 max 16.26、runnable wait 234,050.816898 ms，顺序/缓存/争用均保留 ；两阶段各用新 overlay/build outputs，无 cache flush，guest page cache 可复用、host cache 未测，原产物未复用 |
| case 2 冷读填充（`handle_mm_fault` 入口） | 2397（11-29） | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/build-wide-20261128/analysis.md`（3a15573aa1） | 中位 **+32.286604292 s**（逐对候选÷对照比值中位 1.132944195）；逐对 +32.286604292 / −34.052256456 / −37.856368296 / +68.365829837 / +75.207504826 s |
| case 2 匿名映射填充（`vm_mmap_pgoff` 入口） | 2443 | `anon-map-populate-20261129/analysis.md`（70e0c887e8） | 10 臂全 0、02:01:48–02:56:33；中位 **+32.878661572 s**、逐对候选÷对照比值中位 1.174666882（对照÷候选 0.851305）；五对 −111.067009 / +9.955405 / +139.058105 / +87.419617 / +32.878662 |
| case 2 `__x64_sys_brk` 入口 populate | 2464 | `brk-populate-20261129/analysis.md`（fe977d0c09） | 03:05:52→03:56:28 返回 Failed 1；十臂各尝试一次、九臂完整观测；对照 `pair-03-image` QMP 超时（`pin_vcpus`）→ 记录判 **INCOMPLETE** |
| case 2 全内核五候选（memset） | 2060 | `linux-kernel-agent-20261127/analysis.md`（b86656c76d） | 五候选实际加载 verified 1 / trusted 0、发布恢复 1/1、错误 0；中位 **+19.257882332 s** |
| case 2 word8 五臂 | 2069 | `linux-kernel-agent-20261127/analysis.md`（b86656c76d） | 五臂 verified 1 / trusted 0；中位 **+7.360024626 s**、逐对 −50.422339079 / +8.745250251 / +56.172458353 / +7.360024626 / −13.311101202 s |
| case 2 build cgroup 内核热点 | 2434 | `build-task-profile-20261129/analysis.md`（1d2cd9c678） | 2,604 轮采样 / 10,416 个全 vCPU 样本、2,488 符号化；build cgroup 73 占 903 个、`kernel_init_pages` 297 |
| case 3 TTWU_QUEUE patch路径准备失败 | 3052 | `experiments/perf/realtime/scheduler-scopes-20261130/ttwu-analysis.md`、`ttwu-receipt-3052.json`（631fe5bcf0） | rc1、C编译前flat-TU patch路径不符；无新guest |
| case 3 TTWU_QUEUE static root未保留 | 3053 | `experiments/perf/realtime/scheduler-scopes-20261130/ttwu-analysis.md`、`ttwu-receipt-3053.json`（631fe5bcf0） | rc0/10.689s但0entries/0retained units；constant-false static root被C frontend优化移除，未发布或进入guest |
| case 3 TTWU_QUEUE used入口host产物 | 3055 | `experiments/perf/realtime/scheduler-scopes-20261130/ttwu-analysis.md`、`ttwu-receipt-3055.json`（631fe5bcf0） | rc0/15.634s、1真实text-target entry；4shell host dry-run通过，Native ABI/源码scope保留；guest0、实际tier/服务性能未测，scope是current waker |
| case 3 TTWU_QUEUE服务三窗 | 3056 | `experiments/perf/realtime/scheduler-scopes-20261130/ttwu-analysis.md`、`ttwu-results.csv`、`ttwu-output-3056.tar.gz`（2423a9ad29） | rc0/101.630666013s，4vCPU/8192MiB；nginx15261.37/17893.26/13835.18rps、p99145.99/34.97/38.26ms，PG51712.568260/87775.583799/89609.926130TPS、mean4.834/2.848/2.790ms；两发布各1trusted0verified、pubrestore1/1/errors0；15statuses0但PGwarm tx0/308856/303589，query532非body-hit，全部比较/初态/host限界见上文 |
| case 3 image/global/PG-only tick计划与review | host / plan review（guest结果待返回） | `experiments/perf/realtime/preempt-none-20261130/analysis.md`（3cbfc9ee75、14fb0aab4f） | 复用package/8vCPU4GiB/256clients8threads/max_connections288，计划3×3s setup后3×30s窗；同一resident graph的Native0/global1/database1 policy，review无blocking issue；无新guest结果/性能数，非完整PREEMPT_NONE构建 |
| case 3 image/global/scoped有限KVM预检 | 3069 | `experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`（e3f6482bde、64c1aa006e） | rc0、1resident function/3policies/1component load/2updates7.249424和3.215391ms/detach0；3s窗PG10370.449203/10658.947470/10829.773062TPS、p9961.866/51.511/50.518ms，完整15应用窗及真实hostseconds见上表；PG256clients8threads、cgroup13，amcheck/pgbench/loader0，warm0tx、8000Rediskeys0mismatch/networkerrors0/legacy late70999（非窗外数）；96452raw=48914issue-inside+47538outside，48crossend；非30s正式cohort |
| case 3 global/scoped正式cohort host dry-run | host | `experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`（e3f6482bde） | rc0；3×30s/8vCPU/256clients exact host plan保留，未据此声称guest执行或正式性能结果 |
| case 3 image/global/PG-only tick正式三窗 | 3070 | `experiments/perf/realtime/preempt-none-20261130/analysis.md`、`results.csv`（64c1aa006e） | worker0/8vCPU4GiB/256clients8threads；PG9820.379778/11140.025268/10747.073601TPS、p99126.632/73.895/79.171，全部15应用窗/计数/时长见上表；1trusted0verified/pubrestore1/1/errors0、1load3policies2updates25.468783/1.534128ms/detach0；995495PGtx0fail/951732inside43763outside，550953network/497167issue-inside53786outside/48crossend、legacy99020非窗外数；warm0tx/8finalvCPU缺样，固定顺序不赋因果 |
| case 3 TTWU normal-request service host准备 | host / 3085请求 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`（529f6c27da、933e8891df） | 原singleobject/census_tiers=1verified request0trusted request；当时conditional normal-mode只选all-explicit-verified manifest（后续混合支持见93b8f07caa）。4shells738staged files/4vCPU8192MiB，host dry-runs/Python compilation通过；VIEWkvm10GiB reference/27GiB available，actual tiers待随后receipt |
| case 3 TTWU normal-verified三phase服务 | 3085 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`、`ttwu-results.csv`（4481c10fe6） | worker0/100.988910s；两actualpub各1verified0trusted/entries1/1/errors0/refused0/pipeline0，旧3056各1trusted0verified保留。nginx14924.67/15800/14260.85rps、p99106.35/609.07/36.67ms；PG60946.603862/78708.952529/84943.903391TPS、average4.102/3.176/2.943ms（非p99），6rawrows/15statuses匹配；PGwarm0/335714/298688tx，host10.28/70samples/wait271.73558ms last-readable/4final缺样，fixedorder/current-waker scope |
| case 3 ROS2 十对（同源 unroll4 对照） | 2153 | `ros2-scoped-20261123/analysis.md`（10c8e95a68） | 19/20 次回到目标位置；AOT/Native 最大日志超限比中位 **1.661782**、状态送达间隔比 1.15625、PostgreSQL 成本比 **1.109023**；每臂 receipt −1、848 条 pipeline findings、681 trusted / 0 verified |
| case 3 PREEMPT_RT 对照 | 2009 | `will-20261127/preempt-rt.md`（4c0229a235） | 官方 7.1.8 RT：超期 **20/18,555（0.108%）**、执行 p99 **189.99 µs**、完成间隔 p99 1.245 ms / 最大 130.785 ms、PG 962.42 TPS；load1 3.41 |
| case 3 Native 对照 | 1725 | `will-20261127/preempt-rt.md`（4c0229a235） | 143/18,849（0.759%）、执行 p99 873.79 µs、完成间隔 p99 3.781 ms / 最大 896.456 ms、PG 265.19 TPS；load1 7.60 |
| case 3 sleeper 组件 cohort（打包 OOM 那批） | 2643 producer + 2650 | `scoped-sleeper-20261129/analysis.md`、`cohort-2650/summary.json`（ae28257fe7） | producer 返回 0 / 14.603 s、峰值 PSS 876,554,240 B；2650 40 臂全试 / 36 导出，36 臂 kernel log 全有 OOM（18 workloads 的 image-link 计时前被杀、18 process 的 1,732 次 `stress-ng-vm` 被杀） |
| case 3 sleeper 续跑（打包修正后） | 2780 + 2905 | `experiments/perf/realtime/scoped-sleeper-20261129/packed-summary.json`、`packed-scope-windows.csv`、`packed-scope-pairs.csv`（4147d24737） | 40 行、39 个计时臂（Native 10+10、AOT 10+9），缺 07-aot-process；每臂 853 entry / 53 表 linked/restored、1,020 trusted；原读数 AOT/Native 超限比 9.518、间隔比 1.000、PG 成本 1.108/1.208 仍见 §二；最终 Native/AOT 作用域/共享执行 p99 比 **1.168191/1.195978**、完成间隔 p99 **0.905062/0.764823**、TPS **1.061280/1.276766**；四组绝对数见 §二 |
| case 3 作用域 source-export 队列 | 2492 + 2508 | `experiments/perf/realtime/will-20261124/component/recording-results/source-export-scoped-run-2492/summary.json`、`scope-pairs.csv`（ae28257fe7） | 36/40 有导出；缺 01-native-process、01-native-workloads、03-aot-process、08-native-workloads；Native 8 对 / AOT 9 对，作用域/共享执行 p99 比 **0.912700/1.103749**、完成间隔 p99 **1.023316/0.614015**、TPS **1.047597/0.941760**；原状态和零位置观测均保留 |
| case 3 更早的作用域尝试（发布故障链） | 2329、2388、2391、2435、2453、2492、2524、2511 | `ros2-qualify-native-r3-fault.md`、`component/decision-retain-results.csv`（aa3de8fa08、f6ce31f7bb、a59eb675f2） | 2388 定位递归 `mmap_lock`；2391 越过递归锁后仍在 `__rmqueue_pcplist+0x7eb` 摘除 poison 节点；2492 只有 6 臂完成、返回 1（3,150.096 s）；2524/2511 各次 0 个完成臂 |
| case 4 按请求（2112–2118） | 2112–2118 | `request-http-20261123/analysis.md`（e041b5c002） | 994,872 个被测请求、字节不符 0；选中整请求代价 1.672（Native）/ 1.559（AOT），其他 0.902 / 0.953，通用 1.101 / 1.004；进出绑定中位 56.35 / 46.07 与 66.65 / 59.68 µs |
| case 4 两类 HTTP 请求共存 | 2303 | `cohort-2303/analysis.md`（93d11219ec） | 五对：选中类中位差 **+58,616.10 req/s**（+296.6018%）、p99 −1.000 ms；其他类中位差 **+12,645.91 req/s**、p99 −0.070 ms（逐对 −0.070/+1.330/−0.240/+0.100/−0.480）；load1 3.51–13.73 |
| case 4 按文件 mballoc 五对 | 2261/2262 | `pg-cohort-runnerfix-2261/interpretation.md`（693995ca44） | scan 收益中位 **−93.107 ms**、TPS 收益中位 **−18.032753 TPS**（相对 −4.6769% / −2.3911%）；十臂返回码全 0；extent 16396 的 58→57 与 21→19 单列 |
| case 4 P1 mballoc 十格终局 | 1675/1680/1611–1613 | `mballoc-policy-20261124/analysis.md`（693995ca44） | 十格都有终局尝试，只有 pair 00/01 完整；extent 变化一致：数据文件 106→68、WAL 19→13（1675、1680） |
| case 5 phobos 三臂 | 2360–2362 | `experiments/case5-verified-view/view-20261123/analysis.md`（9b87ee0e69） | 2,048 MiB / 四 vCPU / 同一 ext4 数据盘；选中 nginx 单 30 s 窗口 51,709.47 / 50,690.56 / 42,350.73 req/s |
| case 5 gVisor 容器臂 | 2008 | `gvisor-20261127/analysis.md`（370426148f） | 不可信 nginx 在 gVisor 下 **637.83 req/s**（Native 8,778.70 的 0.073；verified 视图是它的 9.30 倍）、p99 76.72 ms；可信 peer 18,021.86 req/s / 755.28 TPS；完整性 0/0/0 |
| case 5 gVisor 与 stock VM 六窗 | 1540–1590 | `gvisor-vm-20261124/analysis.md`、`results.csv`（048ec1cdf0） | gVisor 6 窗容器 68.69–109.98 req/s、p99 1,570–1,870 ms、每窗 19–56 次超时；容器/peer 请求比 **0.038–0.059（中位 0.051）**；stock VM 同指标 0.895–1.150、Native 对照 0.723–1.286，各为逐窗观测 |
| case 5 clone_mnt 调用边界检查 | 无新 guest（读 2942 产物） | `experiments/case5-verified-view/mount/analysis.md`（29ad1c2a16） | 原发布/新组件 952/2,040 B（119/255 slots）；changed/original 的 source、extracted root IR 均 205/201 行，alloc_vfsmnt 1/1、pcpu_alloc_noprof 0/0；lowered 399/391 行、调用分别 0/0 与 1/1；未改源码 host preparation 也内联，未交 guest verifier；2946 verifier −13 与 trusted 结果不变 |
| case 5 clone_mnt 单组件 producer | 2942 | `experiments/case5-verified-view/mount/analysis.md`（6241e2659a） | rc 0；编译 1 个 clone_mnt，将 view 中对应行替换，package 仍为 1,368 行；冻结内核/镜像未改 |
| case 5 mount native-out | 2916 | `experiments/case5-verified-view/mount/analysis.md`、`results.csv`（6241e2659a、8f95973907） | unbindable_copy rc 0、loop_cycle rc 3；nginx 15613.23 req/s / p99 7.65 ms，peer 16047.45 / 7.93，PG 865.530706 TPS / p99 76.469 ms；load1 3.12、queue 17.0394 ms |
| case 5 mount aot-census-view-fixed | 2917 | `experiments/case5-verified-view/mount/analysis.md`、`results.csv`（6241e2659a、8f95973907） | unbindable_copy rc 0、loop_cycle rc 3；nginx 9719.53 req/s / p99 25.64 ms，peer 11648.36 / 20.65，PG 771.923344 TPS / p99 92.203 ms；load1 7.45、queue 17.36655 ms；clone_mnt 冻结体，1,368 verified / 0 trusted、1,334 发布恢复、错误 0 |
| case 5 mount aot-census-view-frozen | 2918 | `experiments/case5-verified-view/mount/analysis.md`、`results.csv`（6241e2659a、8f95973907） | unbindable_copy rc 0、loop_cycle rc 3；nginx 9793.79 req/s / p99 9.45 ms，peer 11805.25 / 9.36，PG 784.934304 TPS / p99 81.253 ms；load1 4.09、queue 15.60021 ms；clone_mnt 冻结体，1,368 verified / 0 trusted、1,334 发布恢复、错误 0 |
| case 5 mount clone-mnt-aot-out | 2945 | `experiments/case5-verified-view/mount/analysis.md`、`results.csv`（6241e2659a、8f95973907） | unbindable_copy rc 0、loop_cycle 未跑；nginx 6507.42 req/s / p99 271.93 ms，peer 7475.22 / 284.91，PG 404.260535 TPS / p99 222.982 ms；load1 6.18、queue 43364.261504 ms |
| case 5 mount clone-mnt-aot-view | 2946 | `experiments/case5-verified-view/mount/analysis.md`、`results.csv`（6241e2659a、8f95973907） | unbindable_copy rc 1、loop_cycle 未跑；nginx 9148.68 req/s / p99 10.32 ms，peer 12216.27 / 8.49，PG 833.602842 TPS / p99 78.278 ms；load1 6.23、queue 17.44955 ms；errno 22、test exit 1 表示修正行为；新体 trusted，verified_error −13；1,367 verified / 1 trusted、1,334 发布恢复、错误 0 |
| case 5 clone_mnt 导入已有 callee producer | 2955 | `experiments/case5-verified-view/mount/analysis.md`（278782586e） | rc 0、1 entry、896 B / 112 slots；alloc_vfsmnt/setup_mnt/free_vfsmnt 各 1 个直接调用 relocation、pcpu_alloc_noprof 0；同一 C 替换定义、view 1,368 行，host dry-run 通过 |
| case 5 mount clone-mnt-imports-aot-view | 2957 | `experiments/case5-verified-view/mount/analysis.md`、`results.csv`（65d7797dfe、aaa5a97638） | job rc 0、test rc 1 / errno 22（修正行为）；实际 clone_mnt tier/execution_tier verified、load_error/verified_error 0；1,368 verified / 0 trusted、1,334 发布恢复、错误 0；nginx 8969.37 req/s / p99 36.73 ms，peer 11570.98 / 31.07，PG 729.038963 TPS / p99 91.764 ms；load1 3.33、queue 16.15636 ms / 30.061074893 s，27 samples；外部臂 2945 未重跑 |
| case 5 已有源码保护观察 | 无 guest（源码/配置） | `experiments/case5-verified-view/mount/analysis.md`（8f95973907） | copy-up 映射检查、splice flags 初始化、COW 跟随写限制的源码观察；漏洞程序 0、runtime positive control 0；无运行防护结论 |
| case 5 扩展源码 listing/patch 获取 | 2970 | `experiments/case5-verified-view/tstamp/analysis.md`（4a8625f3e5） | rc 1、patch 下载 timeout；315 listings / 500 patches 保留；无新 guest |
| case 5 single-parent patch 索引 | 2975 | `experiments/case5-verified-view/tstamp/analysis.md`（4a8625f3e5） | rc 0；1,297 single-parent commits / 139 published-name hunk contexts，159 merges，1,456 distinct listing entries；这是索引阶段数量 |
| case 5 merge patch 索引 | 2980 | `experiments/case5-verified-view/tstamp/analysis.md`（4a8625f3e5） | rc 1、HTTP 422；保留 1,416 patch files，缓存解析 13,239 distinct member commits / 183 contexts；40 listing merges 无生成 patch；不建立完整修复集或本地功能差异 |
| case 5 merge parent comparison 进展 | 2981 | `experiments/case5-verified-view/tstamp/analysis.md`（4a8625f3e5、32314d8456） | 早期记录仍在进行、terminal rc 未记；一个 merge diff 38,480,387 B，comparison 9,815 members；combined diff 尚不将变化分配到独立 fix；后续最终 rc 1、patch request 非零，保留 2,854 patches/30 comparison pages；中间扫描18,614 members/185 contexts/3 C/4 shell matches，无新 guest |
| case 5 同 API 请求与索引接续 | host / 2987 | `experiments/case5-verified-view/tstamp/analysis.md`（32314d8456、bbdc3d2cd7） | 原失败请求后续 rc 0/3,265 B，2987复用缓存接续；早期 terminal receipt 未列；后续2987 rc1、4,619patches/71comparison pages、final index1,297records，未把中间 inventory 当完整修复集 |
| case 5 partial upstream index | 3014 | `experiments/case5-verified-view/tstamp/analysis.md`（31279acf89） | rc1、patch API8fd2b30d187f；persisted partial index6,086records/161published hunk contexts，cache6,169patches/118comparison pages；只读scan21,830members/186contexts；五个broad shell匹配各0option/0prompt/0numbered command lines，未建立新增程序；无新guest/build/runtime |
| case 5 同patch API重试与inventory接续 | host / 3028排队 | `experiments/case5-verified-view/tstamp/analysis.md`（31279acf89） | 同请求后续rc0/6,744B；315sources/cutoff2026-11-30T23:59:59Z/同output目录，VIEW heavy trial1796052947000882312/4GiB reference；31279发布点receipt pending；test表仍3measured pairs/2exit-code differences |
| case 5 inventory接续3028终局 | 3028 | `experiments/case5-verified-view/tstamp/analysis.md`（1abee121d8） | rc1、e761a88cedeb patch API；cache6,599patches/125comparison pages，persisted6,086records/161hunk contexts；partial进度，不是完整修复集 |
| case 5 同一patch API独立重试 | host | `experiments/case5-verified-view/tstamp/analysis.md`（1abee121d8） | e761a88cedeb请求后续rc0/58,650B，与下列host retry诊断分别记，无新增guest结果 |
| case 5 upstream request retry host诊断 | host | `experiments/case5-verified-view/tstamp/analysis.md`（1abee121d8） | 5focused场景通过；transient429/500/502/503/504/transport最多4requests、delay1/2/4s，422不retry；parallel场景1failure/3retainedrecords含prior1；CLI dryrun1,368functions/315sourcefiles；新增guest/runtime verdict0，measured pairs3/exit-code差异2 |
| case 5 315-source inventory完成与selftest归因 | 3032 | `experiments/case5-verified-view/tstamp/analysis.md`（489ad4565f） | rc0；315dated listings，1,456listed commits=1,297singleparent+159merges，direct missing0；22,947expanded records、7,286patches/145pages，1,705source-modifying/186hunk-context/3existing inlineC；10selftest交集commits/20paths/0新增published-body test pairs，现有3pairs/2差异/6未测pair，新guest/build/runtime均0 |
| case 5 functional source-file batch host准备 | host / 3039–3045排队 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（66eb8c789c、b318ac66de） | 表9→19行；7production TU inputs/9requested roots/5commits，7CLI dry-runs rc0；5其他行保留预算策略/exports/config/declarations分类；producer receipts/entries/tier待返回，新增guest/runtime pairs0；现有measured pairs3/exit差异2 |
| case 5 alloc_mnt_ns source-patch producer终局 | 3039 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；1个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 setup_net source-patch producer终局 | 3040 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；1个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 __bpf_prog_free+bpf_timed_may_goto_save/restore source-patch producer终局 | 3041 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；2个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 ____dev_forward_skb hunk-context请求的producer终局 | 3042 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；1个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 bpf_prog_ksym_set_name source-patch producer终局 | 3043 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；1个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 btf_name_valid_identifier source-patch producer终局 | 3044 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；1个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 bpf_jit_supports_callx source-patch producer终局 | 3045 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（5161558375） | rc1、0entry；1个forward zero-fuzz hunk失败，projection/new源文件缺失，C frontend未到达；无新guest/tier/功能结果 |
| case 5 BTF-name function-definition输入准备 | host / 3050、3051请求 | `experiments/case5-verified-view/tstamp/analysis.md`（e9180cba01、058e3a21b5、0df617971c） | 两冻结function bodies20/42行、两处条件替换/四行sanitizing loop；2次CLI dry-run rc0，既有producer route/recipes/ABI；此阶段无guest或实际tier；focused runner3assertions仅准备，未覆盖symbol sanitization |
| case 5 btf_name_valid_identifier definition package | 3050 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3359d2894f） | rc0、1bound entry/package；仅host产物，guest/tier/功能结果未测；旧3044 rc1/0entry保留 |
| case 5 bpf_prog_ksym_set_name definition package | 3051 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3359d2894f） | rc0、1bound entry/package；仅host产物，guest/tier/功能结果未测；旧3043 rc1/0entry保留 |
| case 5 BTF userspace binary构建 | 3057 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3c23e82e3f） | build/ELF rc0/0、16,280B；focused3assertions，symbol sanitization未测；host构建不证明guest admission |
| case 5 BTF retained-view与两application请求 | host / 3058、3059请求 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3c23e82e3f） | 两entry追加为1,370requested rows、原1,368不变；core text_target=false/identifier true；两host dry-runs0、28GiB available、各请求4096MiB，实际tier/发布待guest；原view请求数不是verified数 |
| case 5 BTF outside单臂 | 3058 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（d78c71d198） | runner0/program1、2pass1fail、无发布；nginx8472.82rps/p9925.20ms、peer8713.63/25.96、PG541.159503TPS/p99144.561ms，HTTPerrors0；load1max4.33/vCPUwait26128.227794ms/31.166067385s/28samples；inside3059 pending，非完成新pair |
| case 5 BTF inside与外部程序比较 | 3059（对3058） | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（66e795c644） | runner0/program0、3pass0fail，对outside program1/2pass1fail；identifier BTF74650实际trusted/verified_error−13、load/binding0、发布恢复；symbol-name trusted/−13/BTF0/无text发布且未测；view1368verified2trusted0native、1335发布恢复/errors0/refused0/pipeline0；nginx9750.07/p999.52、peer12439.43/8.33、PG711.251776/p9996.581，HTTPerrors0；load1max3.76/wait17.949190ms/30.562891787s/28samples，完整表4pairs/3differences含2verified+1trusted改变体 |
| case 5 namespace definition host输入与请求 | host / 3061、3062请求 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（09643acd58、3fec7fe050） | alloc_mnt_ns/setup_net定义34/33行、两CLI dry-run0；available28GiB/每请求4GiB reference；冻结Landlock未启用，上游assertions依赖denial audit/trace，无新guest/tier/发布结论 |
| case 5 alloc_mnt_ns definition package | 3061 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3fec7fe050） | rc0/1bound entry/package；原3039 rc1/0entry保留；host编译绑定，runtime tier/发布/上游Landlock程序未测 |
| case 5 setup_net definition package | 3062 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3fec7fe050） | rc0/1bound entry/package；原3040 rc1/0entry保留；host编译绑定，runtime tier/发布/上游Landlock程序未测 |
| case 5 余下functional batch源码归因 | host / source inspection | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（3fec7fe050） | 实际改变体__dev_forward_skb2，____dev_forward_skb为未改callee；冻结callx已有false定义/opcode，bpf.h timed_may_goto occurrences0/缺新save-restore；不是guest结果，原3041/3042/3045各rc1/0entry均保留，现有4pairs/3differences不变 |
| case 5 完整upstream mntns_unbindable程序准备 | host（build/两guest待返回） | `experiments/case5-verified-view/mount/analysis.md`、`upstream-tests.csv`（02b166e34b） | 1205selftest-change commits/288retained patches的lexical scan=111sections/101commits；完整upstream程序227行/6assertions，复用2957 clone_mnt和1368-row view、无component/image重建；表19→20行，runtime仍4pairs/3different，非早期three-command replay |
| case 5 upstream mntns_unbindable userspace构建 | 3064 | `experiments/case5-verified-view/mount/analysis.md`、`upstream-tests.csv`（ceb7fc17a6） | build0/ELF0、40864B；trial1796059190813313860；没有新component/kernel/image构建，runtime/tier未由host产物推定 |
| case 5 upstream mntns_unbindable两application host预检 | host | `experiments/case5-verified-view/mount/analysis.md`、`upstream-tests.csv`（ceb7fc17a6） | 两host dry-runs syntax/package resolution均通过；inside复用view-clone-mnt-imports、outside无发布；20行表仍4measured/3different，新程序guest待回执 |
| case 5 upstream mntns_unbindable两guest请求 | 3065outside/3066inside（pending） | `experiments/case5-verified-view/mount/analysis.md`、`upstream-tests.csv`（5f71c55344） | VIEW各4096MiB、available28GiB，trial1796059254985960379/1796059256022035457，复用组件/服务；guest output/tier/发布/服务指标待回执，非新完成pair |
| case 5 selftest message-reference与changed-body归因 | host / source inspection | `experiments/case5-verified-view/mount/analysis.md`（5f71c55344） | 1205selftest commits中6links，4body变化均非retained published bodies、2配置关系；另2packetdrill文件为删除；新增measured pairs0，source-file overlap不等于body执行 |
| case 5 upstream mntns_unbindable outside | 3065 | `experiments/case5-verified-view/mount/analysis.md`、`upstream-tests.csv`（dacb011658） | 4vCPU4096MiBKVM、runner0/program1、1pass5fail/0skip0error、无发布；nginx7030.88/p9948.33、peer7369.33/48.37、PG348.945644/p99258.885，HTTPerrors/完整性rc均0；load1max4.14/wait34140.583503ms/31.643160824s/29samples；inside3066 pending，非完成新pair |
| case 5 upstream mntns_unbindable inside | 3066（对3065） | `experiments/case5-verified-view/mount/analysis.md`、`upstream-tests.csv`（323f2ec422） | runner0/program0/6pass0fail0skip0error，outside1pass5fail；clone_mnt实际verified/verified-load-binding errors0/BTF76511；view1368verified0trusted0native/1334pubrestore/errors0/refused0/pipeline0；nginx10172.57/p999.39、peer12292.61/8.49、PG800.280003/p9981.674；host3.44/wait29.385010ms/30.562207586s/28samples，完整性/HTTPerrors/dmesg异常headers0；20行表5pairs/4different=3verified程序但2unique改变函数+1trusted程序 |
| case 5 六个源码版本的 host CLI 准备 | 2989/2990/2991/2992/2993/2994 | `experiments/case5-verified-view/tstamp/analysis.md`、`upstream-tests.csv`（32314d8456） | 六项 host dry-run 通过；6版本/7 requested entry bodies，2991两个根；24 GiB available、每请求4 GiB reference；该阶段 heavy queue receipts/prepare rc/entries 均待返回；随后回执另逐项列出；guest差异仍2/2 |
| case 5 __detach_mounts host准备回执 | 2989 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（bbdc3d2cd7） | rc0、1entry；bound package present；无新增guest/tier/test结论 |
| case 5 step_into_slowpath host准备回执 | 2990 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（bbdc3d2cd7） | rc0、1entry；bound package present；无新增guest/tier/test结论 |
| case 5 __legitimize_mnt+mntput_no_expire host准备回执 | 2991 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（bbdc3d2cd7） | rc1、0entry；20 frontend errors；冻结mnt_pcp缺mnt_gets/mnt_puts；无新增guest/tier/test结论 |
| case 5 __detach_mounts host准备回执 | 2992 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（bbdc3d2cd7） | rc1、0entry；projection/new/namespace.c缺失，FileNotFoundError在compiler前；无新增guest/tier/test结论 |
| case 5 ovl_create_real host准备回执 | 2993 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（bbdc3d2cd7） | rc0、1entry；bound package present；无新增guest/tier/test结论 |
| case 5 ovl_permission host准备回执 | 2994 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（bbdc3d2cd7） | rc0、1entry；bound package present；无新增guest/tier/test结论 |
| case 5 upstream idmapped_mounts 构建 | 3003 | `experiments/case5-verified-view/tstamp/analysis.md`（b2fd705959） | build/ELF rc0/0、未修改上游程序58,944B；两臂host prepare通过 |
| case 5 idmapped_mounts 视图外 | 3005 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（b2fd705959） | runner0、programrc1、TAP0pass/6fail；nginx7,811.73/p9928.55ms、peer8,107.64/29.60、PG379.441766TPS/178.982ms；load1max5.39、queue32,527.828389ms/31.071777996s/28samples；HTTP errors0 |
| case 5 idmapped_mounts permission 修正体视图内 | 3006 | `experiments/case5-verified-view/upstream-tests.csv`、`tstamp/analysis.md`（b2fd705959） | runner0、programrc1、TAP0pass/6fail；实际ovl_permission verified_error0、view1,368verified/0trusted/0native、1,334发布恢复/errors0；nginx7,363.65/p99126.32ms、peer9,097.24/88.19、PG483.819885TPS/233.858ms；load1max16.04、queue21,024.244337ms/30.614568459s/26samples；同为idmap阶段失败 |
| case 5 发布源码索引与 presence 探针范围 | 无 guest（host dry-run） | `experiments/case5-verified-view/tstamp/analysis.md`（541f3dec16、04e1e17e65、4a8625f3e5） | 历史 26 路径索引 401 commits、63 条匹配 published names；1,368 个 verified names 来自 315 源文件，host dry-run functions 1,368/source_files 315、guest/build false，单路径 override 1；presence 取至少 24 字符、每文件/侧至多 4 行，22/63 漏取新增行；43 absent/17 partial/2 deletion-only/1 base-absent 为样本标签，新增 guest 0，扩展索引的 runtime 差异未测 ；upstream-tests.csv初版9 条记录，2 对 changed-component 完成且均不同，inside 均 1,368 verified / 0 trusted |
| case 5 timestamp 视图外 | 2368 | `experiments/case5-verified-view/tstamp/analysis.md`、`arms.csv`（8412396e79、45ea027319） | max_nsec/min_nsec 0/0，RESULT=cleared、rc 1；nginx 10,573.31 req/s、PG 743.380384 TPS；独立启动的绝对观测 |
| case 5 timestamp 修好体视图内 | 2369 | `experiments/case5-verified-view/tstamp/analysis.md`、`body-compare.csv`（8412396e79、45ea027319） | max_nsec/min_nsec 123456789/123456789，RESULT=kept、rc 0；1,368 verified / 0 trusted、1,334 发布恢复、错误 0；组件 264 B（与冻结体 106 B 不同）；nginx 9,661.85 req/s、PG 776.244244 TPS |
| case 5 timestamp 冻结体视图内 | 2423（与 11-23 virtio job 同号） | `experiments/case5-verified-view/tstamp/analysis.md`、`body-compare.csv`（45ea027319、2ccebedf47） | max_nsec/min_nsec 0/0，RESULT=cleared、rc 1；与 2369 同一视图与 publication receipt，只换函数文本；冻结组件与已发布原对象同为 280 B 且字节相同；三臂完整性 rc 全 0 |
| case 5 7.1.8 后文件位置回归 | 2306/2307 | `post718-20261128/analysis.md`（bc5b2614b7）、`outside-2306/analysis.md`（c33c24bf2a） | 同一上游 selftest 在冻结 AOT 镜像上视图外/内各一次，**两处都 FAIL**：shared_write 98,836 / 116,828 B、shared_read 165,200 / 205,348 B（期望 262,144 B） |
| case 5 视图内函数清单 | 1622 | `view-selection-20261128/analysis.md`（a3c5358a9b） | `publication-1622.csv` 把 1,368 个 verified 与保留定义连接：1,334 已发布绑定、34 未绑定；overlayfs 覆盖 `ovl_permission`、`ovl_lookup_single`、`ovl_copy_xattr` |
| case 5 视图外臂与视图内 OOM | 1463/1464、1459 | cbb9a088a6、ddecdcdb79 | 视图外臂 1463/1464 完成；视图内 1459 OOM |
| case 1 mixed normal-close host准备与请求 | host / 3088、3089 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`（93b8f07caa、73763908cd） | 两manifest各1verified/1trusted request；runner4insert/1delete，host checks0、671/675files齐全；VIEW各2GiB/available26GiB。3085独立review6metrics/2pub/6old3056rows一致、warm0/NaN保留；mixed review0blockers，无新control/五对序列 |
| case 1 Apache mixed normal-close service | 3088 | `experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md`、`results.csv`（74d67cdda4） | worker0/30s；55699.48req/s/p9914.91ms，peer11527.73/31.54；实际1verified1trusted、pubrestore2/2/errors0；1675619requests/1675648hits（+29）/7208637696B；drain1.034154957s/PIDs0/sockets0，host7.3/wait57432.698796ms/final missing0；单candidate不算新ratio |
| case 1 Memcached mixed normal-close service | 3089 | `experiments/usecases/uc1-specialized/memcached-tcp-20261130/analysis.md`、`results.csv`（74d67cdda4） | worker0/30s；64157.31GET/s/p999.343ms，peer12263.48/31.60；实际1verified1trusted、pubrestore2/2/errors0；1924725requests=hits/542772450B；drain0.078809680s/PIDs0/sockets0，host7.3/wait53478.906724ms/final missing4；单candidate不算新ratio |
| Native2470 callback object identity | 2509 | `experiments/final-real-applications/component-within-boot-20261123/ext4-native-2509/analysis.md`、`results.csv`（a740570132） | 11segments/10updates、842trusted0verified、entries800/800 ops36/36 errors0；8000keys/0mismatch、44builds/0errors；1819boundary joins=triples，100post-loader inodejoined/58object-write/0PID-write；42write来源unknown，probeerrors0/2；lastend841.054573s/free-entry911.030919s（69.976346s），非physical reclamation |
| callback2509 host reader | 2510 | `experiments/final-real-applications/component-within-boot-20261123/ext4-native-2509/native-post-loader-callbacks.csv`、`raw-queue-records.csv`（a740570132） | reader0/missing requested attachments0、每CSV<1MB；DATA重数100inode-match/10inodes×10、58/42object-write matches、0PID-write；旧2507的1830/100/1/99归因unknown保留，不混入此boot |

### 9.5 其它真实负载

| 运行 | 作业 | 记录与提交 | 数字 |
|---|---|---|---|
| W2 workspace 生命周期 | 2208 | `experiments/usecases/namei-policy-20261124/agent-workspace/analysis.md`（8e8b6431d1） | 十轮 20 臂全部 rc 0、失败观察 0；1,400 case 行含 20 summary、240,000 原样本；十个 eBPFOS 臂 trusted 2 / verified 0、发布恢复 2/2、错误 0；OverlayFS 的 BPF 项 N/A |
| W2 workspace libbpf 构建 | 2211 | `experiments/usecases/namei-policy-20261124/agent-workspace/analysis.md`（8e8b6431d1） | 五对差 +10.003348127 / −10.346316036 / +10.579012439 / −6.068234969 / +5.768835522 s，中位 **+5.768835522 s**；每对首臂均较慢；十 build/ELF/视图校验 0；五次 trusted 2、发布恢复 2/2、错误 0；load1 3.71–5.71 |
| W3 Bazel action sandbox | 2228 | `experiments/usecases/build-action-20261128/analysis.md`（14f169a4f8） | 十对 20 臂、180 样本 / 360 actions；2,048 输入的中位配对差 **+395.4216465 ms（+10.4500506%）**；十次 trusted 2、发布恢复 2/2、错误 0；十个 4,096-entry 容量探针均回收至 0 |
| libbpf 编译（stat 配对） | 1527 | `experiments/usecases/uc2-agent-self-change/will-agent-20261124/analysis.md:568-572`（c7281a8e80） | 28.537634144 s → 29.655555685 s（+1.117921541 s、+3.917358865%）；候选实际加载 verified 1 / trusted 0 |
| 块完成路径收尾 | 1992/1993/2003 | `block-index-20261127/analysis.md`（c1a20a8413） | 三条限制具名关闭（IRQ 走全局 `init_mm`、缺 `blk_mq_ops.complete` 对象 resolver/install、`CONFIG_IO_URING` 未启用）；guest oracle 4096 查询 0 值错；未产生候选 |
| 释放引导回归 | 2151 | `callback-release-20261124/analysis.md`（d572e419ea） | 11 段 / 10 次迁移全完成、返回 0；trusted 842；入口发布恢复 **800/800**、操作 36/36、错误 0；8,000 键 0 不符 |
| 修正释放组件 2294 与 2295 复用 | 2294、2295 | `release-2294/analysis.md`（8c8199e2aa） | 2294 产出一个 trusted `entry_alloc` 根、两私有回调、helper 的 Native 地址重定位为 0；2295 用原 2470 包跑原协议 11 段 / 10 迁移 / 30 s |
| 2472 释放修复 | 2472（读 2295） | `release-2295/analysis.md`（8c8199e2aa） | 11 段 / 10 次迁移发布恢复 800/800 + 36/36；11 个工作地址 114 组加载器之后三元组全完整、0 不匹配（1,025/3,075 捕获、0 未匹配） |
| 上游更新流清单（v7.1.8→v7.2-rc1） | 无 guest | `update-stream-20261124/analysis.md`（73c50b33a3） | ext4 27 条提交（24 普通 + 3 merge）、其中 **14 个运行时候选**（4 个与前一版字节相同、11 个真正上线）；virtio-net 2 条普通提交 |

### 9.6 verifier 研究

| 运行 | 作业 | 记录与提交 | 数字 |
|---|---|---|---|
| 历史whole-image open-boundary census | wk-open-image-20261017T055349Z | `experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/analysis.md`、`counts.csv`、`reported-setup.config.json`（b936aa6eb8、cd6451efb2） | total/completed20965/20965、pending0，compiled11094/own-body admitted4362/complete-load admitted4294、entries executed0；4vCPU4096MiB/compiler d3897b148618d797a1f1fd06f23584cb01192fb6，checked Native imports；不测closed image/执行/每call代价，新增索引无新运行 |
| 历史whole-image open-boundary census | wk-open-image-20261018T032107Z | `experiments/wk-whole-kernel/open-image/wk-open-image-20261018T032107Z/analysis.md`、`counts.csv`、`reported-setup.config.json`（b936aa6eb8、cd6451efb2） | total/completed20965/20965、pending0，compiled11187/own-body admitted4573/complete-load admitted4494、entries executed0；4vCPU4096MiB/compiler e98bb0237fc343adeb66ee1a3af148ac85b7f790，checked Native imports；不测closed image/执行/每call代价，新增索引无新运行 |
| 历史whole-image open-boundary census | wk-open-image-20261018T152115Z | `experiments/wk-whole-kernel/open-image/wk-open-image-20261018T152115Z/analysis.md`、`counts.csv`、`reported-setup.config.json`（b936aa6eb8、cd6451efb2） | total/completed20965/20965、pending0，compiled11247/own-body admitted4672/complete-load admitted4594、entries executed0；4vCPU4096MiB/compiler 95c4f4e871d4d367fbe94ce23d12458c02292843，checked Native imports；不测closed image/执行/每call代价，新增索引无新运行 |
| 历史context-transfer readmission | wk-context-readmission-20261018T230626Z | `experiments/wk-whole-kernel/context-readmission/wk-context-readmission-20261018T230626Z/analysis.md`、`counts.csv`、`reported-setup.config.json`（b936aa6eb8、cd6451efb2） | selected46、host-context22/storage24、compiled22/own-body12/complete objects11/own-positive helper refused1；successful KVM1/QEMU attempts2/pre-guest source failure1；new links/witnesses/closure0，entry-context阻止发布执行；4vCPU4096MiB/LLVM18.1.3/BPFv4/plugins95c4，历史设置/retired raw与当前冻结镜像分开 |
| 历史isolated-entry final entry verdicts | rt-live preflight04（原标签） | `experiments/rt-live/data/analysis.md`、`counts.csv`、`reported-parent.config.json`（fdfdbcfadf、b547e0953c） | 4vCPU1024MiB；all selected232/entry_verified20/published19/unexercised5/activation_refused1，scheduler142/4/4/0/0，busybox100/18/18/4/0；scopes重叠不求和，原configured no-op/unexercised保留，非新load或当前image普查 |
| 历史isolated-entry both-version执行与whole-call observations | rt-live paired05（原标签） | `experiments/rt-live/data/analysis.md`、`counts.csv`、`costs.csv`、`cost-distribution.csv`（fdfdbcfadf、b547e0953c） | all running/bothversions14/14、differential_failed0；scheduler4/4/0、busybox14/14/0，scopes重叠；14whole-call median deltas中位229.5ns/min−51/max1479，完整14函数样本数/median/p99见上表；逐个resident/separate-run traces含观测开销，不赋joint-kernel/source-equivalence或独立因果性能结论 |
| headline normal-verifier保留input map准备 | host / input plan | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`、`normal-verifier-requests.json`（0209f4b827） | 8package maps/11root identities，请求verified、join原objects不重编译；只normal load，无trusted retry/publication/JIT export/service；与§十census及原trusted服务分开 |
| headline11roots初次normal diagnostic | 3084 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`、`normal-verifier-results.csv`（da21d1764e） | worker1/6.928129s；1verified6rejected4load_infrastructure，15条历史表保留各errno/first diagnostic；TTWU2insns0stack/221µs；4条HTTP-Mem−22日志空非refusal；retainedexporter3895360B/mtime11-29T15:15、实际workers1非已parallel加载 |
| HTTP/Mem normal diagnostic bpffs setup诊断 | host / named setup correction | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`（933e8891df） | uc1_http_sock/zero auto-pin因非bpffs返回−22；4ELFs93760/36840/59144/36840B正常。共享exporter加1行mount bpffs，未改program/verifier/image；仅4条retry/HTTP-Mem分guest，旧3084记录保留 |
| HTTP两roots normal retry | 3086 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`、`normal-verifier-results.csv`（4481c10fe6） | worker0；inet_accept rejected−13/insn5/R1 untrusted_ptr_or_null，tcp_close verified0；非两root都通过或新HTTP性能结果，先前两load_infrastructure保留 |
| Memcached两roots normal retry | 3087 | `experiments/perf/realtime/scheduler-scopes-20261130/analysis.md`、`normal-verifier-results.csv`（4481c10fe6） | worker0；inet_accept rejected−13/insn5/R1 untrusted_ptr_or_null，tcp_close verified0；全15记录3verified8rejected4历史infra，11identities latest3verified8rejected0unresolved；没有新Memcached服务结果 |
| 103 对真实修复的分组重核 | 无 guest | `defect-pairs-20261128/analysis.md`（11398c714f） | 103 对里两端都拒 **26**、两端都过 **11**、0 个"拒→过"，其余 66 对至少一侧未定（基础设施/基础设施 28、无记录 22、不完整 5、拒/基础设施 9、基础设施/拒 1、不完整/拒 1） |
| 103 对七次重放（132 版本槽） | 2455/2469/2470/2471/2488/2659–2660/2749/2796/2799 | `component-frontend-evidence-20261129/verdict-summary.json`、`pair-verdicts.csv`（0eeb7bb40c） | 132 个版本槽：87 拒 / 13 verified / 26 输入缺失 / 5 加载基础设施 / 1 不完整；pair 级 69 双拒 / 17 双验 / 1 拒→验 / 16 未定，fully_decided 85、verdict_pairs 87、changed_hunk_pairs 1 |
| 上游内存安全修复 40 对 | MS031 等 | `memory-safety-fixes-20261127/analysis.md`（292a673a6e） | 80 个半边：普通拒绝 66 / 普通通过 9 / 符号解析失败 2 / 生产失败 3；成对双拒 32、双过 4、**旧拒新过 1**、双基础设施失败 1、生产不完整 2 |
| 最终普查 | 1942/1972 | `final-isolation-20261122`（751766b3f0） | 206 个版本位中 22 verified、63 拒绝、66 基础设施错误、11 不完整、44 无保留对象；有保留输入的 162 |
| 静态份额（视图选择） | 无 guest | `view-selection-20261128`（a3c5358a9b） | 路径上 2,218 个定义中 **1,368 verified（61.7%）** |
| 执行计数（按负载） | 无 guest（QMP 停 vCPU 采样） | `retirement-20261125.md` §4（b6d4eaf4eb） | nginx 10 轮 13,048 样本 / 495 定义、Redis 14,640 / 254、PostgreSQL 14,640 / 200、ROS 2 单臂 744 / 24；并集 614（加 ROS 2 pollwake 615）；与 2303 的 996 起址并集 **1,286 个不同入口**，其中 1,165 个属于镜像 31,692 个定义；占 31,691 个从启动运行定义的 3.68% |

## 十、最终配置的 verifier 拒绝类别（DATA，2026-11-30，reviewer item 4）

四表对应 `draft/numbers.tex` 已引用的最终配置普查，按各自镜像/内核分别报告。01/02 的配置为 7538567c23，03/04 为 c6426300d8。每个已分类拒绝定义计一次；类别沿用原 histogram，完整逐定义 `cause` 交给现有 `tools.eval.whole_image.verifier_diagnostics.classify`（2f4a62650d），四表计数与原发布 CSV 全部相同。表中 R 是普通 verifier 的已分类拒绝数，N 是该普查全部定义数；百分比保留三位小数，四舍五入后的逐类比例和可能偏离 100%。unknown 保留在 N 内，单独报告。

本轮读取的是 Git 保留的逐定义普查诊断与编号分片；配置记载的原 raw census 目录当前不在这些路径上，未声称重新读取这些缺失目录或重新运行 verifier。verification 阶段 CSV 的 `tier=trusted` 在此表示已记录普通 verifier 拒绝；运行镜像的 trusted placement 数采用 aot-boot 的独立记录。本文不改变六个测量定义，也不修改论文正文。
### 10.1 01-minimal

普查配置内核 `7538567c23`；job **1931**，发布提交 `09526e091c`。原 census 路径 `/workspaces/store/trees/edit-loop-native/raw/verified-census-01-minimal-restored-20261121`。本轮从 [experiments/measure/rungs/01-minimal/2026-11-19/stages/verification.csv](../../experiments/measure/rungs/01-minimal/2026-11-19/stages/verification.csv) 及其编号分片读取全部定义，并与 [experiments/measure/rungs/01-minimal/2026-11-19/refusal-histogram.csv](../../experiments/measure/rungs/01-minimal/2026-11-19/refusal-histogram.csv) 核对。

全部定义 **N=22,217**；verified **15,540（69.946%）**；已分类拒绝 **R=4,776（21.497%）**；unknown **1,901（8.557%）**。unknown 的记录文字分别为 signal 9 worker-ended **1,297**、60 s budget **169**、其余未成判定 **435**；这些记录保持 unknown，signal 9 的原因未由该字段确立。

| 原分类 / 中文说明 | 定义数 | 占 R | 占 N | 最常见原诊断 |
|---|---:|---:|---:|---|
| `pointer_provenance` / 指针来源/类型 | 1,814 | 37.982% | 8.165% | `math between percpu_ptr_ pointer and register with unbounded min value is not allowed` |
| `memory_bounds` / 内存范围 | 859 | 17.986% | 3.866% | `invalid access to memory, mem_size=1 off=1 size=1` |
| `offset_bounds` / 指针偏移范围 | 795 | 16.646% | 3.578% | `value -17179869184 makes rdonly_mem pointer be out of bounds` |
| `other` / 其他已分类诊断 | 740 | 15.494% | 3.331% | `program of this type cannot use helper bpf_unspec#0` |
| `program_context` / 程序上下文 | 213 | 4.460% | 0.959% | `program must be sleepable to call sleepable kfunc _copy_from_user` |
| `call_structure` / 调用结构 | 105 | 2.198% | 0.473% | `recursive call from __btf_int_word_field() to __btf_int_word_field()` |
| `ownership` / 引用/所有权 | 79 | 1.654% | 0.356% | `R1 must be referenced or trusted` |
| `btf_prototype` / BTF 函数原型 | 55 | 1.152% | 0.248% | `arg#0 has unsupported set of tags` |
| `stack` / 栈访问/寄存器保存 | 52 | 1.089% | 0.234% | `cannot spill pointers to stack into stack frame of the caller` |
| `pointer_member_access` / 指针成员访问 | 31 | 0.649% | 0.140% | `cannot access ptr member next with moff 0 in struct list_head with off 0 size 4` |
| `memory_alignment` / 内存对齐 | 15 | 0.314% | 0.068% | `misaligned access off (0x0; 0xffffffffffffffff)+0 size 8` |
| `loop_bound` / 循环界限 | 10 | 0.209% | 0.045% | `infinite loop detected at insn 55` |
| `scalar_argument` / 标量参数 | 4 | 0.084% | 0.018% | `R2 is not a scalar` |
| `return_abi` / 返回 ABI | 2 | 0.042% | 0.009% | `Global function format_decode() return value not void or scalar. Only those are supported.` |
| `memory_write_authority` / 写权限 | 1 | 0.021% | 0.005% | `R1 cannot write into rdonly_untrusted_mem` |
| `register_initialization` / 寄存器初始化 | 1 | 0.021% | 0.005% | `R2 !read_ok` |
| 已分类拒绝合计 | 4,776 | 100.000% | 21.497% | 16 类，按定义计数 |

### 10.2 02-network

普查配置内核 `7538567c23`；job **原记录未列 job，按 census 路径定位**，发布提交 `c5ce1c973e`。原 census 路径 `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261119T213344Z`。本轮从 [experiments/measure/rungs/02-network/2026-11-19/stages/verification.csv](../../experiments/measure/rungs/02-network/2026-11-19/stages/verification.csv) 及其编号分片读取全部定义，并与 [experiments/measure/rungs/02-network/2026-11-19/refusal-histogram.csv](../../experiments/measure/rungs/02-network/2026-11-19/refusal-histogram.csv) 核对。

全部定义 **N=26,867**；verified **18,794（69.952%）**；已分类拒绝 **R=6,097（22.693%）**；unknown **1,976（7.355%）**。unknown 的记录文字分别为 signal 9 worker-ended **1,534**、60 s budget **223**、其余未成判定 **219**；这些记录保持 unknown，signal 9 的原因未由该字段确立。

| 原分类 / 中文说明 | 定义数 | 占 R | 占 N | 最常见原诊断 |
|---|---:|---:|---:|---|
| `pointer_provenance` / 指针来源/类型 | 2,440 | 40.020% | 9.082% | `math between percpu_ptr_ pointer and register with unbounded min value is not allowed` |
| `memory_bounds` / 内存范围 | 1,085 | 17.796% | 4.038% | `invalid access to memory, mem_size=1 off=1 size=1` |
| `offset_bounds` / 指针偏移范围 | 966 | 15.844% | 3.595% | `value -17179869184 makes rdonly_mem pointer be out of bounds` |
| `other` / 其他已分类诊断 | 834 | 13.679% | 3.104% | `program of this type cannot use helper bpf_unspec#0` |
| `program_context` / 程序上下文 | 286 | 4.691% | 1.065% | `program must be sleepable to call sleepable kfunc _copy_from_user` |
| `call_structure` / 调用结构 | 194 | 3.182% | 0.722% | `recursive call from __nla_validate_parse() to __nla_validate_parse()` |
| `ownership` / 引用/所有权 | 80 | 1.312% | 0.298% | `R1 must be referenced or trusted` |
| `stack` / 栈访问/寄存器保存 | 78 | 1.279% | 0.290% | `cannot spill pointers to stack into stack frame of the caller` |
| `btf_prototype` / BTF 函数原型 | 57 | 0.935% | 0.212% | `arg#0 has unsupported set of tags` |
| `pointer_member_access` / 指针成员访问 | 35 | 0.574% | 0.130% | `cannot access ptr member next with moff 0 in struct list_head with off 0 size 4` |
| `memory_alignment` / 内存对齐 | 21 | 0.344% | 0.078% | `misaligned access off (0x0; 0xffffffffffffffff)+0 size 8` |
| `loop_bound` / 循环界限 | 13 | 0.213% | 0.048% | `infinite loop detected at insn 55` |
| `scalar_argument` / 标量参数 | 4 | 0.066% | 0.015% | `R2 is not a scalar` |
| `return_abi` / 返回 ABI | 2 | 0.033% | 0.007% | `Global function format_decode() return value not void or scalar. Only those are supported.` |
| `memory_write_authority` / 写权限 | 1 | 0.016% | 0.004% | `R1 cannot write into rdonly_untrusted_mem` |
| `register_initialization` / 寄存器初始化 | 1 | 0.016% | 0.004% | `R2 !read_ok` |
| 已分类拒绝合计 | 6,097 | 100.000% | 22.693% | 16 类，按定义计数 |

### 10.3 03-filesystems

普查配置内核 `c6426300d8`；job **1899**，发布提交 `034352e007`。原 census 路径 `/workspaces/store/trees/edit-loop-native/raw/verified-census-03-filesystems-20261121T2141Z`。本轮从 [experiments/measure/rungs/03-filesystems/2026-11-21/stages/verification.csv](../../experiments/measure/rungs/03-filesystems/2026-11-21/stages/verification.csv) 及其编号分片读取全部定义，并与 [experiments/measure/rungs/03-filesystems/2026-11-21/refusal-histogram.csv](../../experiments/measure/rungs/03-filesystems/2026-11-21/refusal-histogram.csv) 核对。

全部定义 **N=30,738**；verified **20,539（66.820%）**；已分类拒绝 **R=7,722（25.122%）**；unknown **2,477（8.058%）**。unknown 的记录文字分别为 signal 9 worker-ended **1,992**、60 s budget **337**、其余未成判定 **148**；这些记录保持 unknown，signal 9 的原因未由该字段确立。

| 原分类 / 中文说明 | 定义数 | 占 R | 占 N | 最常见原诊断 |
|---|---:|---:|---:|---|
| `pointer_provenance` / 指针来源/类型 | 3,278 | 42.450% | 10.664% | `math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed` |
| `offset_bounds` / 指针偏移范围 | 1,375 | 17.806% | 4.473% | `value -17179869184 makes rdonly_mem pointer be out of bounds` |
| `memory_bounds` / 内存范围 | 1,331 | 17.236% | 4.330% | `invalid access to memory, mem_size=1 off=1 size=1` |
| `other` / 其他已分类诊断 | 910 | 11.785% | 2.961% | `program of this type cannot use helper bpf_unspec#0` |
| `program_context` / 程序上下文 | 324 | 4.196% | 1.054% | `program must be sleepable to call sleepable kfunc _copy_from_user` |
| `call_structure` / 调用结构 | 202 | 2.616% | 0.657% | `recursive call from __nla_validate_parse() to __nla_validate_parse()` |
| `stack` / 栈访问/寄存器保存 | 92 | 1.191% | 0.299% | `invalid size of register spill` |
| `ownership` / 引用/所有权 | 74 | 0.958% | 0.241% | `R1 must be referenced or trusted` |
| `btf_prototype` / BTF 函数原型 | 66 | 0.855% | 0.215% | `arg#0 has unsupported set of tags` |
| `memory_alignment` / 内存对齐 | 25 | 0.324% | 0.081% | `misaligned access off (0x0; 0xffffffffffffffff)+0 size 4` |
| `pointer_member_access` / 指针成员访问 | 21 | 0.272% | 0.068% | `cannot access ptr member next with moff 0 in struct list_head with off 0 size 4` |
| `loop_bound` / 循环界限 | 14 | 0.181% | 0.046% | `infinite loop detected at insn 55` |
| `register_initialization` / 寄存器初始化 | 4 | 0.052% | 0.013% | `R4 !read_ok` |
| `scalar_argument` / 标量参数 | 3 | 0.039% | 0.010% | `R2 is not a scalar` |
| `return_abi` / 返回 ABI | 2 | 0.026% | 0.007% | `Global function format_decode() return value not void or scalar. Only those are supported.` |
| `memory_write_authority` / 写权限 | 1 | 0.013% | 0.003% | `R1 cannot write into rdonly_untrusted_mem` |
| 已分类拒绝合计 | 7,722 | 100.000% | 25.122% | 16 类，按定义计数 |

### 10.4 04-isolation

普查配置内核 `c6426300d8`；job **1802**，发布提交 `3defefb2c8`。原 census 路径 `/workspaces/store/trees/edit-loop-native/raw/verified-census-04-isolation-20261120T215758Z`。本轮从 [experiments/measure/rungs/04-isolation/2026-11-20/stages/verification.csv](../../experiments/measure/rungs/04-isolation/2026-11-20/stages/verification.csv) 及其编号分片读取全部定义，并与 [experiments/measure/rungs/04-isolation/2026-11-20/refusal-histogram.csv](../../experiments/measure/rungs/04-isolation/2026-11-20/refusal-histogram.csv) 核对。

全部定义 **N=31,692**；verified **20,980（66.200%）**；已分类拒绝 **R=8,165（25.764%）**；unknown **2,547（8.037%）**。unknown 的记录文字分别为 signal 9 worker-ended **2,039**、60 s budget **354**、其余未成判定 **154**；这些记录保持 unknown，signal 9 的原因未由该字段确立。

| 原分类 / 中文说明 | 定义数 | 占 R | 占 N | 最常见原诊断 |
|---|---:|---:|---:|---|
| `pointer_provenance` / 指针来源/类型 | 3,684 | 45.119% | 11.624% | `R1 invalid mem access 'rcu_ptr_or_null_'` |
| `offset_bounds` / 指针偏移范围 | 1,367 | 16.742% | 4.313% | `value -17179869184 makes rdonly_mem pointer be out of bounds` |
| `memory_bounds` / 内存范围 | 1,358 | 16.632% | 4.285% | `invalid access to memory, mem_size=1 off=1 size=1` |
| `other` / 其他已分类诊断 | 907 | 11.108% | 2.862% | `program of this type cannot use helper bpf_unspec#0` |
| `program_context` / 程序上下文 | 342 | 4.189% | 1.079% | `program must be sleepable to call sleepable kfunc _copy_from_user` |
| `call_structure` / 调用结构 | 208 | 2.547% | 0.656% | `recursive call from __nla_validate_parse() to __nla_validate_parse()` |
| `stack` / 栈访问/寄存器保存 | 87 | 1.066% | 0.275% | `invalid size of register spill` |
| `ownership` / 引用/所有权 | 75 | 0.919% | 0.237% | `R1 must be referenced or trusted` |
| `btf_prototype` / BTF 函数原型 | 63 | 0.772% | 0.199% | `arg#0 has unsupported set of tags` |
| `memory_alignment` / 内存对齐 | 23 | 0.282% | 0.073% | `misaligned access off (0x0; 0xffffffffffffffff)+0 size 4` |
| `pointer_member_access` / 指针成员访问 | 23 | 0.282% | 0.073% | `cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4` |
| `loop_bound` / 循环界限 | 17 | 0.208% | 0.054% | `infinite loop detected at insn 55` |
| `register_initialization` / 寄存器初始化 | 5 | 0.061% | 0.016% | `R2 !read_ok` |
| `scalar_argument` / 标量参数 | 3 | 0.037% | 0.009% | `R2 is not a scalar` |
| `return_abi` / 返回 ABI | 2 | 0.024% | 0.006% | `Global function format_decode() return value not void or scalar. Only those are supported.` |
| `memory_write_authority` / 写权限 | 1 | 0.012% | 0.003% | `R1 cannot write into rdonly_untrusted_mem` |
| 已分类拒绝合计 | 8,165 | 100.000% | 25.764% | 16 类，按定义计数 |
