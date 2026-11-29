# 证据摘要：审稿人视角（2026-11-24）

读取时间 2026-11-24 23:20–23:40 UTC，读取的 origin/main 为 ddecdcdb79。只读 Git 里已发布的 analysis.md、CSV、docs/evaluation.md、docs/paper-1201/{todo.md,rq.md,draft/}。最终镜像是内核 c6426300d8（下称 c642）的 Native 和 AOT。没有运行任何作业。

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
- ext4 编译加三服务，10 对交替：
  - AOT 2397（11-23，4301a078e2）：nginx 吞吐 0.904、p99 1.392，PostgreSQL 0.964，编译 1.008；
  - Native 2396（11-23，e30fbbb2b6）：nginx 0.982，Redis SET 2.27、GET 2.57。两臂 vCPU 运行队列等待中位 347.8 s 对 49.8 s，差别来自主机争用。
- ext4 AOT 同一次启动 2471（956f7976ff）：HTTP 吞吐 0.956，PostgreSQL 0.968，PostgreSQL p99 1.036，Redis 1.02。
- 两个 cgroup 同时跑不同组合：
  - Native 2385（todo 第 1 项）：单窗口，selected/peer 3021.9/3029.6 RPS；
  - AOT 2400（scoped-aot-2400，d54572b111）：selected cgroup 13 跑上游 ext4，peer cgroup 28 跑镜像 ext4；nginx PID 101 在 ext4_file_read_iter（program 236）上有硬件命中；4000 个键 0 错。

还缺：
- ~~测出的差别全在主机争用范围内…目前没有一个"换实现带来可测差别"的结果。~~ **11-28 有两个**：virtio-net 整驱动在线换上 2235 在同一 boot 的 11 个交替窗口里把选中 HTTP p99 压低 **−0.482290 ms（−4.61%）**、吞吐抬高 **+4.36%**（KEEP，152d7924d0）；高频切换 2273/2274 的 101 段 / 100 次更新全部 rc 0，括号内最大响应间隔 10.935 / 26.446 / 51.933 ms（min/中位/max，b5d78b99c3）。两者都是 trusted 层、单 boot，且各分析写明不作因果归因之外的外推。
- "真正不同"偏弱：v7.1.8 到 v7.2-rc1 之间，ext4 路径历史里只有 27 条提交记录（24 条普通 + 3 条 merge，后者只是整编依赖的清单）、其中 **14 个运行时候选**（而这 14 个里 4 个与前一版**字节相同**、只有 11 个真正上线），virtio-net 只有 2 条普通提交（`update-stream-20261124/analysis.md` 第 23、165、400 行）。拥塞控制、调度器的整体替换没有做。case 3 的 sched/time 版本是同源 unroll4 对照，receipt 返回 -1，带 848 条 pipeline findings。
- 所有整组件运行都在 trusted 层；分层运行见第 24 项。
- 调用面不完整：ext4 有 42 个入口没有驻留绑定；virtio 的 3 个 hotplug 回调和 2 个 init 没有替换（2235 记录同样写 5 个 init/hotplug 无驻留绑定）。
- ext4 Native 的同一次启动比较 2472 在回滚后 panic，跳进 int3 填充的已释放代码。见第 8 项和 RQ4。
- ~~两组合运行（2385/2400）是不计时的功能窗口，没有"两个组合同时运行时各自表现"的数字。~~ **11-28 有了（2251，`dual-pg-2251/interpretation.md`，0b26b3fbba）**：两个 PostgreSQL 作用域同时在线，30 s 三窗、各自分别记 TPS 与 p99——第 1 窗 A（上游）541.364003 TPS / 142.917 ms、B（镜像）553.063945 / 132.297 ms。限制同记录原文：**一个作用域演示、不是五对、不构成 keep/withdraw 决定**；B 不是从 boot 起未处理（两服务在计时前都已初始化，A 的候选在未计时的全局引导期对 B 可见）；第三窗 A 只有保留行（"at least 558.164972"），A/B 的最终统计被截断。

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
- 这些份额是下界。分层的记录数是 trusted 8,165 / unknown 2,547 / verified 20,980（`measure/rungs/04-isolation/2026-11-20/analysis.md` 第 76 行）。**2,547 这个 unknown 层记录没有给出 SIGKILL 与超预算的拆分**——该记录里能查到的停因表是 **1,967 retired_init_text / 21 aot_outside_core_text / 6 runtime_hang**，另有"缺记录的诊断 10,711"。早先这行写的"2,039 个 SIGKILL、354 个超过 60 s 预算"在任何记录里都找不到来源，已改成记录里实际有的数。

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

11-26 补充（`retirement-20261125.md` §4，b6d4eaf4eb）：**最终 AOT 镜像上按负载的计数已有**——QMP `info registers -a` 停全部 vCPU 采样，nginx 10 轮 13,048 样本 / 495 个不同定义，Redis 14,640 / 254，PostgreSQL 14,640 / 200，ROS 2 单臂 744 / 24；三者并集 614，加 ROS 2 的 pollwake 共 615。与 2303 的 996 起址并集 **1,286 个不同入口，其中 1,165 个属于镜像的 31,692 个定义（3.68%）**。记录同时写明取样偏置：停 vCPU 读寄存器会把等锁方的自旋慢路径算进采样（nginx cycle 1 的 `queued_spin_lock_slowpath` 占 in-definition 样本 53.1%），所以**集合可用、频率不可用**。

还缺：LTP、kselftest 运行期间的执行计数；换组件后各组件实际执行过的函数数。phobos 时期的那批原始数据仍在 phobos-vt。

### 7. 零检查：普通调用、绑定调用、规则数的代价 —— 部分，接近缺失

已有证据：
- 静态反汇编 1961（6a5e88c459）：ext4_file_write_iter 24 个直接调用、0 个间接调用；tcp_sendmsg 3/0；系统调用经 per-task 表有一个间接调用。
- 规则数 0/1/16 的真实应用（rule-cost-20261122，59bd8d1644）：
  - Native HTTP 每秒完成数 2891.8/3250.2/3257.4；
  - AOT 2986.3/3124.2/3061.2。
  - 都是单次运行，六臂的 **vCPU 运行队列延迟全部未记录**（results.csv 留空），load1 最大 8.25–11.01；**两侧用的窗口也不一样：0 规则臂取全部 60 个基线窗口，1/16 规则臂只取稳定在线窗口（Native 12/11、AOT 12/13）**，所以 2,891.8 与 3,250.2 不是同一窗口数的两个中位；0 条规则反而最慢，记录明说"不从非零规则的更高吞吐推断更低开销"。所以这组只能证明"能携带指定规则数并跑完真实应用"，不能作逐调用代价。
- case 4 的绑定进出（56/46 µs）测的是 cgroup 移动，不是调用代价。
- 10 月的按文件命名函数代价是旧镜像上的数，todo 要求在冻结镜像上重测，尚未做。

还缺：c642 上一个可归因的测量，比较普通直接调用、经规则分派的绑定调用、规则数 1/16/更多三者的逐调用代价。摘要"zero run-time checks on ordinary calls"现在只有静态证据。

### 8. 最终镜像上的切换延迟和应用可见停顿 —— 部分

已有证据：
- M10 1812（m10-1812-timing-reclamation，2ed81a3d1a）：
  - 发布 8.74–15.86 ms，中位 13.30；
  - 卸下中位 56.4 µs；
  - 应用最大间隔中位 6.25 ms，最大 111.0 ms；无发布基线最大 3.0 ms。
- virtio 10 对（acd954a799）：
  - 发布 link-create 中位 Native 17,765 ms，AOT 52.6 ms；
  - HTTP 最大完成间隔 237.9/219.4 ms，包含冷准备时间。
- 预备策略更新的系统调用耗时：
  - virtio Native 0.033/0.036 ms，AOT 0.037/0.039 ms；
  - ext4 AOT 2471：0.045/0.059 ms。
- 第 8 项高频切换的选择调用：Native 中位 232/233 µs、最大 17.3 ms；AOT 229.5/234 µs、最大 21.5 ms。

11-28 补充（`upstream-live-20261128`，152d7924d0；吞吐结论另算：virtio 2235 KEEP、ext4 2259 WITHDRAW，但停顿是同一 boot 的独立量）：
- **ext4 整组件 2259 有停顿观测**，补上 2396/2397（11-23 十对）"没有停顿观测"的缺口：10 次更新的控制调用 wall 0.054031–0.871327 ms（本人由表中十值算中位 0.251954 ms），guest 标记 0.298466–5.487930 ms；应用侧每窗最大间隔——PG 107.054–1,115.719 ms（十值中位 291.422）、HTTP 选中 9.220–29.923 ms、peer 9.427–29.084 ms、Redis SET 9.440–128.656 ms、GET 9.323–128.554 ms（`ext4-2259/interpretation.md` 表）。
- **virtio 2235 的高频段**：100 次更新，控制 `BPF_LINK_UPDATE` 0.029231–0.511061 ms（中位 0.051081），16 个客户端逐次最大响应间隔 min 10.934954 / 中位 26.4463795 / max 51.932598 ms（`virtio-high-frequency-2273/interpretation.md`，b5d78b99c3）；整段 100 次更新后 **段尾采样**的 MemAvailable 由 1,325,404 KiB 到 1,319,584 KiB（−5,820 KiB），记录自限：它随负载波动，既不是孤立的保留代码代价、也不证明单调增长。
- 冷发布仍是"整个 loader"而非原子切换：virtio 2235 的冷发布接收括号 **141,238.470492 ms**、其间最大响应间隔 825.662420 ms；ext4 2259 的冷发布接收括号 **1,034,938.868012 ms**，网络最大完成间隔 1,263.197665 ms，记录明写"不能当原子切换"。

还缺：
- **没有任何一次"全 CPU 停顿"的独立测量**。所有数都是按客户端/服务端观测的最大间隔，或 loader 的控制操作 wall time；2273 明写它那三个括号量"都不是全 CPU 静默测量"。
- 冷发布括号的构成已说明、但没分解到单个阶段：virtio 十对记录写明 17,765.3215 ms 的 link-create 含**入口准备与 Native 栈扫描**、且其它任务在继续，所以 17.8 s **不是全 CPU 停顿**（`virtio-ten-pairs-20261123/analysis.md`，acd954a799）；ext4 2259 的 1,034,938.868012 ms 记录只说是"整个 cold loader、不是原子切换"。

### 9. 体积和运行时内存 —— 部分

已有证据：
- 最终镜像体积（final-image-footprint，2ed81a3d1a）：04 的 bzImage 从 5,006,336 B 到 6,685,696 B（1.335 倍），vmlinux 1.155 倍。早期启动可用内存少 17,152 KiB。
- 真实应用 MemTotal：Native 2,039,836 KiB，AOT 2,024,708 KiB，差 15,128 KiB。
- **启动后内存有记录（nginx-1950 / pairs.csv，22c261a3be，每镜像十臂中位，KiB）**：Native 运行前 MemAvailable 1,928,278 / Slab 6,122，运行后 1,944,076 / 7,388；AOT 运行前 1,911,230 / 6,142，运行后 1,926,620 / 7,310。（`final-image-footprint/analysis.md` 第 41 行把 04-isolation 的启动后 MemAvailable 记为 "unrecorded"、只给早期启动的 `Memory: available` 行；这组 nginx 十臂端点采样补的正是那一格。）所以"AOT 比 Native 多吃内存"在**同一负载、同一轮次**的这组数里只有 17,456 KiB（约 17.0 MiB）的 MemAvailable 差、Slab 差 78 KiB——这是共享主机上的观测，不是隔离测量。
- 组件内存：
  - ext4 842 个程序：JIT 24,425,202 B，程序 memlock 14,872,576 B，maps 6,415,880 B，holder RSS 约 15 MB（1303）；
  - virtio：JIT 2,968,980 B（1338）。
- M10 回收（`m10-1812-timing-reclamation/analysis.md` 第 30–37 行）：加载器释放引用后立刻 16/16 仍可查到；**等 3 s 再查，8/16 已 ENOENT、8/16 仍可查到**；16 个阶段里 **12 个**在更晚那次 vmalloc 读回 **24,576 B**、**4 个回 0**（就是两轮里的 `loop_add` 左右阶段，它们的 ID 在 3 s 时也都还在）；**最后匹配到的 vmalloc 面积 98,304 B（96 KiB）**。记录明说这两次读是两个观测时刻、不是精确回收延迟，"在更早那次查询仍存在、而更晚的面积读数已下降"的情况也有。
- 01/02 的体积来自 7538567c23。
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

- 04-log15（8e06b96e1e）：在 20,980 个 verified 中每十个抽一个，共 2,098 个；2,089 份完整日志，9 份 ENOSPC。
- 按程序计（含私有子程序）：A 306、B 829、C 1,529、D 1,529、E 247；370 个程序没有 A–E 记录。
- 冻结 verifier 没有 F 的记录点，F 记为 unknown。

还缺：F；全体数量（普查日志是统计级，全体 unknown）；反事实，即关掉某个选项后接受数降多少。

### 11. 并发压力：负载下高频切换，没有操作混用两个版本 —— 完成（有限观测）

第 8 项（6593519d32、54a1cc0114；`high-frequency-20261123/analysis.md` 第 133–135 行）：
- Native 切换臂：4000 次更新成功，816,749 个完整双函数操作，混用 0，peer 入口 0；其中 **288 个操作跨越一次更新**、**5,807 段 cross-update 作用域工作**；
- AOT 切换臂：4000 次更新，656,769 个操作，混用 0，跨更新 281、cross-update 作用域 5,980；
- 两臂四 CPU 的采集丢失计数**全为 0**；A/B 两个标签都出现在每个切换分母里；所有 A/B 加载实为 trusted 2 / verified 0、每标签 2 个入口发布并恢复、错误 0。
- 固定版本对照（不再切换版本的臂）：Native 1364 是 **774,870** 个到达两个函数的完整操作、AOT 1373 是 **630,265** 个且全在 version 1（`will-native-fixed-1364/analysis.md`、`will-aot-fixed-1373/analysis.md`）。**这两个数不等于上面切换臂的 816,749/656,769**，早先的版本把两者写成同一对，已改正。
- 11-28 的固定版本更新流 2324（79 个提交 / 103 个函数，同一 boot 内 81 个 30 s 窗口）：**34/79（43.04%）至少有 1 个新 text entry 被选中，32（40.51%）全部产出 text entry 被选中，31（39.24%）全部加载无失败**；不相交划分是 31 干净、1 个 text 集完整但 table-only 兄弟失败、2 个部分、26 个不可用、1 个只加载 table-only、18 个无包；44 次 trusted / 0 verified 加载、跨 35 个已 staged 版本、41 个不同目标（`continuous-20261128/analysis.md`，f79647c6ac）。
- 2317 点名的失败已进入修复队列（`named-repair-20261128/plan.md`，cd8ab7a5b0）：record01 的 `_raw_spin_lock` Source 类型对应、record04 的 `__ext4_error_inode` Native varargs、fast-commit 的 `ext4_fc_range_cachep`/`__do_trace_contention_begin` 数据/provider 导入、`dirhash` 的 `.str`。修复后用 2354（唯一具名故障 guest，1795900753666485109，11-28 23:45:48→11-29 00:18:11，reader 2355 同一 run）重跑，**结果是一次回退**：同一 12 个记录的窗口里，**至少 1 个 live text entry 只有 2/12（2317 是 11/12）、全部产出上线 0/12（2317 是 4/12）**，最终累积 text 目标 25（2317 是 4）；stages 01–16 没有选中的 text entry，只有 17/18 各选中 25/28。记录自述：这是"记录适用性回退"，逐对象加载许多兄弟成功（首 stage 90 个 load / 14 失败），但"成功不等于发布"，12 个 loader 回执全部 returncode 1；成因（缺字面符号、不支持的变参调用如 `__ext4_error_inode`，以及 `init_once.20843` 提取根缺失、buffer API 断层）尚未完全确定。应用结局照旧通过（PostgreSQL 578,429 行、8,000 键 0 不符、无 HTTP 中断），但记录明说"**produced-text 完整不等于完整补丁或 Source 前缀应用**"，且不作性能 KEEP（`named-repair-20261128/analysis.md`，b105d63eae）。所以上面的 91.67% / 43.04% 是**修复前**的数；修复后的同一窗口是 2/12、0/12。**11-29 03:10–03:22 三份 host 刷新全做完、270 个 lowered root 全 0 失败**（2400：12 条 manifest 全取；2452 六个版本的 fast_commit 各 35 root；2456 十七/十八版的 inode 97、namei 50、extents 56、fast_commit 35、hash 3、super 114、ialloc 13；2457/2458 修回 08/09/10 的 98/98/100 条 entry；2460 修回 11/13/14/16 的 114 root 与 `init_once.20843`），重组命令的 host dry-run 返回 0——**但全部是 host 产出，还没有一个 guest 装上新组件**，所以上面 2/12 的 guest 结果仍是最近一次实际执行（`named-repair-20261128/analysis.md`，08387a971c、92585f3313）。
- 观察到进行中的操作在更新后仍保持旧决定：Native 1372 的具名例子是 PID 115 在 A 入窗（56.266054 s，早于严格窗口 56.266696 s）、跨更新后 inner/outer 仍记 A（56.270213 / 56.270215 s），下一个操作记 B（56.271245 / 56.271247 / 56.271250 s）；该前缀操作留在 816,749 之外另计、检查器保留其边界 orphan 计数而不改写。记录原话："labels alone are not a per-program hardware witness"——所以 0 混用是**有限窗口内的插桩结果**，不是每个程序的硬件见证。

边界：
- 只有 filemap_splice_read 到 splice_folio_into_pipe 两个函数，trusted 层；
- 4000 次是预载策略之间的切换，不是冷加载；
- 未完成的选中工作：**Native 1372 是 96 项、AOT 1374 是 118 项**（两臂各自的计数，不是"96/118"这个分数；`high-frequency-20261123/will-native-switch-1372/analysis.md`、`will-aot-switch-1374/analysis.md`，对应完整双函数操作 816,749 / 656,769）。回调版本继承和全 CPU 停顿仍 open。

### 12. verifier 在 103 对真实修复上抓 bug 的能力 —— 结论为负（11-29 最后一次重放 84 对已成判定、19 对未定；前两次分别 80 和 45；唯一的"拒→过"不作检出证据）

- 最终普查 1942/1972（final-isolation-20261122，751766b3f0）：206 个版本位中 22 verified、63 拒绝、66 基础设施错误、11 未完成、44 无保留对象（记录同时称这 44 个为 "unrecorded slots"）；有保留输入的是 162 个槽，因一个槽可挂多个历史 TU 包，展开成 **168 个 entry 变体**（记录原文 "a slot can have multiple historical translation-unit packages"）。11 对前后都通过，没有一对"修复前拒、修复后收"（**这是 11-22 的普查结果；11-29 的重放把其中 36 对补上判定，出现 1 对反转 60 `__check_buffer_access`，见下一条**）。分析原文："not a defect-selective catch rate"。
- 位点溯源检查器（batched-review-1135，41ddf9dc73）：1 对观察到零变化，102 对 open；修复后的 84 个变体为 0 接受、1 个契约发现、83 open。
- 11-28 重核（defect-pairs-20261128，11398c714f）分两套分母：**103 对**里两端都拒 **26**、两端都过 **11**、**0 个"拒→过"**、其余 66 对至少一侧未定（基础设施/基础设施 28、无记录 22、不完整 5、**拒/基础设施 9**、基础设施/拒 1、不完整/拒 1——后三类是"一侧已拒、另一侧未定"，不是基础设施对）。**11-29 重推三次，后一次取代前一次**：`mapped-evidence-20261129`（b8105f82eb）先得 34 / 11 / 58——8 对原先记成基础设施或无记录、其实两端都已读到拒绝（如 101 `bpf_bprintf_prepare` 两端 load_error −13、61 号指令），`verdict-summary.json` 记 fully_decided 45；**`batch-evidence-20261129`（41c2b9fabd，guest 2455/2470 重放；2455 的 11 个 load 里 2 个返回 137）再判 36 对，给出 62 双拒 / 17 双过 / 1 个"拒→过" / 23 未定，fully_decided 80**，相对 mapped 没有一对失去判定（28 对 incomplete→rejected、7 对 incomplete→verified、1 对→load_infrastructure）；**`offline-evidence-20261129`（cf5f3beebd，job 2488 一次读全部七个保留 replay）再补 4 对（27 `adjust_reg_min_max_vals`、40 `do_thaw_all_callback`、41 `filesystems_freeze_callback`、42 `filesystems_thaw_callback`，都是两端 −13/−22 的拒），给出 66 双拒 / 17 双过 / 1 个"拒→过" / 19 未定、fully_decided 84、correspondence_open 36**，三次之间没有任何一对失去判定；**那 1 个"拒→过"是 60 `__check_buffer_access`（旧 −13 第 8 条指令、新 0），在 103 对内部**——两个对象哈希不同、`verifier.c` 新版给它加了 `u32 *access_end` 参数，但记录仍标 `correspondence=FILE_UNCHANGED`、`changed_hunk=0`，所以是**观察到的一次判定差**、记录不作检出证据；**19 对未定 = 输入缺失 14、基础设施 4（pair 28 两臂仍 137）、基础设施/不完整 1（pair 49；2471 的 load-007 只留 failed-load）**；27 由单对重放 2469 判成两端 −13、40/41/42 也已在第七个 replay 里读成两端拒；**206 个版本槽（=103 对 × 2）**：84 对判定 ⇒ **168 个槽判定**；19 个未定对（输入缺失 14 + 基础设施 4 + 基础设施/不完整 1）⇒ **38 个槽未定**（11-28 原记 63 拒 / 22 verified / 66 基础设施 / 44 无记录 / 11 未完成 = 121 无终局判定）。重放本身只覆盖 **132 个槽（66 对 × 2）**，其中 94 判定、38 未定——132 与 206 是两个分母。两套数不可互换（记录原文 "these denominators are not interchangeable"），第三套 **168 个 entry 变体**（52 pointer-provenance 拒、6 call-structure 拒、memory-bounds/offset-bounds/stack/other 各 2、22 接受、69 基础设施、11 不完整）也不能代槽；11-29 又按"每个未定槽为什么未定"给出成因清单：**138 个 entry 变体、分属 132 个槽**（`load-gap-counts.csv`、`load-gaps.csv`，8cd30bf7b2；两列在本表里都记，槽列合计 132）：**44 无版本记录（NO_VERSION_RECORD）、38 缺字面量（STRING_LITERAL）、17 无加载诊断（LOAD_DIAGNOSTIC_MISSING）、11 无缺口（NONE，即状态本身就是终局）、11 Native/Provider 符号（NATIVE_OR_PROVIDER_SYMBOL）、11 加载未完成（LOAD_INCOMPLETE），按槽合计 132**（按 entry 变体则是 44 / 41 / 17 / 14 / 11 / 11 = 138，两个数取自同表的 `version_slots` 与 `entry_variants` 两列），覆盖 66 个"至少一侧未定"的对；这是**成因分解，不与上面 206 槽/168 变体两套分母互换**。11-29 01:05 起为这 66 对把每个版本对到其**上游历史源码切片**（`producer-pairs.csv`，66 行，全部 `historical-source`，指向 `inputs/real-fixes/<commit>/`），loader 2415 返回 0；随后**把 132 个版本槽（66 对 × old/new）都编了一遍**（`producer-versions.csv`、记录第 49–56 行）：**104 PRODUCED、24 PRODUCER_ERROR、2 NO_EMITTED_ENTRY、2 CODEGEN_ERROR**（记录第 49–56 行，逐次在涨：90→100→104）；`NATIVE_ABSENT_GAPS` 26 个版本、`CONFIG_FROZEN` 五个配置项（`CONFIG_FUNCTION_TRACER`、`CONFIG_UPROBES`、`CONFIG_ACPI_CPPC_LIB`、`CONFIG_X86_INTEL_PSTATE`、`CONFIG_PROC_PAGE_MONITOR`）。2424/2425 修了 16 对 / 13 组的输入（各返回 0，`copy_process`、`map_kptr_match_type` 的 old/new 现为 PRODUCED），2426 只 prepare（108 条选中路径、24 条缺记录、4 条 stale package 路径），**但这几批都是 `VERIFIER_REPLAY_NOT_RUN`、`HUNK_MAP_NOT_RECORDED`**。**所以这 66 对仍无终局判定**（baf3eb50a7、2bd6b57ed3、9285600e28）。11-29 01:53 起也按 coordinator 01:50 的规则走：`host-checks.csv` 逐行写"这次相对上次改了什么"——`host-prepare-2440` vs 2433 = `SOURCE_OVERLAY_PATHS_22_PAIRS_44_VERSIONS`，既有 `--prepare-only` 返回 0、104 条目、28 条不可用，过了才提交 2441（首个实际 guest 尝试，104 条目 / 52 对，28 条缺记录保留生产者结果）；2440 vs 2425 是同样的 22 对 / 44 版本 / 19 组（4466dcfc97、9c5b6d0aaf）。40 对上游内存安全修复集是 32 双拒 / 4 双过 / 1 基础设施 / 1 拒·producer_failure / 1 双 producer_failure / 1 拒·过，其中只有 **1 对"旧拒新过"（MS010 tcp_sk_exit_batch，上游 647b81ddef）**，且记录写明缺陷位置不是那次并发 use-after-free（观察到的可空读取源于 R1 由 `trusted_ptr_list_head` 变成 `mem(sz=16)` 的入口抽象差异），所以**不构成对修复的针对性检出**（292a673a6e）。所以口径从"103 对里 0 抓到"变成"按槽位 0 个翻转，另有一对内存安全项翻转"，但仍没有一个"抓到了真实 bug 而普通验证错过"的正面计数。

还缺：任何"能抓到真实 bug"的正面数字。44 个版本位没有对象，66–69 个缺符号；**三次重放后重放的 132 个版本身份里 94 个有终局判定（81 拒 / 13 过）、38 个没有**（`version-load-gaps.csv`；`verdict-summary.json` 记 pair 级 fully_decided 84、correspondence_open 36、changed_hunk_pairs 1；batch 一次是 80、mapped 一次是 45。206 是 11-28 普查的版本位总数，与重放覆盖的 132 个不是同一个分母）。**分子仍是 1**：103 对里唯一的"拒→过"是 60 `__check_buffer_access`，而它连 hunk 对应都没建立（`FILE_UNCHANGED`、`changed_hunk=0`），所以既不能算检出，也不能算对应关系闭合。

---

## 二、五个 case study（计划里的决定性数字取自 eval.tex 各段的 "The deciding number"）

### Case 1 按进程的内核配置 —— 部分（功能完成，决定性数字不全）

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
  - 静态路径两种应用都远超对照：Redis GET +50,327.46 req/s（+144.9%，2144）、nginx 静态 GET +60,099.85 req/s（+473.2%，2159），各自按预写中位规则 KEEP；
  - 运行中切换：nginx 三段 27,437.886 / 216,307.230 / 31,922.590 req/s，Redis 28,535.866 / 19,956.482 / 28,854.650 GET/s；
  - 同 guest 双实例（`live-combinations-20261128/analysis.md` 第 28–29 行）：6379 已发布 24,035.345 GET/s、p99 12.755 ms，6380 未发布 5,378.495 / 13.639 ms；**共享 CPU，不是配对速度比**，且 6380 侧"未选中作用域"是按其原始 callback 字段 0 推断、再用原生 GET 计数核对，不是直接断言；
  - 已建立连接接管（`redis-tcp-20261127/live-takeover/analysis.md` 第 5、19 行）：2187 的 32 个客户端源端口全部匹配 `origin=established_receive`、确认是发布前已有的负载连接，共 405,780 次内核回复，其中 7 条因 cache_miss、25 条因 withdrawal 交回 Redis；2188 则 32 个负载端口最终**全部**因 cache_miss 委派，1,776,168 次内核回复，4 种 miss 键都不在实际安装的 99,997 键缓存里（原生快照 100,001 项）。

还缺：c642 上 peer 相对整机配置的配对数字。现有 peer 对照来自 2026-11-17 的旧镜像，且**是两个不同的量，不能并成一句**：①指针追逐（`init_on_alloc` 关/开）peer ns/op 中位 machine-off 48.6（IQR 45.0–67.6）、process-on 59.5（47.0–67.7）、process-on-cgroup 59.9（49.1–62.8）——**不是 1.038 倍**（59.9/48.6 = 1.233，区间重叠）；②**1.038 倍是 PostgreSQL 写 tmpfs 页缓存的吞吐比**：绑定臂 1279.82 TPS 对整机臂 1233.60 TPS（区间 1206.61–1335.57 与 1209.62–1296.77 重叠），记录只说"在此负载的 run-to-run 散布之下没显出第二遍清零"。早先我把这两个数写成一个括号，已拆开（`case1-per-process-config/analysis.md` 第 39–101 行）。调试代价只有单窗口。11-27/28 的 KEEP 是"候选 vs 对照"的静态/在线比，**不是**"bound vs machine configuration"的 peer 数字。

### Case 2 agent 以普通用户改自己的内核 —— 部分

计划的决定性数字：
- 任务时间；
- 每个注入版本在运行前得到的结论；
- 旁边服务的尾延迟和数据完整性。

已有证据：
- 五个注入版本：普通 verifier 接受 4 个、拒绝 1 个（帧溢出：报出的局部栈深 **8,784 B**、合并尺寸 **8,808 B** 是它的第一条限制拒绝，`final-verdicts-20261122/analysis.md` 第 11/15 行）；位点溯源检查器在两个镜像上 10/10 拒绝（8 个契约发现加 2 个普通拒绝）。**但记录自己限定**（`site-provenance-20261123/analysis.md`）：这 10 条是"包/镜像比较"结果，不是 5 类独立被检出的缺陷；五个变体共用一个已经先于 `xas_reload` 就把 `folio_try_get` 挪过的 agent base，所以那条协议发现**不能算作对"未初始化读"的检出**；uninit-slot 实际只读 `[-32,-25]`、`[-56,-49]`、`[-38,-38]` 三段栈，全部已初始化。
- 合法改动的结果是 12 接受、11 拒绝、5 open（`site-provenance-20261123/review-next-handoff.md`、`corrected-0900/analysis.md`）。但记录**不把这 11 个都叫误拒**：9 个是普通 verifier 的 stock 拒绝（记录原文 "the nine stock refusals … are not evidence of nine newly discovered source bugs"），2 个是源协议发现（M10 filemap_get_entry 的 acquire-before-reload 次序，记录说这是"retained agent base 里已经存在的真实改动"，另加 alloc_pid 的命名空间前提）；后者是**发现**，不是误拒。所以"误拒 11/28"这个说法只在把两类都算作 lane 侧问题时才成立，本文按记录分开写：**9 个 stock 拒绝 + 2 个源协议发现 + 5 个 open**。原函数自比较 2,098/2,098 通过。
- agent 闭环在 will 上（will-agent-20261124，d06a80de48；todo 第 5 行）：
  - 第一个版本被检查器拒绝；
  - stat 配对 1527 的 libbpf 编译从 28.54 s 到 29.66 s（+3.9%），没有收益，撤回；
  - nginx p99 8.23→8.64 ms，PostgreSQL p99 79.6→84.9 ms。
- 编译加服务对照：30.13/30.10 s 对 30.29/30.41 s（e041b5c002）。

11-27/28 更新（改写了上面的"没有收益/没有第一次保留"）：
- 按操作员记录 9b2312e512 重判 30 次构建提交，**5 组 kept**：1794（−1.708308873 s）、1860（−0.652358035 s）、1875（−16.950225115 s）、1921（−0.176892355 s），加 1623；首个 kept 收益为 1623，自 producer 1452 起 25,777.788270558 s（`case2-result.md`，78289b0587）。
- 服务侧 tcp_poll 中位 −87.8 ms kept，但 **trusted 1 / verified 0**，普通验证第 100 条指令 −13 拒绝（1903，4bb9b583b4）。
- 全内核构建环的候选走的是**另一层**：2060 的五个候选、2069 的 word8 五臂、2073、以及 1921 的五个候选**实际加载 verified 1 / trusted 0**，发布/恢复 1 个入口、错误 0（`linux-kernel-agent-20261127/analysis.md`）。所以 case 2 既有 verified 层发布，也有 trusted 层发布，两者并存；verified 层本身没带来更好结果（2060 中位 +19.257882332 s、word8 +7.360024626 s 都 WITHDRAW）。
- 全内核构建环：7 个新提案 5 拒 2 撤回（memset 中位 +19.257882332 s、word8 +7.360024626 s），首个全内核五对（复用 1508/1510 的 clockevents 包，两臂普通/对照 verified 0、候选站点 OPEN46）准备就绪、**未计时**（b86656c76d）。
- 11-28 20:40 又准备了一个（`build-wide-20261128/plan.md`）：走 Native `handle_mm_fault` 入口替换 `do_read_fault` 的冷读填充，复用既有 runner 与 `case2-keep-rule.json` 的五对中位规则。**11-29 已生产、已开五对队列**：producer 2356 返回 0 并产出真实 `handle_mm_fault` 入口，五对 cohort **job 2397 / trial 1795912306126658332**（11-29 的 2397；11-23 的 ext4 AOT 十对也叫 2397，同号不同日）00:31:46–01:27:39 跑完十臂，collector 2402 收 compact 观测；**中位 +32.286604292 s（配对时间比 1.132944195）、WITHDRAW**——五对逐对 +32.286604292 / −34.052256456 / −37.856368296 / +68.365829837 / +75.207504826 s（两对更快未改判定），十臂全部返回 0、六类完整性全过，候选 trusted 1 / verified 0、发布恢复 1/1；对照侧 nginx 62 次超时、候选 0 次。记录限定：保留的 2,085 个样本覆盖全部 vCPU 与并发服务，不是纯构建的内核时间拆分，2049 只是不完整前缀，**所以这是"一致的故障路径假设"，且"发布并成功构建"不确立每条新 fault-around 分支都执行**（3a15573aa1）。**11-29 的 2434 补上了"构建自己的 cgroup 里有哪些内核热点"这一层**（`build-task-profile-20261129/analysis.md`）：冻结镜像上一次诊断、不发布组件，2,604 轮寄存器采样 / 10,416 个全 vCPU 样本、2,348 个带 cgroup 关联，其中**build cgroup 73 占 903 个**，`kernel_init_pages` 297、`cc1` 的 `prep_new_page → kernel_init_pages` 285；但这 143.85 s 观测开销使**它不能与 2085 或 2397 的计时相比**，所以仍是诊断而非收益数字（1d2cd9c678）。另有普通对照 2401（两个保留对象的直接 syscall 重放）与 review 2404：原版与候选都**被拒**，加载 −22，首个诊断分别 `invalid func unknown#3216` / `unknown#3480`，各 1 个失败、1,497 / 1,457 条前提未定——记录明说这是**直接 syscall 重放观测，不是组件发布或执行结果，也不决定发布**，Source 调用/操作重定位对应关系仍待查（`build-wide-20261128/controls-summary.json`，8a998c5075）。
- 11-29 02:01 起第三个全内核提案（**普通可写私有匿名映射的选择性填充**，走真实 `vm_mmap_pgoff` 入口）开了五对 cohort 2443（1795917707541631684），collector 2445 跟随；**10 个臂已跑满、全 0**，中位差 **+32.878661572 s**、逐对**候选÷对照**比值中位 1.174666882（对照÷候选是 0.851305），按预写的"< 0 才 KEEP"即是 **WITHDRAW**（`analysis.md` 已发布）。配套普通/站点对照 2444/2446 返回 0：原版 entry verified，候选 -13 拒、`R2 invalid mem access 'ptr_or_null_'`，站点报告 1 个失败 / 83 条待定，**对照不决定发布**（`anon-map-populate-20261129/controls-summary.json`，70e0c887e8）。
- 11-29 03:05 起第四个全内核提案（**`__x64_sys_brk` 入口在堆成功增长后置 populate 标志**，用保留包里真实的 `object-0_2329.o`、由 `SYSCALL_DEFINE1` 生成的入口，不是手写 stub）开了五对 cohort 2464（1795921551583289621，03:05:52→03:56:28，返回 Failed 1），预写规则同样是"中位差 < 0 才 KEEP"。**十臂各只尝试一次，九臂有完整观测；对照 `pair-03-image` 没有 build、服务 p99、CPU 记账或完整性记录，保留串口只有 SeaBIOS/iPXE 前缀**（`tools/kvm_guest/memory.py:142` 的 QMP 读超时，发生在 `pin_vcpus`、guest 未起），所以记录判 **INCOMPLETE**：四对完整不足以给五对中位，`decision.json` 的 `median_delta_seconds` / `median_ratio` 都是 null，`all_integrity_pass` false，**缺失的对照不拿 0 或另一次运行顶替**（发布/恢复 1/1、0 错误仍在）。记录给的逐对表（对照 / 候选 / 差，秒）：0 → 224.498912675 / 357.863767889 / **+133.364855214**；1 → 247.967877289 / 357.748975934 / **+109.781098645**；2 → 233.376465977 / 234.853792642 / **+1.477326665**；3 → 缺失 / 223.398804897 / 缺失；4 → 242.825459761 / 224.025902828 / **−18.799556933**，即三个为正、一个为负。记录明说主机争用与完成时间不齐都可见，这些有限观测**不支持更大的收益结论、也不支持一般因果结论**。九臂 build/ELF/负载校验与 16 项状态全 0，五个候选 trusted 1 / verified 0；nginx 超时对照 0（四臂）/ 候选 28。普通重放 2465：原版 verified、候选 −13 `R6 invalid mem access 'ptr_or_null_'`、站点 2 失败 / 189 待定。记录结论：**"大收益"的 case 2 任务仍未达成**，与已完成的冷读、匿名映射两次撤回一起看，路线没留下 build 级收益；下一步需要更强的"可避免内核工作"归因（`brk-populate-20261129/analysis.md`，fe977d0c09）。

还缺：
- 真实 agent 在 LLVM、npm 上的任务时间。已跑 Linux tools/lib/api、libbpf，以及 11-27 起的全内核构建环。**11-29 三个提案各有结论、都不是收益**：冷读填充五对跑满并撤回（+32.286604292 s）、匿名映射五对跑满并撤回（+32.878661572 s，`anon-map-populate-20261129/analysis.md`）、`__x64_sys_brk` 五对因对照一臂 QMP 超时成为 **INCOMPLETE**（`brk-populate-20261129/analysis.md`）。记录据此写"路线没留下 build 级收益、下一步要更强的可避免内核工作归因"。
- 和 BPF token、microVM 的对照。

### Case 3 实时控制环和通用负载并存 —— 部分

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
- 作用域臂：本镜像上的 per-process 臂最初被 `ebpfos_ptview_bind` 发布故障阻塞（fe05ea8655）。11-29 该发布故障已修（2389/2390 把 `ptview_bind`、`mm_retain` 作为定义打进调用方，调用方只留一对 `down_write/up_write`），2391 执行到 Native `__rmqueue_pcplist+0x7eb` 仍摘除 poison 节点，见 §八 3。11-28 又试一次（2329/trial1795894854031481624，19:40:54→19:48:21 UTC，446.240 s，返回 1）仍是同一处：guest 在 `__rmqueue_pcplist+0x7eb` 经 `copy_table+0x4c` → `ebpfos_ptview_bind+0x1ea` → `ebpfos_rule_bind_view+0xac` 故障；3,841 行串口、1,021 个已加载定义、无完成或计时标记，loop publication 793,197,919 ns。**2435（带 head 摘除修复）也仍失败**：469.697 s 返回 1，panic 在 `__get_pfnblock_flags_mask+0x44`，栈为 RCU softirq 里排空一个被 RCU 释放的表页（`free_pcppages_bulk+0xe2` → `free_frozen_page_commit+0x1e3` → `__free_frozen_pages+0x1bd` → `tlb_remove_table_rcu+0x6f`），无计时（f6ce31f7bb）。**11-29 02:14 把这个故障定位到具体身份**：冻结 Native 的 `pgd_list` 在 `0xffffffff8201ee10`，故障时 R12 正是该地址、RBP = `0xffffffff8201ee08`（恰是排空所选 `list_last_entry` 节点减 8），`free_pcppages_bulk+0xc4/+0xc7/+0xe2` 依次取尾节点、减 8、调 `__get_pfnblock_flags_mask`——**所以那个非页描述符是 `pgd_list` 减 8，不是另一个 PCP head**；`pgd_alloc+0x155..0x16b` 把页描述符插入 `pgd_list`、`pgd_free+0x58..0x7c` 摘除并 poison 同一节点，`struct ptdesc.pt_list` 与 `struct page.pcp_list` 在偏移 8 处重叠。**这命名了被卷入的页目录成员关系，但不确立哪个页越过了所有权、是否漏了 PGD 析构、或最初的破坏性写入**（cca5c07be1）。**11-29 02:42 的 2453 重犯了同一故障**（666.812 s、返回 1、峰值 PSS 1,968,619,520 B 未超 8 GiB 参考；只尝试 `00-native-workloads` 一个臂、无一完成，514 个 linked loop entry / 686.529759 ms 发布后仍在 `__get_pfnblock_flags_mask+0x44`，两组保留的寄存器再次把 `pgd_list` 选为节点，被打断的上下文是 `default_idle+0x12`）。而**机器码层面查明了"只换 helper 文本"为何修不到**：`CONFIG_LTO_CLANG_FULL` 开着，Native `bpf_operations_visit_changes+0x48..0x6b` 直接构造数据槽地址、设 visitor size 8 并调 visitor 寄存器，**根本不调用 `ebpfos_ptview_pointer_change`——其旧函数体已被内联**，所以替换该 helper 的文本入口改不到这个调用者；相对地 `bpf_kernel_rule_link_create` 仍直接调 `bpf_operations_visit_changes` 符号，把该 visitor 作为同一组件的另一个根、并把 pointer_change 导入其中才补上这个已证明的 LTO 调用者缺口。数据页别名本身的发现仍在，但 2453 不确立其修正被执行（a59eb675f2）。按这个缺口做的修复已作为组件第八个根备好：`operation-text.c` 把同一 operation visitor 体作为第四个源单元交给既有 producer（选择循环、program 归属、错误传播都没变，provider importer 把 pointer helper 导入该根），**不重建 Native、不加第二条编译路径**；2470（在 7600fa3ac3 上）的八根/四源单元 dry-run 通过、producer 2462 于 02:46:43 排队，**11-29 04:33-04:38 已实际发出该闭包并跑了一次**（2487，40 臂只跑 1 臂）：发布仍 −EFAULT(−14)、1,020 次 trusted load、pipeline_bugs 150，把未改动的 task visitor 编进组件没有清掉 CPA 故障（17bbb3c8aa）；随后 2491 把 visitor 改成从 `component.entry/` 解析稳定源地址（`original_table_slot_reread=false`），2492 的 scoped 40 臂在 05:05 起落盘五个窗口（四臂加第二个 cycle 首臂），**每个都是 `publication.returncode=-2`、150 pipeline bugs、函数层 1,605 verified / 程序层 1,020 trusted / 0 verified、853 entry 与 53 表全 linked 与 restored、`timing_usable=false`**，即"发布/启动失败"已越过但**计时仍不可用**；40 臂未完成（aa3de8fa08）。**因此仍没有可用的作用域性能行**；2330/2331 是基础设施未完成（`verifications.json` 缺失），不算接受或拒绝（`ros2-qualify-native-r3-fault.md`，8fd6f48cfc）。
  同一记录还给出一条普查遗漏：现有每 CPU 的 PCP head perf 监视只在**所属 CPU** 上跑，看不到别的 CPU 写同一地址；记录里已有"CPU0 分配、CPU3 畸形 unlink、中间无送达的 free"。这是观察器修正，不是跨 CPU 写入者已被找到的证据。11-28 21:00 后又补了一串（2334/2336/2338/2341/2358/2360，`ros2-qualify-native-r3-fault.md`，2f3823bea6、a156ed86d2）：2358 在 555.262 s 后返回 1，串口 6,926 行仍是 `__rmqueue_pcplist+0x7eb`，八份 decision RAW 打开、八个 head seed 打印，但 unlink 探针注册数 0、无 free 探针、无 ready 标记，**观察器在分配器故障前没建立起种子覆盖**；2359 在保留输入上 0.707 s 返回 0，3,160 字节全解出 10 次 decision 分配、0 次 free、0 个 unlink 样本，记录明说"零样本是覆盖失败，不是畸形队列消失"。2360 还查出一条**读者遗漏**：原 2255 文本读者只在 `next` 为空或 `prev==LIST_POISON2` 时才算畸形 unlink，所以 `prev` 非 poison 或 self-next 的**第一次畸形摘除可能被漏掉**（a156ed86d2 已按 perf 读者同样的首节点判据改）。所以此前那些"早期畸形 unlink"的报告都可能少记一次；这不产生新的写入者证据，也不改变"没有跨 CPU 写入者已被找到"。11-29 00:05 的 2388（601.040 s，返回 1）把这条臂的阻塞推进到机制层：快照里两个用户任务睡在 `rwsem_down_write_slowpath`，栈中含 Native `down_write` / `ebpfos_ptview_bind`；记录的成因是调用方自取 `mmap_lock` 后又经外部 `.ksyms` 声明调进仍自取 `mmap_lock` 的冻结 Native bind，**同一非递归 rwsem 被递归获取**，分别发布根没关上这个边界（`ros2-qualify-native-r3-fault.md`，e33efb7787）。这是与快照一致的具体缺陷，**仍不是** PCP 写入者或修复成功的证据。2391（00:19:02，438.407 s，返回 1）已把修复后的组件闭包真正执行到故障点：故障栈里出现编译后的 `ptview_bind+0x2a6` 与编译后的 `rule_bind_view+0x154`（经 `task_rule_resolve+0x94`），**越过了先前的 Native 递归锁阻塞**，但分配仍在 Native `__rmqueue_pcplist+0x7eb` 摘除一个 poison 节点；1,020 条 JIT 定义、514 个 entry 的 loop 发布 528,352,011 ns，0 个完成臂、无最终 bootstrap 回执。记录自限：这是组件闭包被执行，**不等于**分配器修复，loop 发布窗口不是延迟/执行 p99/TPS 测量（`linked-scoped-run-2391/summary.json`，252709800f）。因此"作用域臂被发布故障阻塞"这一读法已过期：现在阻塞点是被执行的闭包里**仍未消除的 PCP 畸形摘除**。2393 的 0 个已交付畸形事件不等于故障点处没有——collector 停止时记录可能留在 guest perf ring；记录已把"读停下来的 ring 看未交付尾部"作为观测扩展（每个 mmap 地址及其 PID 随正常 perf 注册上报，故障触发停止时由同一 RSP 观测器经 Native BTF 走页表读 ring，保留完整 ring/head/tail/错误，不改 guest head/tail、不改分配器、不增加断点或计时），并明说"**实际读到的停止 ring 和缺失的故障样本仍需 KVM 证据，这是观测扩展，不是修复**"（`ros2-qualify-native-r3-fault.md`，555b9b5f5f）。**2403 已跑且这次 ring 读取失败**：547.150 s、返回 1，串口 4,327 行 / 312,351 B、0 完成标记，RIP 落在 `__get_pfnblock_flags_mask+0x44`（2 次）与 `default_idle+0x12`（1 次）；停下来的快照 CPU0 在串口输出、三个核空转；**按 PID 查 ring 走了 72 个进程 leader 也没找到被报 PID 78 的 owner，20 个 ring 全部在页表读取前失败，恢复 0 个 pending 字节**——记录明说这**不能区分 PID 空间错配与观测者已退出/已 unlink，也不指认更早的破坏者**，空产物上不做尾部分析。同次 reader 2409 解 785,672 B、0 丢失、42 分配、0 free、**refill before 与 after 各 1,534**（`ptview_refill_before` 与 `ptview_refill_after` 两个计数各为 1,534）、0 个已交付畸形 unlink。下一步记录写成"保留真实 task 身份、用显式命名的观测进程解析其 mm，而不是把缺失 PID 当空 ring 证据"（`stopped-rings-run-2403/summary.json`，a14af9b1bf、b68146c9e2）。**修复后的八根闭包 2467（11-29 03:25:29，返回 1，660.939 s，peak PSS 1,787,028,480 B，未超 8 GiB 参考）第一次拿到 bootstrap 回执**：八根全部 trusted 加载并 text 发布，返回 0、linked 8 / restored 0、发布与恢复错误 0、pipeline bug 0，ready 子进程与全局 holder 一直活到 guest 关机——**分配器故障在这一步之前没有出现**。随后 loop 加载 1,020 个 trusted 程序，**发布返回 −EFAULT(−14)、linked 0 / operations 0、pipeline_bugs 150**，无控制器、无负载启动，报告因此停在缺失的 `controller-manager.txt.gz`，本轮没有新的 deadline/执行/间隔/TPS 数。内核日志 297 行 / 16,604 B，无 BUG/Oops，一条 `__cpa_process_fault+0x503`（RIP+0x50c）经 `ebpfos_ptview_prepare+0x1c5` 的 CPA 告警，对非规范地址报 zero PTE；记录明说 PCP/PGD 分配器故障在这份日志里**缺席不等于消失**（预期负载没跑），下一步从保留输出与源码诊断这个发布地址缺陷，不重复同一臂（`callback-visitor-scoped-run-2467/summary.json`，dec7e96eff；2468 普通/站点独立）。

11-27 补充（`will-20261127/preempt-rt.md`，4c0229a235）：**PREEMPT_RT 对照已跑**（作业 2009，Debian 官方 7.1.8+deb13-rt）。超期 20/18,555（0.108%）对 Native 对照 143/18,849（0.759%）、Native 全局组件臂 20/15,394（0.130%）；执行 p99 189.99 / 873.79 / 258.29 µs；最坏完成间隔 130.785 ms（一次 129.9 ms 日志超限）、缺失尝试 4,074 / 2,981 / 88；pgbench 962.42 / 265.19 / 748.83 TPS。三次运行主机负载不同（load1 3.41 / 7.60 / 6.96，run-queue wait 1,685 / 13,386 / 1,674 ms），内核也不止抢占模型不同，故**不是可归因对照**。

### Case 4 运行中的应用按文件、按请求切换实现 —— 部分（按请求的完整代价为负；两类 URI 共存 2303 与整驱动 2235 为正）

计划的决定性数字：选中文件和请求上的收益；其他文件和请求上的代价；一次跑通所有切换。

已有证据：
- 按文件：40 个句柄快照、38 次字节比较、0 错（6297fca1af）。
- 按请求：994,872 个响应 0 错。选中请求的完整代价相对基线 1.672/1.559，其他请求 0.902/0.953；相对通用对照 1.101/1.004。8 个硬件观测窗口（两镜像各 4 个 phase）里选中命中 4 个、**其余 4 个不是"其他请求"而是空转 CPU**（`witness.csv` 里 phase 3/5 的 `task_comm` 是 `swapper/2`、pid 0）（request-http-20261123，e041b5c002 和 9a28f482af）。

11-27/28 补充（改写"收益为负"这个说法，但只到"共存"和"整驱动"两层，不完全推翻按请求的完整代价）：
- **上游 virtio-net 在线换上 2235（KEEP）**：同一 boot 内 11 个交替 30 s 窗口，五对互不重叠；选中 HTTP **p99 差中位 −0.482290 ms（−4.608415%）**、吞吐 **+4.357115%**，peer +2.289159%、Redis SET +2.573202%、GET +3.447500%；五对 p99 差 −0.981940 / −0.482290 / +5.479336 / −2.126755 / −0.086871（`upstream-live-20261128/analysis.md`，152d7924d0）。切换：11 次更新事务 0.032801–0.515651 ms，最大响应间隔 8.04–17.94 ms（冷发布 141.2 s 另计）。
- 上游 ext4 **2259 WITHDRAW**：五对 TPS 差 +234.03 / −32.63 / −99.99 / −3.30 / −35.62，中位 **−32.625 TPS**。
- 两个 PostgreSQL 组合同时跑（2251）：**第 1 窗**（三窗各 30 s）A 上游 541.364003 TPS / 142.917 ms、B 镜像 553.063945 / 132.297 ms；第 0 窗 A 510.761332 / B 454.195256，**第 2 窗 A 只留保留行（"at least 558.164972"）**、A/B 最终统计被截断、两个 pgbench 返回码都是 −2；记录自限：一个作用域演示、不是五对、不构成 keep/withdraw 决定，B 也不是从 boot 起未处理——**不作因果判定**。
- **按请求的收益第一次为正（2303 / trial，`cohort-2303/analysis.md`，93d11219ec）**：同一 nginx 上固定 GET `/` 走内核、`other.dat` 交给原服务，五对交替，规则在 `case4-plan-20261128.md` 里**先写死**。选中类中位 +58,616.10 req/s（配对百分比中位 +296.601756%）、p99 中位 −1.000 ms；**其他类也涨** +12,645.91 req/s（p99 −0.070 ms，逐对 −0.070 / +1.330 / −0.240 / +0.100 / −0.480）；KEEP。所以"按请求定制更贵"（2112–2118 的 1.672/1.559）在**同一 URI 的二分类负载**下被推翻，但记录限定这是"固定两类负载下的共存"，不是任意文件/任意请求的加速；记录原文把这一点定成 "coexistence under the fixed two-class load, not an independent acceleration of arbitrary files"；其他类那一侧每个连接都恒定委派，**记录没有把它的增益归给选择**（`cohort-2303/analysis.md`）。五候选 trusted 2 / verified 0，发布恢复 2/2、错误 0，回滚后字节 oracle 全对、PID 与 socket 归 0；内核队列里选中回复比 wrk 完成数多 15–16（测量边界上的未读回复），`fast_path_share>1` 不是分数。

还缺：
- 按请求（2112–2118）上仍然是"完整请求更贵"：1.672/1.559 对 0.902/0.953，这条没被 2235 推翻——2235 是整驱动在线换上，不是按请求定制。**2303 也不是同一件事**：它是同一 nginx 上"固定 GET 走内核、其他 URI 委派"的二分类共存，测的是共存增益，不是 2112–2118 那个"选中请求的完整代价"；两者要分开引。
- 按文件的运行是同一函数体，不说明收益。
- 都在 trusted 层（2235 也是 trusted）。

### Case 5 给不受信容器的 verified 内核视图 —— 部分（有 gVisor 与 VM 对照、程序清单和一次回归；缺 3 个 CVE）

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
- gVisor 下用户态程序：与 Native 相同 8 个（dev_in_maps、splice_read、test_mremap_vdso、gup_longterm、mremap_dontunmap、mrelease_test、mlock-random-test）；不同 3 个（mseal_test 0→4 "sealing not supported"、map_populate 0→1、madv_populate 1→4 skip）。
- 4,096 MiB 匹配三臂（job 1674 补齐，`analysis.md` §"All three arms"）：native-out 7,274.26 req/s / PG 486.05 TPS；同镜像视图外 aot-out 5,704.78 / 436.79；视图内 aot-census-view 5,084.03 / 453.55（**1,368 verified、0 trusted**）。**视图本身的代价**是同一 AOT 镜像内 aot-out → 视图内：nginx **−10.9%**（p99 +0.9%）、PostgreSQL **+3.8%**（p99 −1.1%），两服务方向相反。相对 native：视图内 nginx 69.9%、PG 93.3%。26/26 个程序在三臂中退出码完全相同。注意这与 gvisor 记录里 1622 的 5,932.42 是同配置的另一次启动（1622 也是 aot-census-view），两数不合并。
- 7.1.8 后的文件位置回归（2306/2307，`post718-20261128/analysis.md`）：同一上游 selftest 在冻结 AOT 镜像上视图外、视图内各跑一次，**两处都 FAIL**——shared_write 文件大小 98,836 / 116,828 B、shared_read 最终偏移 165,200 / 205,348 B（期望 262,144），TAP 0 pass / 2 fail；视图内实际加载 1,368 verified。所以"verified 视图"不修复缺失的 POSIX 序列化。

- **11-28 23:08 起有了一个"只在视图内外不同"的程序（`tstamp/analysis.md`，8412396e79）**：`timestamp_truncate`（fs/inode.c，row 1284，object-0_3286.o）被 55a0c9100064（"vfs: preserve subsecond timestamps at filesystem time limits"，补丁头自记 2026-11-01、索引为 2026-11-05 合并）改过；**冻结树是 `v7.1.8-1113-gc6426300d`，比标签晚 1,113 个提交却仍是修前体**——`presence.csv` 记它 55a0c910 的两条新增行 0/2、删除行 0/1，所以这里不能按"合并日期晚于标签"来推，要看树上有没有那段代码（`tstamp/analysis.md` 11-29 修订）；冻结体在秒数被 clamp 时总清 `tv_nsec`，修好的体只在 clamp 改变了秒数时清。同一程序在容器 cgroup 内各跑一次：**视图外 2368 报 `max_nsec=0`、`min_nsec=0`、`RESULT=cleared`、rc 1；视图内 2369 报两者都 `123456789`、`RESULT=kept`、rc 0**；两侧 `s_time_max/s_time_min` 与 `mid_nsec`（粒度 1 ns）相同，唯一变化的输入就是发布的那个函数体（视图内 receipt 显示 `timestamp_truncate` 作为自己的 entry 从 `tstamp-timestamp_truncate.o.gz` 载入、`load_error` 0、verified、BTF 106547，1,368 verified / 0 trusted / 1,334 条发布并恢复、错误 0）。**11-29 01:25 起了第三臂作对照（2423，`aot-census-view-frozen`）**：同一组件路径、同一视图，但发布的是镜像**自己的冻结体**（`tstamp/timestamp_truncate.frozen.c` 逐字取自 `kernel/fs/inode.c`，拼接单元与树内文件**去掉注释后逐 token 相同**（新一版把"语句级相同"收紧成这个说法：`diff` 读 7 插入 / 0 删除），**文本上有三处不同、都不在代码**：拼接放在定义上方的五行注释，以及接缝两端各一个空行；producer 2420，CC/LD/AR 0）；它报 `max_nsec=0`、`min_nsec=0`、`RESULT=cleared`、rc 1，**与完全不发布的 2368 一模一样**，两个 inside 臂的机制与 receipt 完全相同（verified、BTF 106547、1,368 verified / 0 trusted / 1,334 发布恢复、错误 0）——**所以"文本是唯一变化输入"现在是三臂对照的直接结论**；**程序的退出码就是判定**（0 kept / 1 cleared / 2 na / 3 error，本组只出现 0 与 1，`na` 与 `error` 未出现）；`body-compare.csv` 把这点落到机器码：冻结体组件与保留视图已发布的对象**逐字节相同（各 280 B）**，修好的组件 264 B、其中 106 B 不同，差别正是"clamp 后的秒数比两个文件系统上限"与"比原值"这两段比较（45ea027319、2ccebedf47）。`verify_fixed_body.py` 再把修好体对着 `55a0c9100064` 的补丁本身核（不是对着转述）：补丁加的行都在、删的行都不在——修好体 2 加 / 1 删 / 0 缺 / 0 残留 / 0 上下文丢失全过，冻结体 2 缺 / 1 残留而失败，**所以这个检查能区分而不是永远同意**（`body-verify.csv`，2ffcd69229）。三臂也都按 coordinator 01:50 的规则做了：每个 guest 前跑 `view.py --dry-run`、过了才提交，`arms.csv` 逐臂写明相对上一臂改了什么（2368 无发布；2369 加 1,368 行视图并把 `timestamp_truncate` 换成 v7.1.8 后的体；2423 同视图同 receipt，只换拼接的定义）——事后复核每个 prepare 都 `syntax: passed` 且新建 `preparation/`、不复用已完成臂的（74bc81dcd5）。**记录自限**：这证明"这一个被替换的定义到达容器内的 `utimensat` 并改变了答案"，**不证明**每个被调用的函数都是 verified（1,334 bound 行对 1,368 请求名，其余被调用者是 native），也不证明冻结镜像其余部分正确。两侧完整性 rc 全 0、视图内 dmesg 0 条 WARNING/BUG/Oops；服务值是绝对观测（aot-out 10,573.31 rps / PG 743.380384 TPS，视图内 9,661.85 / 776.244244），**不是配对吞吐比较**；11-29 修订各列排序：vCPU 等待 27.96（视图内）对 172.46（aot-out）、217.57（冻结文本臂），两个等得最久的臂同时是 nginx p99 最高的两个（217.57/34.99、172.46/12.18），但 nginx rps 上这两臂一低一高，其余列也不再一致；冻结文本臂**并非**在所有服务列上都居中（nginx rps、peer rps、PG TPS 最低，PG p99、load1 最高），视图两臂彼此每一列都不同、冻结臂却复现 aot-out 的 `cleared`——**服务列里没有可归因的 body 效应，只有 run-to-run 的主机差异**，故不归因于视图。而**没有任何上游自带测试**能见证这个差异：401 个 v7.1.8 后索引修复中，63 个触及 1622 发布的函数名，**而这 63 条里没有一条前向修复完整地在镜像里（唯一完整生效的是 revert `214897acc8c2`，见下）**，只有 2 个带 `tools/testing/selftests/` 程序，且都是 `set_layers_via_fds.c`——`ca62fc8c6b18`（上游 Linux 提交）那个上游测试确实在这里失败，但它需要的体（`ovl_fill_super`/`ovl_get_upper`/`ovl_get_layers`）在普查里没有行（`all-paths.csv` 0 命中、1,368 个发布名里 0 个），`aaed66fadba2` 的子测试内外已经相等（视图发布的文本相同）（fb3d69ffa5）。11-29 源审又改了 63 条里"修复是否已在镜像里"的读法：按补丁新增行判断是 **45 条一行没加、18 条加了部分**；45 条里 43 条 `absent`、两条是纯删除（`214897acc8c2` 删除已生效 `deletion-applied`、`077ab8985ee2` 被删文本仍在 `deletion-absent`），18 条里 17 条 `partial`、`a522dd871024` 是 `base-absent`（`presence.csv` 逐条可复算：43/17/1/1/1）——它虽加满 2 行，其 `Fixes:` 基提交 `669bb5af15d4` 本身是 63 条之一、镜像只保留其 1/4，冻结的 `fs/dcache.c` 里根本没有 `inode_notify_dead`，**行匹配只是因为该修复恢复了基提交改动前的旧文本**，**结论改为：这 63 条里没有一条前向修复完整地在镜像里，唯一完整生效的是 revert `214897acc8c2`**（0c975d6569）。

- 还缺：3 个 CVE 复现程序的结果。**11-29 核到的不只是"未准备"，还有一条结构原因**（`census1802-analysis.md`）：1804 上找不到 case 5 的 guest runner，也没有 0386/FUSE 复现程序；在钉住的内核上 `fs/overlayfs/copy_up.c:1152-1154` 已经对未映射的 uid/gid 返回 `-EOVERFLOW`，**所以计划里"native 会出错"的预期在这个内核上不能假定**，而换一个易受攻击的内核又违反单内核规则——记录据此写明这不是"等着跑"而是"要先决定用哪个内核或用哪个正对照"。（gVisor/VM 对照已有：`gvisor-vm-20261124`（048ec1cdf0），1540–1590，数字见下节更正。）

**覆盖范围的硬限制**（`view-20261123/analysis.md` 第 33–38 行）：六个候选案例的 14 条"函数→案例"记录里，只有 **`ovl_mmap` 一条**落在 1,368 个 verified 名字集合内，所以**没有哪个候选案例的每个列出函数都被这次部分发布覆盖**。记录明写这是"具体的覆盖率限制，不是阻断利用的结论"——13/13 结果一致说的是**程序退出码/行为**一致，不是被替换的函数都在视图内。

选测试的一步也有结论（`view-selection-20261128/analysis.md`，a3c5358a9b）：`publication-1622.csv` 把 1,368 个 verified 与保留定义接上（1,334 已绑定、34 未绑定），但**memfd_pos 那一对不构成正面例子**——它没有执行到被替换的那个 memfd 函数。记录只完成了 fs/overlayfs 的候选扫描（v7.1.8 之后的补丁，按上下文名筛），并写明"hunk 上下文名只是搜索候选、不是证明"、尚未选定测试。所以**选测试这一步**当时既没有"视图内修好某个已知缺陷"的正面数字，也还没有"换掉的函数确实被执行"的证据；**11-28 23:08 的 `tstamp` 补齐了前一半**：同一程序在视图外 `RESULT=cleared`（rc 1）、发布镜像我自己的冻结体时回到 `cleared`、只在发布修好体时为 `kept`（rc 0），三臂对照说明被换的函数**确实被执行**，且视图改变了它的答案（见上条与 §四 行 20）。

---

## 三、RQ1–RQ7

| RQ | 状态 | 依据与缺口 |
|---|---|---|
| RQ1 自动化与覆盖 | 部分 | 六个数已发布，但 01/02 来自 7538567c23；LTP 214、kselftest 125 一致；执行计数下界 996（phobos），并入最终镜像四个计数臂后 **1,286 个不同入口，其中 1,165 个属于镜像的 31,692 个定义（3.68%，分母 31,691 个从 boot 运行的）**（b6d4eaf4eb，`retirement-20261125.md:209-210`） |
| RQ2 换成不同实现 | 部分 | virtio、ext4 全包换上并回滚，Native/AOT 各 10 对；差别不可归因；策略：**W2 Agent Workspaces 的 Overlay 替换（五对）已跑并撤回**（中位 +5.768835522 s，8e8b6431d1），**W3 Bazel action 已跑并撤回**（+395.42 ms / +10.45%，14f169a4f8），W1 的 1,293 个根：`port` 那版只编出 655 / 619 producer_error / 19 source_missing，而**全量确认 1799 把 1,248 编成 Source、45 个 source_missing、0 producer_error**（361.28 s、26 个 C 前端全 0；仍未跑成运行期切换）；系统调用：namei select_portal 未开始；case 4 P1 mballoc 十格终局 incomplete（693995ca44）；第 21 项首轮 14 个版本 824 行中 43 行产出、781 行 producer 失败（7508b77419、b448d997d9），此后**在线换上有结果**：2317 的 12 个记录 11 个（91.67%）至少一个 text entry 上线，2324 的 79 个提交 34 个（43.04%）至少 1 个上线、31 个干净加载；另 virtio 整驱动 2235 KEEP（p99 −4.61%） |
| RQ3 组合 | 完成（功能） | M10 16 个阶段；ext4 两个 cgroup 2385/2400；case 4。都是 trusted 层；2400 写明没有证明 peer 零执行 |
| RQ4 保证 | 部分 | 第 8 项完成（混用 0）；退役缺口 2472 只靠实验侧 holder 绕开（见矛盾 6）；重复启动 Native 6 次 2 过 4 败，AOT **8 次 4 过 4 败**（1417 是第 8 次，关账后到 8；早先的"AOT 7 次 3 过"是 1417 关账前的数），失败原因是 guest OOM 或 HTTP 连续性；释放代码派发观测为 0：**Native 六次关账 646 次回调、AOT 八次关账 867 次回调（77 次写相关）**；765 是 AOT 七次时的数（1416），1417 才是第 8 次 |
| RQ5 安全准入 | 部分 | 函数级份额 66–70%（下界）；整组件：ext4 Native 106/842（12.6%）、AOT 99/842（11.8%）、virtio 21/101（20.8%）；分层替换 1338（virtio **Native mixed-tier，21 verified / 80 trusted**，2534a0b29c）、1386（ext4 Native，72c1a60eab）、1720（ext4 AOT 99/743，c83292f1b4）通过；28 个合法改动 12 接受 / 11 拒 / 5 open（9 个 stock 拒绝 + 2 个源协议发现）；**103 对里只有 1 个观测到"拒→过"**（pair 60 `__check_buffer_access`，`correspondence=FILE_UNCHANGED`，按观测到的裁决差记、不算检出；11-29 三次重放后两端都拒 66、两端都过 17、剩 19 对未定，见 §四）；**AOT virtio 分层已有 21/80 的 tier 请求、未跑 guest** |
| RQ6 代价 | 部分 | 共享主机真实应用表已有；安静主机 120 臂**已跑**（105 读/15 排除，三臂同轮次，`quiet-host-20261124` 3fc22b9429：nginx aot/sto 0.6275、PostgreSQL 0.5049、Redis SET/GET 见报告）；逐调用代价缺 |
| RQ7 用途 | 部分 | case 1、4 有数（4 的收益为负），case 2 五个 kept 组（78289b0587），case 3 有 PREEMPT_RT 对照（4c0229a235），case 5 有 gVisor 容器臂 0.073、verified 视图 0.676、**视图内外一个程序真正不同（tstamp cleared→kept；发布自身体时回到 cleared）**、VM 对照（048ec1cdf0）与 7.1.8 后回归（内外都 FAIL），3 个 CVE 仍缺；第 25 项对照表 8 行（84e75b2d48），只有 sched_ext 有历史计时 |

---

## 四、A1–A7、B1–B3 与 todo 1–26

| 项 | 状态 | 一句话 |
|---|---|---|
| A1 退役回归 | 部分 | 每次启动约 100 次回调，派发到已释放代码 0 次；靠 holder 保活，冻结释放路径的缺口没有修；**不替换组件的十次对照全过**（a21368e553），带组件启动的 14 次关账里 8 次整体失败（AOT 1417 关账后 AOT 8 次 4 过、Native 6 次 2 过），所以失败来自已发布图集的内存压力而非取件本身 |
| A2 verified 层 | 部分 | virtio 分层替换通过 **21 verified / 80 trusted**（`virtio-native-tiered-1338` 的第 12 行；101 个 entry 里 21 个 verified）、ext4 Native 分层 **106 verified / 736 trusted**（`ext4-native-tiered-1386` 第 12 行；842 个 entry 里 106 个 verified）；**AOT 分层 ext4 1720 通过**（99 verified / 743 trusted，800/800，c83292f1b4），**virtio 的 Native mixed-tier 分层 1338 已通过**（21 verified / 80 trusted 由内核确认，96 个 entry / 6 张表发布并恢复、错误 0/0，`upstream-packages-20261124/analysis.md`）；virtio **AOT** 分层没跑——两次 census 在 101 个程序上一致（21 verified / 78 rejected / 2 infrastructure，`virtio-net-aot`、`virtio-net-native` 的 `diagnostics.json`），已备好 21/80 的 tier 请求（`virtio-net-native-tiered/tier-requests.json`）但没有 guest 收据；ext4 **Native** 层 106 verified / 405 rejected / **331 open**（todo 11-26 AOT1331 条），AOT 全包 99 / 375 rejected / 353 incomplete / 15 infra、368 open |
| A3 原版基线 | 部分 | 1395 首看 40 臂、四负载各 10 臂（与 AOT verifier 重放 1331 重叠到 16:26:32，记录明写"不是 quiet-host cohort"；load1 峰值 4.23–14.8，四个 vCPU 累计运行队列等待 35.63338–4,574.94544 ms；40 臂全 return 0、0 OOM/BUG/Oops、nginx 错误计数 0） |
| A4 安静主机 | 完成（有排除） | 120 臂，105 读、15 排除并逐条记录等待；三臂同轮次（`quiet-host-20261124`，3fc22b9429），主机并非独占 |
| A5 第 23 项策略和系统调用 | 部分 | **W2 Agent Workspaces 的 Overlay 替换（2211，五对）**与 **W3 Bazel action（2228，十对）**各跑完并撤回（8e8b6431d1、14f169a4f8）；**系统调用部分已跑**：`lookup_fast` 的 HIDE 版按 cgroup 发布，database 作用域 ENOENT、build 作用域看到文件（1727，b3d3da35ad；item 19 对 provider 版仍 open，68 待定）；W1 pdirops 只有编译侧 1799 的结果（1,248 Source / 45 source_missing / 0 producer_error），运行期切换仍没跑成 |
| A6 高频切换 | 完成 | 切换臂 Native 816,749 / AOT 656,769 个完整操作，混用 0（有限窗口、插桩）；固定版本臂 774,870 / 630,265；未完成选中工作 96（Native）/ 118（AOT） |
| A7 case 决定性数字 | 部分 | case 3 有 PREEMPT_RT 对照（4c0229a235）；case 5 有 gVisor 容器臂 0.073（370426148f）、will 上 4,096 MiB 三臂（1674: nginx 视图内为 native 的 69.9%、视图本身 −10.9%）、**视图内外的 tstamp 程序（`RESULT` cleared→kept，8412396e79；再发布镜像自身体时回到 cleared，45ea027319）**、VM 对照（048ec1cdf0）与 7.1.8 后回归（内外都 FAIL，bc5b2614b7）；3 个 CVE 仍缺（原因见 §二 case 5 的"还缺"：钉住的内核对未映射 uid/gid 已返回 `-EOVERFLOW`）；**63 条触及已发布名的修复里没有一条前向修复完整在镜像里**（0c975d6569、04b53f1a9d）；case 3 作用域臂 11-29 已执行到 Native `__rmqueue_pcplist+0x7eb`（2391，438.407 s，返回 1，故障栈含编译后 `ptview_bind`/`rule_bind_view`），但 0 个完成臂、无计时（252709800f） |
| B1 真实更新流 | 部分 | 清单完成 26 个上游步骤（73c50b33a3）；**2317 在线跑通**：12 个记录中 11 个至少一个 text entry 上线（91.67%）、4 个全部产出上线（33.33%），19 trusted / 0 verified；逐步策略系统调用中位 0.169 ms；**2324 固定版本流**：79 个提交 34（43.04%）至少 1 个上线、32（40.51%）全部上线，100 次更新逐次最大间隔 10.935/26.446/51.933 ms（f79647c6ac、b5d78b99c3）；**具名故障修复后重跑 2354 是回退：同一 12 记录 2/12、0/12，见 §一 164**（b105d63eae）；**11-29 的链**：2496 把 12 版重组成跑完（0 生产失败、入口数逐条不低于 2317 基线），2489 的整体 guest 在预加载期 OOM（controller 137、5 个 staged 记录不是 5 个应用），修好的清单交 2503 再跑——**2503 guest 内 OOM 杀掉 Python（166,412 KiB）、0 次策略更新、返回 1**，所以本日仍没有一次完成的在线流（0/12 应用完成） |
| B2 对照表 | 部分 | 8 行，case 5 一行待数据 |
| B3 执行计数 | 部分 | 996 下界（2303）+ 最终镜像四臂，并集 1,286 个不同入口、其中 **1,165 个落在 31,692 个定义内**（3.68% of 31,691 running） |
| 1 | 部分 | 见审稿项 1 |
| 2 | 完成 | e01ae929b6 |
| 3 | 完成（功能）/部分（代价） | 见 case 1 |
| 4 | 部分 | 见 case 2 |
| 5 | 部分 | 见 case 3 |
| 6 | 部分（按请求的完整代价为负；共存 2303 与整驱动 2235 为正） | 见 case 4：按请求 1.672/1.559；2303 两类共存 KEEP（+58,616.10 / +12,645.91 req/s）；virtio 2235 p99 −4.61% |
| 7 | 部分 | 计数为下界 |
| 8 | 完成 | efaa31d86b，加 1372/1374 |
| 9 | 完成（单次、共享主机） | 59bd8d1644 |
| 10 | 部分 | F 和全体数量 unknown |
| 11 | 完成，结论为负 | 8e06b96e1e |
| 12 | 完成（静态） | 6a5e88c459 |
| 13 | 暂停 | 论文改动暂停 |
| 14 | 工具完成，义务 open | 上游包 0 discharged/80 open |
| 15 | 部分 | 整 ext4/virtio 上游版本、M10、case 2 五个版本都已跑（2353/2354）；按文件作用域的 ext4 mballoc 策略已跑并撤回（**2261 五对完成、十臂 scan/pgbench/客户端/worker 返回码全 0**，五次配对 scan 中位 −93.107 ms / TPS −18.032753、配对相对 −4.676934% / −2.391107%，693995ca44；记录里 incomplete 的是**更早那批 idle-stop 运行**，不与这五对合并；更早的单启动 1611/1613 见 df4a689910）——但那是**文件系统分配策略**，不是路径查找系统调用；**namei 的 select_portal 系统调用部分仍没跑**（见第 23 项与 §八 1）；缺的是"safety.tex 写每个版本满足哪几条"这段文字 |
| 16–18 | 暂停 | 论文 |
| 19 | 收尾（大量 open；记录写明结论的边界） | 41ddf9dc73：唯一闭合的 fixed-line 对照零 note 变化，**102 对 open 既不能确立 Linux 无 bug、也不能确立检查器能抓到它们修掉的缺陷**；仍是前提发现，不是上游功能 bug |
| 20 | 部分 | 视图外 1618、视图内 1622（4,096 MiB）与匹配三臂 1674 都完成；gVisor 容器臂 2008 = 0.073（370426148f）、VM 对照 1540–1590（048ec1cdf0）、7.1.8 后回归 2306/2307 内外都 FAIL（bc5b2614b7）；3 个 CVE 仍缺（结构原因：钉住内核已 `-EOVERFLOW`，见 §二）；63 条触及已发布名的修复里**没有一条完整在镜像里**（43 absent / 17 partial / 2 deletion-only（`214897acc8c2` 已删、`077ab8985ee2` 未删）/ 1 base-absent（a522dd871024，其 `Fixes:` 基线 669bb5af15d4 本身只到 1/4），0c975d6569、04b53f1a9d）；视图内 1622 的 1,368 个加载在 phobos 2362 上是全 trusted |
| 21 | 部分 | 清单 26 步（73c50b33a3）；2317 同一 boot 内 12 个记录 11 个 entry 上线（91.67%）；11-28 固定版本流 2324：79 个提交 / 103 个函数、81 个固定 30 s 窗口；79 条 selection 全返回 0（`stream-steps.csv`；loader 侧 32 个 0、29 个 1、18 个无包）——**不是 80 次**，先前写的 80 是把 8f4a16200785 计入的旧口径，34 个（43.04%）至少 1 个 entry 上线、32 个（40.51%）全部上线、31 个（39.24%）全部加载无失败，不相交划分 31+1+2+26+1+18=79；**44 trusted / 0 verified 跨 35 个 staged 版本，最终累积图 41 个不同目标——记录明说这是"选中 entry 的观测，不是完整补丁应用率，也不是 103 个函数的安全判定"**；100 次更新逐次最大间隔 10.935/26.446/51.933 ms（f79647c6ac、b5d78b99c3）；PostgreSQL 1,115,984 事务 / 0 失败，网络 8,000 键 / 0 不符；逐步策略系统调用 0.064501–14.338387 ms、中位 0.195825 ms（`8f4a16200785` 载入但 table-only、linked/restored text entry 0，不计入上线） |
| 22 | 部分 | stock 1395 首看 40 臂、四负载各 10 臂（309f2d6670）；quiet-host 120 臂三臂同轮次（3fc22b9429） |
| 23 | 部分 | **W2 Agent Workspaces（2211）五对**跑完并撤回：eBPFOS-Overlay 差 +10.003348127 / −10.346316036 / +10.579012439 / −6.068234969 / +5.768835522 s，中位 **+5.768835522 s**，按 340d3d9433 的预写规则 **WITHDRAW**，记录注明每对首臂都更慢；十 build/ELF 0、view/lower 完整性通过、同 guest 同 `0::/agent-build`、候选五次 trusted 2 / 发布恢复 2/2 / errors 0；**W3 Bazel action（2228）十对** 20 臂完成、180 样本 / 360 个 action，配对相对 **+10.4500506 %**（中位 +395.4216465 ms），按 4de8524dd2 **WITHDRAW**（8e8b6431d1、14f169a4f8）；系统调用部分已跑（1727：`lookup_fast` HIDE 版作用域内 ENOENT、作用域外可见，b3d3da35ad）；W1 pdirops 未跑 |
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
    - "from file systems and drivers to policies and system calls"：策略有四条跑到计时——W2 Agent Workspaces 的 Overlay 替换（2211，五对，中位 +5.768835522 s，WITHDRAW）、W3 Bazel action（2228，+10.45%，WITHDRAW）（8e8b6431d1、14f169a4f8）、ext4 mballoc 按文件分配（**首轮十格** incomplete；修 runner 后 2261 五对完成，scan −93.107 ms / TPS −18.032753，693995ca44）、case 4 两类 URI 共存 2303（KEEP，+58,616.10 / +12,645.91 req/s，93d11219ec）；系统调用仍只有 case 4 的 map_create 版本和 per-task 系统调用表，namei select_portal 未做。所以这句可以写"策略已跑，三条为负、一条（选择+共存）为正"，不能写"策略可用"。
    - "zero run-time checks on ordinary calls"：只有 5 个命名位置的静态反汇编。
    - 摘要本身还有两个 \todo：组件级替换、用例的测量结果。
11. **case study 缺计划里的决定性数字（11-27/28 后只剩漏洞与作用域臂）：**
    - case 3：已有 PREEMPT_RT 对照（`will-20261127/preempt-rt.md`，4c0229a235），缺"共享 vs 作用域"的对比（2152 超时；per-process 臂 11-29 已执行到 Native `__rmqueue_pcplist+0x7eb` 但 0 个完成臂，见 §八 3 正文）；
    - case 5：3 个 CVE 复现程序仍 “to prepare”；gVisor 容器臂（2008）、verified 视图臂（1622）、**视图内外真正不同的 `tstamp` 程序（`RESULT` cleared→kept，再发布自身体时 cleared，8412396e79、45ea027319）**、VM 对照（`gvisor-vm-20261124`）与 7.1.8 后 memfd 回归（2306/2307）都已跑；
    - case 2：真实 agent 的任务时间与第一次保留的收益**都有**了（5 个 kept 组，首个 1623 距 producer 1452 共 25,777.788270558 s，78289b0587）；
    - case 4：完整请求的收益测出来是代价（1.672/1.559），但两类 URI 共存 2303 测得正收益（选中 +58,616.10 req/s、其他 +12,645.91，KEEP），整驱动在线 2235 也是正（p99 −4.61% / 吞吐 +4.36%）——三种情形要分别写，不能合成一句"收益是代价"。

---

## 六、只在 phobos-vt（文档里称 phobos）上的证据

- ext4 692 个最终 IR：Native 2470 的 runtime-inputs 里 IR 为 0，README 说 IR 留在 phobos-vt；完整的回调和别名普查因此做不了。
- 2396/2397（**11-23 的 ext4 十对**；11-29 的 2396/2397 是同号的冷读填充 cohort，见第 1 项）的完整原始 guest 归档。CSV、receipt 已进 Git。
- 执行计数 996 的原始 perf 数据（2303）。11-26 起在同一最终镜像上补的计数臂（`retirement-20261125.md` 第 4 节，nginx/Redis/PostgreSQL/ROS 2）把集合并到 1,286 个不同入口，其中 1,165 个在镜像的 31,692 个定义内、即 31,691 个从 boot 运行的 3.68%；原始在 will。
- LTP 1975、kselftest 1976、真实应用 1950–1952、编译 2094、M10 1812、case 1/2/4、ROS2 2153、case 5 2360–2362 都是 phobos 时期的作业。Git 里有汇总和小 CSV，完整原始归档在 phobos 的 raw 目录。
- case 5 phobos 三臂的单窗口服务吞吐和尾延迟只在 phobos exports 里。
- **2472 的 producer 包**：producer 2474/2475 已在 Git（2,442 个成员、842 个运行时对象），但**0 个最终 IR**，所以 2472 的调用面无法从 Git 重新读出（`callback-release-20261124/analysis.md`，184a700a5d）。

will 上新测的有：stock 1395、第 8 项 1364/1372–1374、退役 1303–1416、第 24 项 1312–1338/1386、第 21 项（2317）、W1、case 2 agent、case 3 PREEMPT_RT（2009）、case 5 视图外臂、gVisor/VM（1540–1590，其 analysis 明写 will 16 CPU、与其他 lane 的 guest 并发）。11-27/28 又在 will 上加了一批，本节要一起读：case 5 gVisor 臂 2008 与 7.1.8 后回归 2306/2307（`gvisor-20261127`、`post718-20261128`）；上游 virtio 在线换上 2235 与 ext4 2259、双 PG 2251、高频切换 2273/2274（`upstream-live-20261128`）；更新流 2317 与固定版本流 2324（`update-stream-20261124/continuous-20261128`）。它们的 job 号与 11-23 的 virtio 十对（2324/2325）复用，引用时要连同 trial 号写。

W2（2211）与 W3（2228）的 job/arms 记录只写 2 GiB·4 vCPU·host CPU 0–3，**没有写主机名**，所以这两条不归入本节的 will 清单。

---

## 七、总表

| 项 | 状态 | 决定性数字 | 来源 |
|---|---|---|---|
| 1 整组件不同实现 | 部分 | virtio 10 对 0.983/0.995；ext4 10 对，AOT nginx 0.904；两 cgroup 2385/2400 功能通过；**11-28 起有一次可归因差别**：virtio 2235 p99 −0.482290 ms（−4.61%）、吞吐 +4.36%（KEEP），ext4 2259 −32.625 TPS（WITHDRAW） | virtio-ten-pairs（acd954a799），paired-aot-2397（4301a078e2），paired-native-2396（e30fbbb2b6），scoped-aot-2400（d54572b111），upstream-live-20261128（152d7924d0） |
| 2 case 决定性数字 | 部分 | case 1 7/7 对 0/7（绑定 PG 1,414.72/1,669.16 TPS）；case 4 994,872 响应 0 错、按请求代价 1.67/1.56（负收益），但整驱动在线换上 2235 测到 p99 −4.61% / 吞吐 +4.36%（KEEP）；case 3 有计时（PREEMPT_RT 超期 20/18,555 vs Native 143/18,849）；case 5 有 gVisor 容器臂（2008：容器 637.83 对 Native 视图外 8,778.70 = 0.073）、verified 视图 0.676（1622）、VM 对照与 7.1.8 后回归（内外都 FAIL），3 个 CVE 仍缺 | 第二节；`will-20261127/preempt-rt.md`（4c0229a235）；`gvisor-vm-20261124`（048ec1cdf0）；`gvisor-20261127`（370426148f）；`post718-20261128`（bc5b2614b7） |
| 3 原版基线 | 完成（只留 stock 表） | stock（1395）四负载各 10 臂：nginx 43,550.24 req/s、PG 3,469.48 TPS、Redis GET 37,343.40/s、SET 31,577.1、libbpf 编译 6.2060187345 s。**三方对照表按 operator 11-29 01:57 不做**，1950–1952 原始数据不再寻找 | results-1395（309f2d6670），`three-way-20261128.md` |
| 4 verify 数字 | 完成（有旧镜像问题） | 66.2–70.0% | numbers.tex，eval.tex |
| 5 LTP/kselftest | 完成 | 214/214，125/125 | e345a1a264，f65ca35e26 |
| 6 执行计数 | 部分 | 下界 996（2303），与最终镜像四个计数臂（495/254/200/24）并集 **1,286 个不同入口**、其中 1,165 个在 31,692 个定义内、占 31,691 个运行定义的 3.68% | item7（10c8e95a68），retirement-20261125.md 第 4 节（b6d4eaf4eb） |
| 7 零检查代价 | 部分 | 静态直接调用；规则 0/1/16 是噪声 | 6a5e88c459，59bd8d1644 |
| 8 切换停顿 | 部分 | M10 发布 13.3 ms、间隔最大 111 ms；更新系统调用中位/最大 0.0327–0.0595 ms（virtio、ext4 2471 三次；2259 与 2317 更高，逐条见 §五 9）；Native 冷发布 17.8 s；**11-28 补整组件**：virtio 100 次更新逐次最大响应间隔 10.935/26.446/51.933 ms（min/中位/max），ext4 十次更新 PG 间隔 107.054–1,115.719 ms、HTTP 9.220–29.923 ms；冷发布仍是整个 loader（141.2 s / 1,034.9 s 括号，非原子切换） | 2ed81a3d1a，acd954a799，9644c7d158，b5d78b99c3，152d7924d0 |
| 9 体积内存 | 部分 | bzImage 1.335 倍；MemTotal 差 15,128 KiB；启动后 MemAvailable 差 17,456 KiB、Slab 差 78 KiB（nginx 十臂中位）；ext4 整版本 JIT **24,425,202 B / memlock 14,872,576 B**；只保留存地址可达的 381 个程序后 **17,309,535 B（−7,115,667）/ memlock 9,465,856 B（−5,406,720）** | final-image-footprint（2ed81a3d1a），retirement-20261125.md §1（a21368e553） |
| 10 A–F | 部分 | A 306/B 829/C 1,529/D 1,529/E 247/F unknown（2,089 个样本） | 04-log15（8e06b96e1e） |
| 11 并发压力 | 完成 | 切换臂 Native 816,749 / AOT 656,769 个完整双函数操作，混用 0（有限窗口插桩）；固定版本臂另一对：774,870 / 630,265；未完成选中工作 96 / 118 | 1372/1374（`high-frequency-20261123`）、1364/1373 |
| 12 103 对修复 | 结论为负（84 对已成判定、19 对未定） | 1 对"修复前拒、修复后收"且不作检出证据（103 对里 **66 双拒、17 双过、1 反转、19 未定**；11-29 三次重放：mapped 34/11/0，batch 62/17/1，offline 66/17/1，cf5f3beebd。**103 对内部的那 1 个翻转是 60 `__check_buffer_access`，记录标 `correspondence=FILE_UNCHANGED`、`changed_hunk=0`；另一套 40 对内存安全集与 103 对不重叠，其中 MS010 `647b81ddefc6` 也翻转**）。**两个不同的"102"**：位点溯源检查器（41ddf9dc73）按"改动的行是否被走到"分 103 对，只有 1 对零变化、其余 102 对前提未闭；隔离判定（defect-pairs-20261128）按三次重放是 19 对未定、38/206 槽无终局判定——两者问的不是同一件事 | 751766b3f0，41ddf9dc73，11398c714f |
| RQ1 | 部分 | 同 4、5、6 | — |
| RQ2 | 部分 | 同 1 第 1 行；策略四条跑到计时（W2、W3、mballoc 为负；2303 共存为正）；更新流 2317/2324 在线跑通（91.67% / 43.04%），virtio 2235 KEEP | 2214b99ea4，7508b77419，5b213534b9，f79647c6ac，152d7924d0，693995ca44，93d11219ec |
| RQ3 | 完成（功能） | M10 16 阶段；2385/2400；都是 trusted、不计时，2400 写明没有证明 peer 零执行（2235 的 peer 是同一全局版本下的第二个接口，同向） | efaa31d86b，d54572b111 |
| RQ4 | 部分 | 混用 0；退役带组件 14 次关账启动 8 败（AOT 8: 4/4，Native 6: 2/4），但**不替换组件的十次对照 10/10 通过、0 guest OOM**（a21368e553），所以失败来自已发布图集的内存压力；释放代码派发观测 0；冻结释放路径的缺口仍未修 | will-20261124/*-held-*（9fa0b56076），retirement-20261125.md（a21368e553） |
| RQ5 | 部分 | ext4 Native 12.6%（106/842）、AOT 11.8%（99/842），virtio 21/101（20.8%）；AOT 分层 1720 的 99 个 verified 全被普通 verifier 收进（c83292f1b4）；28 个合法改动 12 接受 / 11 拒 / 5 open，其中拒的 11 个是 9 个 stock 拒绝 + 2 个源协议发现（不是 11 个误拒）；103 对里 0 个翻转 | upstream-packages-20261124（d4929335bb，523c73225d），retirement-20261125.md §3（c83292f1b4） |
| RQ6 | 部分 | 真实应用代价 1.014–1.142（numbers.tex，phobos 共享主机）；安静主机 120 臂同轮次三臂：nginx Native/stock 0.7803、AOT/stock 0.6275（AOT/Native 0.8066）；PG 0.5325 / 0.5049（AOT/Native 0.9426）（3fc22b9429） | numbers.tex，quiet-host-20261124（3fc22b9429） |
| RQ7 | 部分 | 见第二节 | — |
| Case 1 | 部分 | 7/7 对 0/7；PostgreSQL 绑定 1414.72/1669.16 TPS | final-20261122，summary.md（1b94a0d705） |
| Case 2 | 部分 | 检查器 10/10 拒绝；按 9b2312e512 重判后 **5 组 kept**（1623/1794/1860/1875/1921），中位 −1.708 / −0.652 / −16.950 / −0.177 s；首个 kept 收益 1623，距 producer 1452 共 25,777.788270558 s；tcp_poll 中位 −87.8 ms 但 verified 0；全内核构建环：7 提案 5 拒 2 撤回，冷读填充提案五对 **+32.286604292 s（比 1.1329）撤回**（3a15573aa1），首个 clockevents 五对仍未计时 | will-agent-20261124（d06a80de48）、case2-result.md（78289b0587）、linux-kernel-agent-20261127/analysis.md（b86656c76d）、9b2312e512 |
| Case 3 | 部分 | 超限比 1.662，19/20；PREEMPT_RT 对照已跑（超期 0.108% vs Native 0.759%），作用域臂**已执行但未完成**（2388 的递归锁修复后 2391 跑到 Native `__rmqueue_pcplist+0x7eb`；2329 重试同一处；11-29 01:50 的 head 摘除修复臂 2435 也 panic，02:14 定位为 `pgd_list`−8 的跨链碰撞——0 个完成臂、无计时） | ros2-scoped（10c8e95a68），will-20261127/preempt-rt.md（4c0229a235） |
| Case 4 | 部分 | 按请求：完整请求代价 1.672/1.559（负收益），但**两类 URI 共存 2303 KEEP**（选中 +58,616.10 req/s、其他 +12,645.91，固定两类负载）；整驱动在线换上 2235：p99 −0.482290 ms / −4.61%、吞吐 +4.36%（KEEP）；ext4 在线 2259 −32.6 TPS（WITHDRAW） | request-http（e041b5c002、93d11219ec），upstream-live-20261128（152d7924d0） |
| Case 5 | 部分 | 静态 61.7%（1,368/2,218）；容器相对 Native 视图外：gVisor 0.073（2008 的 637.83 对 1618 的 8,778.70）、verified 视图 0.676（1622）；视图内臂 1674：nginx 为 native 的 69.9%、PG 93.3%，视图本身（同镜像 aot-out → 视图内）nginx −10.9%、PG +3.8%、**1674 那次运行的 26/26 程序退出码相同（另一组 2368/2369 的 `tstamp` 程序则 cleared→kept，见下）**；容器/peer 逐臂比值 gVisor 0.038–0.059、stock VM 0.895–1.150、Native 对照 0.723–1.286；phobos 三臂 2360–2362 的视图内 1,368 次加载全 trusted；7.1.8 后 memfd 回归内外都 FAIL；**视图内外的 `tstamp` 程序不同（`RESULT` cleared→kept，三臂对照证明唯一变化输入是发布的 `timestamp_truncate` 体，8412396e79、45ea027319）**；3 个 CVE 仍缺 | case5-verified-view（ddecdcdb79）；gvisor-20261127（370426148f）；gvisor-vm-20261124（048ec1cdf0）；post718-20261128（bc5b2614b7） |

---

## 七·五、operator 2026-11-29 01:45 的两问（针对本节各"还缺"清单的汇总）

operator：「还有啥 osdi 需要的 case 还没做? 是不是有啥在一直重新跑不必要的? 跑之前没检查?」

**还没做的 case（本节与 §二 的"还缺"去重后共 9 条）**：①namei `select_portal` 的 SELECT_TARGET 分支映射（HIDE 分支已在 1727 跑成作用域二分；§八 1、第 23 项）；②case 3 的共享 vs 作用域对比臂与完整延迟分布（作用域臂已执行、0 完成）；③case 5 的 3 个 CVE 复现程序（不只是没跑：钉住内核 `copy_up.c:1152-1154` 已对未映射 uid/gid 返回 `-EOVERFLOW`，1804 上也找不到 case 5 的 guest runner，见 §二 case 5 的"还缺"）；④c642 上一个可归因的逐调用代价（普通直调 vs 规则分派 vs 规则数 1/16，§三 RQ6）；⑤stock 侧同负载的 Slab/MemAvailable（§三 内存项；这是**内存**三方，与 operator 01:57 不做的**吞吐**三方对照表是两件事）、每多一组合/作用域的内存、holder 跨 boot 累计；⑥`F` 与全体 unknown 的拆分、关掉某选项的反事实（§五 10）；⑦任意组件"能抓到真实 bug"的正面数字（§五 11）；⑧c642 上 peer 相对整机配置的配对数字（§二 case 2）；⑨**系统调用/LLVM/npm 上**的真实 agent 任务时间、BPF token 与 microVM 对照（§二 case 2）——Linux 全内核构建这条路 11-29 已有三个结案（冷读填充 +32.286604292 s、匿名映射 +32.878661572 s，都 WITHDRAW；`__x64_sys_brk` INCOMPLETE），所以现在缺的是**前者这几类工作负载**，不是"没有任务时间"。

**coordinator 2026-11-29 01:50 的硬性要求**（`docs/user-instruction.md`，149a44f7be）：“before any queued guest job, run its existing dry-run or prepare path on the host and submit only when that passes; name in the record what each new run changes against the previous one.” 即排队前先在 host 上跑既有 dry-run/prepare、通过才提交，并在记录里写明这次相对上一次改了什么。DATA lane 不跑 guest 作业，此条对 DATA 的约束是**只引用已按此提交的运行**。

**明确不再算缺口的**：原版 Linux 三方对照表（operator 01:57，见 §一 3、§七 3）——只留 1395 stock 表。

**重复跑的证据**：VERIFY lane 在 2026-11-29 明确写了做法——不做"未改动臂的重放"，每轮 guest 前先跑 dry-run（2435 提交前 40 份 plan / 4 份 preview / 14 份 shell 全过），且"第二轮 guest 需要具名组件修复 + 已有 host 准备；不再排观察重放"（`ros2-qualify-native-r3-fault.md` 第 2947–2951、2985–2990 行）。已发生的重复都在换机制而非换等待：2329 是 2391 之后同一处的重试、2358 换观察器种子、2414 换可变 ioctl 缓冲、2421 换 pgd 读取。**没有记录显示"未检查就重跑同一臂"**。

## 八、最可能导致拒稿的五个缺口，以及能补上的运行

1. **"任何组件，包括策略和系统调用，都能换成真正不同的实现"只有 ext4 和 virtio 的小版本升级，而且测不出可归因的差别（11-28 后：virtio 有了一次归因差别；策略跑到计时四条，三条为负、一条共存为正）。**
   已补：
   - virtio-net 整驱动在线换上 2235 测到 **p99 −0.482290 ms（−4.61%）/ 吞吐 +4.36%**（152d7924d0，trusted 101）；
   - 策略四条都跑了：W2 Agent Workspaces 的 Overlay 替换（五对）+5.768835522 s 中位（WITHDRAW）、W3 Bazel action +10.45%（WITHDRAW）、ext4 mballoc 按文件分配（**首轮十格** incomplete；修 runner 后 2261 五对完成，scan −93.107 ms / TPS −18.032753，693995ca44）、case 4 两类 URI 共存 2303（**KEEP**，+58,616.10 / +12,645.91 req/s，93d11219ec——但这是"选择 + 共存"，不是"新策略实现"）。
   系统调用部分**已跑**（`namei-policy-20261124/analysis.md` §"The whiteout observation, measured"，1727，b3d3da35ad）：把 namei_ext 的 HIDE 策略写成 `lookup_fast` 的新版本、按 cgroup 发布到 `case4-database`，同一 guest 同一时刻 database 作用域对 `deleted.txt` 返回 ENOENT（rc 1）、build 作用域看到文件（rc 0），不发布时两个作用域都看到文件——**这是"发布导致"的单 guest 二分结果**。三处限制也照记录写：那次 ratio 表（nginx 1.84× / redis SET 2.06× / GET 1.65× / pgbench 2.10×）来自同窗口两次不同启动、**不作因果**；item 19 对 provider 版仍 open（68 待定、0 失败）；readdir 隐藏与 `lookup_one_qstr_excl`（unlink/mkdir/rename）路径未写版本。
   仍缺：从 `select_portal` 这类需要注册目标的策略到无注册表内核的映射（HIDE 分支不需要目标，SELECT_TARGET 分支需要）。补跑：用 agent_workspace 负载跑 Native/AOT 各 10 对，同时跑一个 peer cgroup 用原版，并和 namei_ext 的钩子版对照，报告查找密集负载的吞吐差别。~~如果时间允许，再加 P1 ext4 mballoc 按 cgroup 的策略，报告 PostgreSQL 长跑后的碎片和吞吐。~~ **已跑（2261，693995ca44）**：五对 scan 中位 −93.107 ms、TPS 中位 −18.032753，两项都 WITHDRAW；十格队列终局 incomplete。所以这块不是"待跑"，是"跑完为负"。
2. **性能没有原版基线，全部在争用的共享主机上测。**
   补跑（已执行，结论见 §七 第 3 项）：`quiet-host-20261124/config.json` 的四条三臂命令（stock→Native→AOT，各 10 轮，共 120 臂）在 will 上用 `--quiet-lock` 跑过一遍；quiet 标记只是本 lane 声明，其他 lane 的 guest 仍可与它重叠（cycle 0 就被 1638 挤过，Redis 因此重跑 1646），并补跑 ext4 Native 同一次启动的 11 段。**论文表只留 stock 那一份**（§七 第 3 项；operator 2026-11-29 01:57 说三方对照表"并不需要"），AOT/stock、Native/stock 这类比值在安静主机三臂里确有（nginx 0.6275 / 0.7803、PG 0.5049 / 0.5325），但**不进那张表**，只作旁证。
3. **case 3、case 5 的决定性数字是空的，case 2 没有真实 agent 的收益（11-27/28 已补上一半）。**
   已补：
   - case 3：PREEMPT_RT 对照已跑（作业 2009，`will-20261127/preempt-rt.md`，4c0229a235）——超期 20/18,555（0.108%）对 Native 对照 143/18,849（0.759%）；三次运行主机负载与内核都不同，只作参照。
   - case 2：按 9b2312e512 重判 30 个构建提交，5 组 kept，首个 kept 收益 1623 距 producer 1452 共 25,777.788270558 s（78289b0587）；tcp_poll −87.8 ms 但 verified 0。
   - case 5：runsc 与 stock-kernel VM 两臂已跑（`gvisor-vm-20261124`，048ec1cdf0；VM 是同一 guest 内同一容器，非双 VM 部署），容器/peer 请求率比（逐臂，不是跨臂配对）：gVisor 六臂 0.038 / 0.052 / 0.051 / 0.044 / 0.052 / 0.059，stock VM 0.895 / 1.150 / 0.918 / 0.985 / 0.917，Native 对照 1.071 / 0.772 / 0.960 / 0.723 / 1.286 / 1.032；常被引的 0.051 / 0.918 / 0.996 只是各自的其中一个臂。
   仍缺：
   - case 3 的共享配置臂与 per-process 作用域臂。**11-29 更新**：阻塞点不再是 `ebpfos_ptview_bind` 发布故障。2388 定位到调用方自取 `mmap_lock` 后再调进仍自取它的冻结 Native bind（同一非递归 rwsem 递归获取）；2391 用修复后的组件闭包（`ptview_bind`、`mm_retain` 作为定义、调用方只保留一对 `down_write/up_write`）真正执行到 Native `__rmqueue_pcplist+0x7eb`，故障栈里是编译后的 `ptview_bind+0x2a6` / `rule_bind_view+0x154`，越过了递归锁；**但分配仍摘除 poison 节点，无完成臂、无最终回执**，记录写明"组件闭包被执行不等于分配器修复"、loop 窗口不是测量（`ros2-qualify-native-r3-fault.md`，e33efb7787、252709800f）。**11-29 01:50 的 head 摘除修复臂（2435）也 panic**：`__get_pfnblock_flags_mask+0x44`，栈为 RCU softirq 排空被 RCU 释放的表页；02:14 定位到具体身份——非页描述符是 `pgd_list` 减 8（R12 = `pgd_list`、RBP = 其减 8，`ptdesc.pt_list` 与 `page.pcp_list` 在偏移 8 重叠）；02:42 的 2453 重犯同一处（666.812 s、返回 1、无完成臂），而机器码查明"只换 helper 文本"改不到调用者的原因：`CONFIG_LTO_CLANG_FULL` 下 `bpf_operations_visit_changes+0x48..0x6b` 已把旧 `ebpfos_ptview_pointer_change` 内联、直接调 visitor 寄存器，需把 `bpf_operations_visit_changes` 本身作为根来换。仍无完成臂、无计时（f6ce31f7bb、cca5c07be1、a59eb675f2）。所以仍缺的是最初那个 PCP 畸形写入（head 摘除只修了传播、没移开阻塞点），以及任何一条完成的作用域臂性能；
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
   - 真实修复的判定改成按"类型判定的槽位"计：103 对里两端都拒 **66**、两端都过 17、**1 个"拒→过"**（**11-29 三次重推，原记 26**：mapped 34/11/0（b8105f82eb）、batch 62/17/1（41c2b9fabd）、offline 66/17/1（cf5f3beebd），最后 19 对未定；11-28 原分组是 66 对至少一侧未定：基础设施/基础设施 28、无记录 22、不完整 5、拒/基础设施 9、基础设施/拒 1、不完整/拒 1）；换成 **206 个版本槽**口径：11-28 原记 63 拒 / 22 verified / 66 基础设施 / 44 无记录 / 11 未完成 = 121 个无终局判定，batch 重放后 46、offline 重放（cf5f3beebd）后是 **38** 个未定。**另有一套 40 对内存安全集，与这 103 对不重叠**：它按上游 OOB/null/freed-pointer 证据选、不是按 verifier 结果选，其中 **1 个"旧拒→新过"**——MS010 `tcp_sk_exit_batch`（上游 `647b81ddefc6`，`net/ipv4/tcp_ipv4.c`；补丁保留在 `memory-safety-fixes-20261127/discovery/647b81ddefc6364290e67bf33c89d54971f8995e.patch.gz`；292a673a6e），所以两个集合各有一个翻转，103 对内那个（60 号）连 hunk 对应都没建立。两套分母不可互换（defect-pairs-20261128，11398c714f）；40 对内存安全集里"旧拒新过"1 对（MS010），但记录写明该对的缺陷位置不是修复针对的并发 UAF，故不算针对性检出（292a673a6e）。
   仍缺：
   - 在 safety 和 eval 里按类别写出这 11 个拒绝（9 个 stock 拒绝的类别，2 个源协议发现要单列）；
   - ~~case 4 或 case 2 的 verified 层发布。~~ **11-27/28 已满足**：case 2 的全内核构建环候选**实际加载 verified 1 / trusted 0**，并发布/恢复 1 个入口、错误 0（2060 的五个候选、2069 的 word8 五臂、2073 都是这样；`linux-kernel-agent-20261127/analysis.md`，b86656c76d）。但注意：**verified 层不等于有收益**——2060 memset 中位 +19.257882332 s、word8 +7.360024626 s，都按预写规则 WITHDRAW；1921 的 −0.176892355 s KEEP 也是五候选 verified 1/trusted 0。所以"case 2 有 verified 层发布"成立、"verified 层带来更好结果"不成立。

## 2026-11-25 22:10 UTC 状态（coordinator，按审稿人十二项逐条对照已推送的结果）

读法：下表是 11-25 22:10 的快照。带"11-28"或具名 job 的括号是本 lane 后来补的旁注，标出该格在 11-27/28 被哪次运行更新或限定；旁注不改快照本身的状态判断。

| 项 | 状态 | 依据 |
|---|---|---|
| 1 真正不同的实现在应用运行时换上，并测出差别 | 文件系统、驱动、策略、系统调用四类都有运行证据 | ext4、virtio-net 整体换成上游另一版本，同一次启动内比值 0.94–1.04；第 21 项真实更新流 14 个上游改动 12 个在线换上、10 个完整撤回，换上停顿中位 87 ms（2d3b0a5bf7）；P1 块分配策略两次独立运行（1675、1680）extent 变化一致，数据文件 106→68、WAL 19→13，硬件见证确认执行（df4a689910）；路径查找系统调用组件按作用域生效，同一时刻 database 作用域 ENOENT、build 作用域看到文件（1727，b3d3da35ad）；case 3 整机换上调度和定时器代码，控制环超期 0.76%→0.13%（1725 对 1704） |
| 2 五个用例的决定性数字 | case 1、3、4、5 有数，case 2 有完整闭环结论 | case 1：最终镜像 Wine64 只给选中进程放开、调试版 0.959/1.018、注入损坏被抓（experiments/case1-per-process-config/summary.md）；case 2：按 9b2312e512 重判后 **5 组 kept**（1623/1794/1860/1875/1921，78289b0587），首个 kept 收益 25,777.788270558 s；case 3：PREEMPT_RT 超期 20/18,555（0.108%）对 Native 对照 143/18,849（0.759%）、Native 全局臂 20/15,394（0.130%）（4c0229a235），per-process 作用域臂仍被 `ebpfos_ptview_bind` 发布故障阻塞（fe05ea8655）；case 4：按请求定制的完整请求代价为基线的 1.672（Native）/1.559（AOT），其他请求 0.902/0.953，进出绑定中位 46–67 µs（request-http-20261123）；case 5：will 上 4,096 MiB 三臂的视图内臂（1674）释放 1,368 verified / 0 trusted，相对同一 AOT 镜像的视图外 nginx −10.9%、PostgreSQL +3.8%（记录判在噪声内），26/26 程序三臂退出码相同（0d8265f9c2）。will 上 verified 加载的臂有 1674 与 2307（2307 记录 1,368 verified / 0 trusted / 0 refused，bc5b2614b7）。**phobos 的 2,048 MiB 三臂（2360–2362）不同**：视图内 1,368 次加载全走 trusted，运行时没有 verified 语义（`view-20261123/analysis.md`），所以"视图内只用 verified"不能说成 phobos 也做到了 |
| 3 原版 Linux 基线和真实应用 | 完成（只留 stock 表） | stock 1395 四负载各 10 臂（309f2d6670）；三方对照表按 operator 11-29 01:57 不做。旁证：第 26 项安静主机 120 臂（3fc22b9429）nginx Native/原版 0.782、AOT/原版 0.627，PostgreSQL 0.530、0.503，Redis GET 0.888，编译 0.873、0.922 |
| 4 verify 一节重写 | 暂停 | operator："不需要花时间改论文."；数字在 docs/evaluation.md |
| 5 最终镜像上的 LTP/kselftest | 完成 | LTP 214、kselftest 125 与 Native 一致 |
| 6 执行过的函数数 | 下界 996；连同最终镜像四个计数臂并集 1,286（3.68% of the 31,691 that run from boot; 1,165 of 31,692 definitions） | 原始数据在离线的 phobos-vt；计数臂在 will（b6d4eaf4eb）；operator："跑完一遍不允许跑第二遍" |
| 7 零检查微基准 | 不做 | operator："要做到真实的应用, 不要跑 micro 了"；反汇编核对完成（6a5e88c459） |
| 8 切换停顿 | 完成 | 发布中位 13.30 ms（efaa31d86b）；更新流换上中位 87 ms、撤回中位 0.24 ms |
| 9 体积和内存 | 完成 | 规则代价（59bd8d1644）；保留旧版本 JIT 24.4 MB，只保留存地址程序后 17.3 MB（a8d4868a33） |
| 10 A–F 统计 | 完成 | 8e06b96e1e，C 与 D 总是同时出现（af535c38e1） |
| 11 并发高频切换 | 完成 | 每臂 4,000 次切换，混用 0；退役：不替换组件的对照 **10 次 10 过**（a21368e553），0 条 guest OOM；boot 间散布 2.0× HTTP（354–707） |
| 12 103 对真实修复 | 有结果 | 三次重放后两端都拒 66、两端都过 17、1 对"拒→过"（60 `__check_buffer_access`，`correspondence=FILE_UNCHANGED`，不作检出证据）、19 对未定，38/206 槽无终局判定，fully_decided 84（defect-pairs-20261128，b8105f82eb → 41c2b9fabd → cf5f3beebd）；另有与本集不相交的 40 对内存安全集旧拒新过 1（MS010，292a673a6e） |

另：AOT ext4 分层替换完成（1720，c83292f1b4），99 个 verified、743 个 trusted 按请求加载，800/800 入口换上并恢复。

---

## 2026-11-27 / 11-28 结果（DATA，逐条一个记录、一个作业、一个提交；只写记录里有的）

读法同前：每条一行，数字取自括号里的记录文件，提交是本仓里发布该记录的提交。没写“配对”的就是单次或并列窗口，不能当因果比值。

| 项 | 记录与提交 | 数字 |
|---|---|---|
| case 1 Redis 内核 GET r2（2097） | experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md（364b9e50cc） | 五对，GET 吞吐差中位 **+2,901.23 req/s**，p99 差中位 **−0.072 ms**，按预写中位规则 **KEEP**；trusted 2 / verified 0，发布恢复 2/2，值不符 0 |
| case 1 Redis 修正 GET 组（2144） | 同上，`cohort-2144` | 五对，GET 差中位 **+50,327.46 req/s**（配对相对 +144.9179%），p99 差中位 **−2.016 ms**，**KEEP**；对照 34,728–36,645、候选 83,285–88,834 GET/s；36 字节 GET、16 字节 key、256 字节 value、DB0 |
| case 1 nginx 静态 GET（2159） | experiments/usecases/uc1-specialized/nginx-http-20261128/analysis.md（f9753fde9b） | 差中位 **+60,099.85 req/s**（+473.2273%），p99 差中位 **−5.542 ms**（−19.7871%），**KEEP**；pair 2 的 p99 反而 +49.9 ms。2159 的 pair-02 stock 臂在 drain reader 里以 ESRCH 失败，续跑 2162 复用九臂、只重跑该 stock 臂（修复 6016cfcd86） |
| case 1 nginx 运行中切换（2177） | experiments/usecases/uc1-specialized/live-combinations-20261128/analysis.md（89fd5a9a95） | 同一客户端连续 91 s，前/中/后 **27,437.886 / 216,307.230 / 31,922.590 req/s**，p99 6.371 / 0.1775 / 6.2515 ms；入口发布/撤回 38.692830 / 3.923440 ms |
| case 1 Redis 运行中切换（2179） | 同上 | 28,535.866 / **19,956.482** / 28,854.650 GET/s（中段还要承担表填充与完整性读取）；中段 p99 4.395 ms；入口发布/撤回 **24.115259 / 0.278576 ms** |
| case 1 双实例同 guest（2180） | 同上 | 6379 已发布 24,035.345 GET/s、每秒 p99 中位 12.755 ms；6380 未发布 5,378.495 GET/s、13.639 ms。同 guest 共享 CPU，**不是配对速度比** |
| 审稿项 1 上游 virtio-net 在线换上（2235） | experiments/final-real-applications/upstream-live-20261128/analysis.md（152d7924d0） | **KEEP**：五对不重叠窗口的选中 HTTP p99 差（上游−基线）中位 **−0.482290 ms**；trusted 101 / verified 0；入口 96/96、操作表 6/6、错误 0；5 个 init/hotplug 无驻留绑定；load1 7.74–18.19 |
| 审稿项 1 上游 ext4（2259） | …/upstream-live-20261128/ext4-2259/interpretation.md（152d7924d0） | **WITHDRAW**：五对 TPS 差 +234.03 / −32.63 / −99.99 / −3.30 / −35.62，中位 **−32.625 TPS**（配对相对 −5.768%）；trusted 842，入口 800/800、操作表 36/36，0 错误 |
| 两个 PostgreSQL 组合同时跑（2251） | …/upstream-live-20261128/dual-pg-2251/interpretation.md（0b26b3fbba） | A=上游 / B=镜像 同时在线：中段 TPS **541.364003 / 553.063945**，p99 **142.917 / 132.297 ms**；ABI 稳定、pg_amcheck 0；A 的恢复窗口样本不完整，**不作因果判定** |
| 项 11 高频切换（2273/2274） | …/virtio-high-frequency-2273/interpretation.md（b5d78b99c3） | 101 段 / 100 次更新全部 rc 0，trusted 101；更新括号内最大响应间隔 min 10.935 / 中位 26.446 / max 51.933 ms；整段运行单客户端最大间隔 870.425 ms；控制器系统调用 0.029–0.511 ms（中位 0.051）；M10 四项保证对该包 **UNOBSERVED** |
| 项 11 带标记 M10（2285/2287） | …/m10-marked-2285/analysis.md（289645be97） | 104/104 阶段，body 不符 0，cgroup 命中 104/104 全匹配，AIO/timer 延迟完成 104/104 跨切换，104 次命中 0 次根派发；78 个已注水（0xcc）/26 个仍可执行；整段最大间隔 1,259.09 ms |
| 2472 释放修复（2295） | experiments/obligations/loader-side/callback-release-20261124/release-bootstrap-results/release-2294/run-2295/analysis.md（8c8199e2aa） | 修正后的释放闭包在 11 段 / 10 次迁移里发布恢复 **800/800 + 36/36**，11 个工作地址上 114 组加载器之后的三元组全部完整、0 不匹配（全部捕获事件 1025/3075 完整、0 未匹配/未解析）；800 个已发布候选仍在、42 个从清单消失；JIT 24,217,537 B / memlock 14,647,296 B；10 次 release 探针与 3 次 constructor/queue/execute 探针全部 EINVAL；**物理回收字节数未知** |
| case 2 提案 1875（libbpf 构建） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-result.md（78289b0587） | 五对 task time 差中位 **−16.950225115 s**，**KEEP**；按操作员记录 9b2312e512 的中位规则，qualifying 五组为 1623、1794、1860、1875、1921，首个 qualifying 收益为 1623，自 producer 1452 起 **25,777.788270558 s** |
| case 2 提案 1875（整内核构建） | …/linux-kernel-1875-plan.md（e63071434f） | 作业 2011：五对中位 **−1.573127 s**，对照中位构建 202.09 s（0.84%），**KEEP**；Linux-subtree 组 2010（约 1.1 s 构建）未保留 |
| case 3 PREEMPT_RT（2009） | experiments/perf/realtime/will-20261127/preempt-rt.md（4c0229a235） | Debian 官方 7.1.8 PREEMPT_RT：1000 µs 周期超期 **20/18,555（0.108%）**，p99 189.99 µs，完成间隔 p99 1.245 ms、最大 130.785 ms，缺 4,074 次，PG 962.42 TPS（p99 218.92），load1 3.41；对照 Native 1725：143/18,849（0.759%）、873.79 µs、3.782 ms、896.456 ms、265.19 TPS；与 1704（0.130%、258.29 µs、748.83 TPS）并列。**三臂各跑一次，不是配对** |
| case 4 按请求（2112–2118） | experiments/usecases/uc1-specialized/request-http-20261123/analysis.md（e041b5c002） | 994,872 个被测请求、字节不符 0；选中整请求代价/基线 **1.672（Native）/ 1.559（AOT）**，其他请求 0.902 / 0.953，通用 1.101 / 1.004；进出绑定中位 56.35 / 46.07 与 66.65 / 59.68 µs；2117/2118 四个选中窗口在 nginx 任务内全部命中、四个其他类窗口无命中 |
| case 4 按文件 mballoc（2261/2262） | experiments/usecases/mballoc-policy-20261124/pg-cohort-runnerfix-2261/interpretation.md（693995ca44） | **两项都 WITHDRAW**：scan 收益中位 **−93.107 ms**、TPS 收益中位 **−18.032753 TPS**（相对 −4.6769% / −2.3911%）；五对全新执行，复用既有 trusted r4 包、未编译；extent 16396 的 58→57 与 21→19 单列，不提升为应用 KEEP |
| case 5 隔离替代：gVisor 与 stock 内核 VM（1540–1590） | experiments/case5-verified-view/gvisor-vm-20261124/analysis.md、results.csv（048ec1cdf0） | 同一 runner、同一容器负载、同一窗口内比较容器与受信 peer（同二进制/配置/客户端）：**gVisor 6 窗**容器 68.69–109.98 req/s、p99 1,570–1,870 ms、每窗 19–56 次超时，容器/peer 请求比 **0.038–0.059（中位 0.051）**；**stock VM 5 窗**容器 1,742.95–3,056.74 req/s、p99 88.68–137.26 ms、**超时 0**，比值 0.895–1.150（中位 0.918）；**Native 对照 6 窗** 376.95–866.86 req/s、p99 1,030–1,640 ms，比值 0.723–1.286。相对 Native 对照均值：gVisor 容器吞吐 **0.113–0.181**、peer 1.99–3.90×、PG 1.03–1.61×；stock VM 容器 **2.86–5.02×**、peer 2.71–5.10×、PG 9.73–21.84×——**这是内核差别**（stock 配置有 HYPERVISOR_GUEST/PARAVIRT/KVM_GUEST/PARAVIRT_SPINLOCKS/PARAVIRT_CLOCK，报告 0.685–0.798 steal，Native 无 steal 记账），不是隔离代价。内存：gVisor sandbox 约 +55 MiB/容器，整 guest qemu 峰值 539,332/556,484/454,140 KiB；gVisor 启动约 10 s。每臂一个争用窗口、轮次交错，**绝对数带主机争用**；gVisor 用 hostinet，netstack 与 KVM 平台未跑 |
| case 5 gVisor（2008） | experiments/case5-verified-view/gvisor-20261127/analysis.md（370426148f） | 不可信 nginx 在 gVisor 下 **637.83 req/s**（原生 8,778.70 的 0.073；verified 视图是它的 9.30 倍），p99 76.72 ms；可信 peer 18,021.86 req/s / 755.28 TPS；完整性 0/0/0 与 pg failed tx 0；mseal_test 0→4、map_populate 0→1、madv_populate 1→4 是 gVisor 下不同的项（各跑一次，非配对） |
| W2 Agent Workspaces 的 Overlay 替换（2211） | experiments/usecases/namei-policy-20261124/agent-workspace/analysis.md（8e8b6431d1；路径在 namei-policy 下、内容是 namespace/OverlayFS 视图） | **WITHDRAW**：五对差值 +10.003 / −10.346 / +10.579 / −6.068 / +5.769 s，中位 **+5.769 s**；每对第一臂都更慢，保留为顺序关联；trusted 2、发布恢复 2/2；十个 ELF 的 SHA256 全为 `3360723d…`；load1 3.71–5.71 |
| W3 build-action（2228） | experiments/usecases/build-action-20261128/analysis.md（14f169a4f8） | **WITHDRAW**：2048 输入主指标差值中位 **+395.4216465 ms（+10.4500506%）**；20 臂全部通过；10 次 trusted 2 / 发布恢复 2/2、错误 0；10 次 4096 容量探针全部回收 |

### 同两天、prompt 名单之外已发布的记录（DATA 补，同一读法）

上一张表按 prompt 点名的 19 项写；11-27/28 另有这些已推送的记录，同样一行一条，未合并进上面的数字。

| 项 | 记录与提交 | 数字 |
|---|---|---|
| case 1 Redis 系统调用快捷路径（2107） | experiments/usecases/uc1-specialized/redis-syscall-shortcut-20261127/analysis.md（f1b6ec48a5） | 五对：GET 差 −563.15 / −1814.89 / +1822.13 / +301.31 / +4.74 req/s，中位 **+4.74**；GET p99 中位 **0 ms**；SET 差中位 **−505.34 req/s**、SET p99 中位 +0.008 ms。预写规则**按操作逐项判**：GET keep、SET withdraw，组件混合，保留与否归协调者。100000 键快照与二进制哨兵全一致，0 错值；五候选 trusted 2 / verified 0、发布恢复 2/2、错误 0 |
| case 1 Redis 已建立连接接管（2187） | …/redis-tcp-20261127/live-takeover/analysis.md（2d2d5b7b85） | 32 个负载源端口全部命中 origin=established_receive，405,780 次内核回复；7 条因 cache_miss、25 条因撤回交回 Redis；三段名义吞吐 22,233.922 / 16,823.840 / 22,163.925 GET/s，p99 中位 4.111 / 12.063 / 3.759 ms；入口事务 50.964805 ms；trusted 3 / 发布恢复 3/3、错误 0 |
| case 1 Redis 双实例原因（2188） | 同上 | 6379 的 32 个负载端口全部匹配 accept 事件，**最终全部因 cache_miss 交回**，共 1,776,168 次内核回复；4 种 miss 键均不在安装的 99,997 键缓存里。给出每连接原因，不倒填 2180 的原因 |
| case 4 两类 HTTP 请求共存（2303） | …/request-http-20261123/cohort-2303/analysis.md（93d11219ec） | 五对：选中类中位差 **+58,616.10 req/s**（配对百分比中位 +296.6018%），选中 p99 中位差 −1.000 ms，**KEEP**；**其他类**中位差 +12,645.91 req/s、p99 −0.070 ms（逐对 −0.070/+1.330/−0.240/+0.100/−0.480）；五候选 trusted 2 / 发布恢复 2/2；load1 3.51–13.73。别处增益来自固定两类负载下的共存，不是任意文件的加速 |
| case 5 7.1.8 后文件位置回归（2306/2307） | experiments/case5-verified-view/post718-20261128/analysis.md（bc5b2614b7）、outside-2306/analysis.md（c33c24bf2a） | 同一上游 selftest 在冻结 AOT 镜像上视图外/视图内各跑一次，**两处都 FAIL**：shared_write 文件大小 98,836 / 116,828 B、shared_read 最终偏移 165,200 / 205,348 B，期望均 262,144 B；TAP 0 pass / 2 fail / 0 skip。视图内实际加载 1368 verified，发布恢复 1334/1334、错误 0。两臂单次运行：nginx 11,433.44 / 8,288.99 req/s、PG 762.466072 / 695.783540 TPS，load1 8.46 / 10.88。字节损失差异是竞争结果，**不是视图收益指标** |
| case 2 提案 1794（libbpf） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/next5-idmap-inline/cohort-1794/analysis.md（374f3f3346） | 五对中位 **−1.708308873 s**（对照中位 65.463567180 s 的 −2.610%），按 9b2312e512 的 KEEP |
| case 2 提案 1860（current_time 查询位） | …/next9-time/analysis.md（374f3f3346） | 五对差 −0.652358035 / +27.935148469 / −10.613190813 / −6.977719676 / +1.069599533 s，中位 **−0.652358035 s**，**KEPT**（pair 01、04 更慢保留，无否决）；先前撤回被取代、未重跑；10 臂 16 个标量状态全 0；候选发布恢复 1/1、错误 0 |
| case 2 提案 1921（percpu_counter 双侧阈值） | …/next12-counter-two-sided/analysis.md（78289b0587） | 五对差 −23.682980207 / +28.562804560 / −9.216862515 / +38.473939886 / −0.176892355 s，中位 **−0.176892355 s**，**KEEP**；10 臂 16 个返回码全 0，五候选 verified 1 / 发布恢复 1/1、错误 0；nginx 超时 128/144 保留；末臂 load1 16.18、run-queue wait 3,331,112.93 ms |
| item 12 上游内存安全修复 40 对（MS031 等） | experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/analysis.md（292a673a6e） | 修复 `patch --batch` 的 `-R` 方向缺陷后，40 对共 80 个半边：**普通拒绝 66 / 普通通过 9 / 符号解析失败 2 / 生产失败 3**；成对：两端都拒 32、两端都过 4、**旧拒新过 1**、旧过新拒 0、两端基础设施失败 1、生产不完整 2。MS031（ext4_group_desc_csum）预检旧新**两端都通过**（83/82 条指令），即不是检出的上游缺陷 |
| 块完成路径（1992/1993/2003 收尾） | …/uc1-specialized/block-index-20261127/analysis.md（c1a20a8413） | 三条限制具名关闭：请求来源作用域（IRQ 走全局 init_mm、BLK_CGROUP 未启用）、`request_queue.mq_ops`→`blk_mq_ops.complete` 缺对象 resolver/install 与寿命、`CONFIG_IO_URING` 未启用（三个 Native 系统调用为 ENOSYS）。guest oracle 4096 查询 0 值错。**未产生候选、未发布、未计时**，原五对未消耗 |
| W2/W3 源码准备与存储缺口 | experiments/usecases/cross-component-policies-20261124/analysis.md（f69e5a2e0f） | 联合改写所需源码用户已列出；W2 的请求截止时间策略缺动态 owner 输入（现存 static-global 与 cached-owner-slot 机制都不提供），W3 的租户 NUMA 放置在这个 UMA 内核里不可测。源码/存储结论，无运行数字 |
| 103 对修复的分组重核（defect 20261128） | experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/analysis.md（11398c714f） | 11-28 的读数：103 对里两端都拒 **26**、两端都过 **11**，其余 66 对至少一侧未定（基础设施/基础设施 28、无记录/无记录 22、不完整/不完整 5、拒/基础设施 9、基础设施/拒 1、不完整/拒 1），**该次读数里没有"拒/通过"对**（11-29 三次重放后改成 1 个，见下）；**11-29 重放分两批、各有一份分类**：批处理读数 `batch-evidence-20261129`（41c2b9fabd，03:17Z）是 **62 双拒 / 17 双过 / 1 拒→过 / 23 对至少一侧未定（46/206 槽无终局判定）、80 对 fully_decided**；离线重放 `offline-evidence-20261129`（cf5f3beebd，04:33Z）把它收紧到 **66 双拒 / 17 双过 / 1 拒→过 / 19 未定、84 对 fully_decided、38/206 槽无终局判定**（`verdict-summary.json` 各自的 `fully_decided`；2455 的 11 个 load 里 2 个返回 137，单对重放 2469 给 27 `adjust_reg_min_max_vals` 两端 −13、2470 单跑 28 仍是 137）；11-28 当时的槽分布是 63 拒、22 过、66 基础设施、44 无记录、11 不完整，即 121 个槽没有终局判定；168 个入口变体单列（52 指针来源拒、6 调用结构拒、内存/偏移/栈/其他各 2、22 通过、69 基础设施、11 不完整）。103 对的缺陷归因全部 `unestablished` |
| 释放引导回归（2151） | experiments/obligations/loader-side/callback-release-20261124/release-bootstrap-results/analysis.md（d572e419ea） | 11 段 / 10 次迁移全完成、返回 0；trusted 842；入口发布恢复 **800/800**、操作 36/36，错误 0/0/0；HTTP/Redis 错误 0、8,000 键 0 不符；加载器之后 100 次文件写完整；修复成员在线/回滚 `entry_retire_work` prog8、`entry_release_work` prog6；候选清单在线 842 / 回滚 166（**676 个不再列出**）；3/3 constructor/queue/process 探针与 10/10 release 探针 **EINVAL**，在线/回滚 workqueue 事件 **0/0**。**注册与回归成功不等于其释放函数执行过**，安全早回收与回调执行见证仍 open |
| 2472 退役缺口的输入缺口（本机核对） | experiments/obligations/loader-side/callback-release-20261124/analysis.md（184a700a5d） | Native 2472 的 producer 包 2474/2475 已在 Git（2442 个成员、842 个运行时对象），但 **0 个 `.bc`/`.bc.zst`/`.ll`**；692 个 `entries.json.load_ir` 输入全部不在 Git，`missing-ir.csv` 逐条列出；README 明说最终 IR 留在 phobos-vt，该节点离线，故**完整 IR 回调/别名普查无法在本机完成**。主机侧结论：原始回调地址不持有程序引用，RCU 宽限期不撤销它，即 2472 暴露的退役缺口 |
| 上游更新流清单（v7.1.8→v7.2-rc1） | experiments/usecases/update-stream-20261124/analysis.md（73c50b33a3） | 主机侧清单完成：ext4 与 virtio-net 的更新流及其影响的保留组件；CC/LD/AR 0/0/0、guest 0、未复制或构建任何源码树/镜像/内核。**在线实验仍 open**，无运行数字 |
| case 5 视图内函数清单（1622 视图） | experiments/case5-verified-view/view-selection-20261128/analysis.md（a3c5358a9b） | `publication-1622.csv` 把实际 `publication.json` 的 1,368 个 verified 函数与保留定义连接：**1,368 个 verified，1,334 个已发布绑定，34 个未绑定**；overlayfs 覆盖 `ovl_permission`、`ovl_lookup_single`、`ovl_copy_xattr` 等。v7.1.8 后 overlayfs 修复只作**候选**清单（hunk 上下文名不等于改了该定义）；**尚未选定测试**，无 guest、无新镜像。**11-29 `tstamp` 把"为什么跑不起来"拆成不共享的几类**：copy-up 类需要 overlay 根本承载不了的 xattr（上/下层都在 `/service-data` 这个 ext4 上、`# CONFIG_EXT4_FS_SECURITY is not set`，无 `security.*` 处理器，`setxattr` 在 `ovl_copy_xattr` 之前就失败），但**只覆盖空 `security.capability` 那一组**——`1d27da7de3f7` 要 casefold 目录、`323899b4ed23` 要 fanotify 许可监听、`755b5c5c9277` 要返回 `-ERANGE` 的 FUSE 下层、`520ef67f47f6`/`eb644ed5c6d9` 要 index、`025756ee7b47`/`51e7cfbd1051`/`aaed66fadba2` 只要一个 idmapped overlay 挂载；另有单条的 config 缺口：`077ab8985ee2` 要 `CONFIG_UNICODE`、`949f9d8a5580` 要 `index=on` 加一个开始拒绝 `CAP_DAC_READ_SEARCH` 的 LSM、`7eb84d54fac5` 要 `CONFIG_DEBUG_FS` |
| 自改内核全内核构建环（linux-kernel-agent 20261127） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/analysis.md（b86656c76d） | 首次 profile 2049 采样 114.33 s 后中断（3,620 RIP、1,254 个内核符号解出，`sampling_valid=false`）；修正后 2085 覆盖整个 BUILD 窗口（1,628 轮 / 6,512 RIP、1,595 个内核符号，有效）。**7 个新源码提案：5 个普通拒绝、2 个完整五对撤回**（page-zero-bulk-memset 中位 **+19.257882332 s**、page-zero-word8 中位 **+7.360024626 s**）。首个 profile 锚点 2026-11-27T12:52:56.768135562Z 起**尚无首个 kept 收益**；`kernel_init_pages` 106/1,254 为最高任务可调用符号（2.93% 全部样本）。复用 1508/1510 clockevent 包做首个全内核五对，准备就绪、未计时 |
| case 2 服务侧 tcp_poll（1903） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/verify-service-tcp-poll-20261126/analysis.md（4bb9b583b4） | 五对 nginx p99 差（候选−同轮对照）+390 / −981.28 / −370 / −87.8 / +218.26 ms，中位 **−87.8 ms**，按 9b2312e512 **keep**；10/10 臂、5/5 对返回 0，五阶段字节完整性与五次发布恢复全过；nginx 超时 195/106；候选终值 2,039.4 req/s、p99 1,090 ms，Redis SET/GET p99 83.839/69.631 ms，PG 52.937558 TPS、p99 1928.676 ms。**trusted 1 / verified 0**：普通验证在第 100 条指令以 −13 拒绝（`rcu_untrusted_ptr_or_null_`），是未验证的服务侧收益，不是已验证安全的收益 |
| case 2 符号折叠提案（1896/1897） | …/next11-counter/analysis.md（1f778f88a6） | `abs(count+amount)` 的无符号折叠**生成了与重编原版完全相同的可执行 BPF 字节**，绑定前后都相同；**发布前即丢弃，无计时队列**，候选任务时间/服务 p99/完整性**未测**；1897 仍有 36 条原始站点前提未决，字节相等不等于源码等价证明；首个 kept 收益仍为 null |
| case 2 提案 1875 逐对（libbpf 五对原始队列） | …/next10-idmap-count1/cohort-1875/analysis.md（b1f8b29d76） | 逐对 task time 差 **+90.222954256 / −36.501242613 / −55.288780249 / +22.143384435 / −16.950225115 s**，中位 **−16.950225115 s**，3/5 更快、2/5 更慢；按 9b2312e512 只取中位判 **keep**（无"五对全快"、无量级、无 host-load 门）；10 臂 build/ELF/validation 全 0、16 个返回码全 0；五候选 verified 1 / linked-restored 1/1、错误 0；nginx 超时 170/59 与逐对 load1 一并保留 |
| case 4 P1 mballoc 十格队列的终局（1675/1680/1611–1613/2261 汇总） | experiments/usecases/mballoc-policy-20261124/analysis.md（693995ca44） | 授权的十格 PostgreSQL 队列**终局为 incomplete**：十格都有终局尝试，但只有 pair 00/01 完整，原五对 keep 规则**没有结论**；`02-r4` 的 `pg_amcheck` 0 与发布恢复 1/1 不等于全部完整性（撤前/撤后 phase integrity 为 1，两个 HTTP 探针 Connection refused，Redis 字节一致），原因是该服务数据盘配置没有 `hold_services` 等待、nginx 在 30 s wrk 后退出。事后命名缺陷修好的 2261/2262 十臂五对已在上表 |
| 修正释放组件 2294 本身（只读加载证据） | …/release-2294/analysis.md（8c8199e2aa） | 源码 `8916a0f05c`，单组件 producer 2294 产出一个 trusted `entry_alloc` 根：ELF 含两个私有回调，load IR 定义二者，`entry_alloc` 存**直接函数引用**、这两个 helper 的 Native 地址重定位为 0。**未重建镜像/内核/Native/编译器/验证器/JIT**。2295 用原 2470 包跑原协议（11 段/10 迁移/30 s，15:02:29–15:33:04 UTC，返回 0，`release-2294/run-2295/analysis.md`，8c8199e2aa），三份快照里全局 trusted 修复 prog 6 / link 1 都保持发布，回滚后 800 个候选仍在、42 个消失，**物理回收字节数未知**；入口 800/800、操作 36/36、错误 0/0/0、25 次构建全返回 0、16 路客户端无错误、8,000 键一致、全轮最大响应间隔 4,776.904390 ms（记录写明不是内核暂停）；114 个完整回调三元组分布在 11 个工作地址上，10 次 release 探针与 3 次构造/队列/执行探针全部 EINVAL，所以**私有 release worker 的执行没有被直接追踪**；100 次见证写完成，但**只有 7 次回调队列能与写入 PID/时间唯一对应** |
| case 2 中位规则重判 30 次提交（9b2312e512） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/analysis.md（374f3f3346） | lane 自加的一致/量级/确认三道门从未获批；按操作员记录 9b2312e512 改用"本轮自身指标的中位配对差有利 + 完整性/发布恢复通过"重判全部 30 次构建提交（`case2-cohort-rejudgement`，**未重跑**）。qualifying 为 **1623、1794、1860**（1624 另行不保留）；回溯最早合格完成点 1623 = 2026-11-25T03:25:42.965302738Z，距 producer 1452 为 **25,777.788270558 s**；1737/1739/1740/1741 与 W2 的 1701 仍未测。决定记录是 `case2-result.md` |
| 上游更新流在运行中的应用里按提交顺序上线（2317 + 2324） | experiments/usecases/update-stream-20261124/continuous-20261128/analysis.md（5b213534b9，f79647c6ac） | **两条流，同一冻结 Native/c642、2 GiB/4 vCPU、连续 HTTP/Redis/PG 客户端。** (a) 2317：14 个 30 s 窗口，12 个记录中 **11 个至少 1 个在线 text entry 被选中（91.67%）**、4 个全部产出上线（33.33%），19 trusted / 0 verified；逐步策略系统调用 0.062191–3.647284 ms、中位 **0.169314 ms**。(b) 11-28 的 2324（trial 1795892528945381511；job 号与 11-23 virtio 十对复用）：79 个提交 / 103 个函数、81 个 30 s 窗口，**34/79（43.04%）至少 1 个新 text entry 上线、32（40.51%）全部产出上线、31（39.24%）全部加载无失败**；不相交划分 31 干净 / 1 text 完整但 table-only 兄弟失败 / 2 部分 / 26 不可用 / 1 仅 table-only / 18 无包；44 次 trusted / 0 verified 加载、跨 35 个 staged 版本；每步策略系统调用 0.064501–14.338387 ms、中位 **0.195825 ms**。两流共同：`release_task`/`lock_task_sighand`（窗口 36）与 `zap_other_threads`（窗口 27）修复后重新上线；PG 1,115,984 笔事务 0 失败、pg_amcheck 0、8,000 键 0 不符、HTTP 连续性失败 0；最终选择更新与 detach 都返回 0。 |
## 2026-11-29 结果（DATA，同一读法）

读法同上：每条一行，数字取自括号里的记录文件，提交是本仓发布该记录的提交。

| 项 | 记录与提交 | 数字 |
|---|---|---|
| 静默阶段与 PCP 写入者的分诊（2385 / 2387 / 2388 / 2389–2390 / 2391） | experiments/perf/realtime/will-20261124/ros2-qualify-native-r3-fault.md（4a6db90db2、c06b9f06f5、405116d8cf、e33efb7787、e7ebb86367、7ca0c02914） | **2385**（1795909069526447366，600 s 上限到期，返回 1）：一次停 CPU 快照成功，`snapshot_functions` 只有 `default_idle+0x12: 4`（四核全空转），`snapshot_frame_count` 0，无探针/断点、无完成标记；记录自限"四核空转不能指明等待的发布者、分配器破坏者或锁环，也没有已保存的非活动任务栈"。**2387** 在 `pin_vcpus` 的 QMP `qmp_capabilities` 握手处超时（47.515 s，返回 1），连 Linux 版本记录都没有。**2388**（1795910128965953586，601.040 s，返回 1）：快照走 61 个进程 leader 回到 `init_task`、未到 512 上限；两个用户任务睡在 `__schedule+0x654 / schedule+0x50 / rwsem_down_write_slowpath+0x253`；两份栈里都有 Native `down_write+0x2e`、`ebpfos_ptview_bind+0x3d`、`task_rule_resolve+0x94`，记录明说这些更深的字是**候选、不是完整 unwind**。**机制**：产出的 `rule_bind_view` `load.bc` 在自有 `down_write` 旁仍保留对 `ebpfos_ptview_bind` / `ebpfos_ptview_mm_retain` 的外部 `.ksyms` 声明，而冻结的 Native bind 自己取 `mmap_lock`，于是调用方加的外层锁**递归获取同一把非递归 rwsem**；五个根一起发布**没有**让编译出的调用方改用无锁 bind。记录自限：这是与该快照**一致**的具体组件调用闭包缺陷，**不是**对更早 PCP 写入者的认定。修复方向记录写为"经现有 provider importer 把拟议被调用者打进拟议调用方，单靠分别发布根闭不上这些 Native 边界"。**2389/2390**（6624a49f02、120ab3a3c3，各返回 0）：2390 的 `selected_request_matches` true；2391 在 00:11:44 于 e7ebb86367 启动，两个选中队列命令**都还没给出性能**。 |
| 具名故障修复后重跑（2354 / 2355） | experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md（cd8ab7a5b0、b105d63eae） | 2354 一次跑（1795900753666485109，11-28 23:45:48→11-29 00:18:11 UTC），reader 2355 同一 run；冻结 c642、2 GiB / 4 vCPU、14 个 30 s 窗口。**同一 12 个记录：至少 1 个 live text entry **2/12**（2317 是 11/12），全部产出上线 **0/12**（2317 是 4/12），最终累积 text 目标 25**（2317 是 4）；stages 01–16 无选中 entry，17/18 各 25/28。12 个 loader 回执全部 returncode 1；逐对象加载许多兄弟成功（首 stage 90 个 load / 14 失败），但记录明说"成功不等于发布"。应用照常通过（PostgreSQL **578,429** 行 vs 2317 的 200,179、8,000 个键 0 不符、无 HTTP 中断），不作性能 KEEP；**每次策略选择的系统调用 0.145902 / 0.251564 / 5.603364 ms（min/中位/max，2317 是 0.062191 / 0.169314 / 3.647284，即这次反而慢了、不是变快）**。记录结论："记录适用性回退"，成因（缺字面符号、不支持变参如 `__ext4_error_inode`、`init_once.20843` 缺失、buffer API 断层）未完全确定。 |
| 12 版本一次性命名故障流（2489） | experiments/usecases/update-stream-20261124/named-repair-20261128/analysis.md、output-alias-control.json（8d6468b76b、b8c506361c） | 04:36 提交、04:42:29 结束，**controller 返回 137、`passed=false`**：最终图没构造、live 策略没选中；Native guest 在 image-link 分配时两次 OOM 杀掉 Python holder/controller，host 峰值 PSS 2,820,482,048 B（12 GiB 预算内）；保留的是 **5 个 staged 记录、不是 5 个应用**；fork 出的 holder 沿用变化中的父堆，RSS 依次 19.28/175.82/197.63/208.38/158.00 MB。stage 08/09/10 的最早失败还暴露一个**独立的 producer 别名 bug**：不同保留 `load_ir` 模块共用 `emitted-0.o`（stage10 还共用 `emitted-1.o`），对象里有 `init_once` 而旧 `__ext4_error` 计划行仍指向它；修法是既有增量 binder 继续越过 `bound-N`/`emitted-N` 逻辑对象名及其常量池 sidecar，只重绑共享同一被覆盖输出的 entry，走原有绑定/发射/打包函数、不进 Source 前端也不重建镜像；focused 控制 **2493**（pass，覆盖 failed/shared-holder 重试与无池保留输出编号）通过；别名修复 **2494** 在 `e0e87cd090` 上跑七条清单记录后**仍返回 1**（04:53:33）：08/09/10/11/12 有完成记录、01/04 不需要，stage13 的普查要 `source/component-22/component-0.package.bc` 里的 `ext4_get_fc_inode_loc`，该目录现在装的是 `ext4_fc_update_stats`，当前目录把前者编到 **27**——**一次增量目录插入改了 component 序号，却没重跑那些保留 `load_ir` 仍指向旧序号的未变组**，记录定性为 producer 目录依赖故障、不是不支持函数也不是 guest 结果；修法是共享重试选择器把"保留 entry 的 `component-N` load_ir 目录属于当前目录里另一 component"也算进来（56f5b38c9b），既有控制用一次目录插入/重排加无关组与 Native 例外做见证，**host dry 检出 stage12 移了 32 组、13/14 各 16 组、16 移 17 组、17/18 各 11 组**，其余已完成 stage 不需要；目录修复排在别名修复前、走同一编译器/binder，全部还原的已闭合输入在下一个 guest 前会重新压缩；focused 控制 **2495** 在这次扩展后返回 0，**2496**（04:57:31 起，同一 12 GiB、两个 stage worker，提交 56f5b38c9b）先重组移位的组再修剩余别名，CLI dry 返回 0——**这一 checkpoint 没有新的整 guest 或计时队列**；之后 2496 在 coordinator 的存储暂停点上**是 Paused，但它的 producer 进程已变 zombie，`repair-result.json` 有 12 条 stage 记录、producer 失败 0（11 条 `projected`、**stage-18 的提交 `cf3c71eed0b7c089f96905fdfe3cec994737f24f` 一条 `patch_did_not_apply`**，仍留在清单里；`update-stream-20261124/analysis.md` 把它与其它几条一起列为 unresolved hunk，`continuous-20261128/ext4-2317/initial-reader-stream-entries.csv` 有它的整行提交号）**——恢复它不会在那个进程里再跑一个 stage，只有队列包装还在收它的退出码；**2497 的压缩先以 MemoryError 失败**（`gzip.compress` 把多 GB 的 `previous-runs` 整个缓冲），原件未损；共享的 gzip 保留改成按 1 MiB 分块流式读、字节仍无损，每个 stream stage 结束时就地压缩自己闭合的 `.bc/.o` 与早先尝试的归档、所有 stage worker join 后再压缩共享 Native 输入，开放/映射中的输入由既有 inode 判定跳过；**2499 用流式 gzip 返回 0**：只剩四个大归档被处理，**5,876,040,314 → 5,867,538,923 B**（大部分内容本已压缩），每个完成文件的原始大小记录由其 worker 在返回前写出、记录流保持到所有 worker 结束，使一个早期失败的多 GB 项不再遮挡后面成功的压缩记录；恢复 2496 前 host 观察到 12 条 producer 记录全完成、0 个待重试组件、0 个剩余输出别名、producer PID 1457390 是 zombie/wait_status 0，dry CLI 12 条 0 重绑、剩余产出 0 B（<2 GB 预算），可用空间 26,446,495,744 B；**2496 随即用既有 queue client 恢复并 05:27:09 返回 0**，12 个版本仍 0 producer 失败、entry 数（90/92/98/98/100/100/105/105/107/108/112/112）**每一条都不低于**保存下来的 2317 基线，但记录没说是相等，恢复后可用 26,439,118,848 B（约 24.62 GiB，`df` 25G），可选的 footer 清点被中止、其部分 raw CSV 保留并明确标为不完整、不用于预算或压缩完成度结论；**修好的清单随即交给 2503 跑整 guest**（trial 1795930051607417678，host CLI dry 返回 0，Native / 单次启动 / 30 s 窗口 / 最终回滚都不变），**2503 05:39:40 返回 1（`failure-summary.json`）：guest 内 OOM 杀掉 Python controller（166,412 KiB 匿名 RSS），串口只有一条 `bootstrap_begin`、**0 次策略更新**，`segment-loader.rc` 137，`tar: short read` 使组件归档不完整（`RT_COMPONENT_ARCHIVE_ERROR 1`，host 抛 "guest output archive failed; raw serial/archive retained"）**；保留的 tar 完整前缀只恢复到 OOM 证据（unevictable 176,209 页、slab_unreclaimable 156,087、active_anon 7,601、inactive_anon 90,353），读回作业 2504 因依赖失败没有执行；**USECASE 随即以 4 GiB 地址空间限制重提 2506（同一修好清单）与读回 2507**；**2506 也返回 `passed=false`（controller 仍 137、`upgrade_executed=false`），但 guest 内留下 11 个分段发布，前 9 个真的发了**（`result.json.gz`、`guest/stream-*/publication.json`）：stream-0…5 返回 0、Linked entry 90/92/97/97/99/99、程序全 trusted 90–100，stream-6/7 返回 **−22**（234 个 pipeline bug），stream-8 返回 0 但 621 个 bug，stream-9/10 **`publication_attempted=false`**、linked 0、40/42 个程序；记录的终局（`named-repair-20261128/evidence-memory-rerun/failure-summary.json`，5ff1b21c67）是 **06:03:58 返回 137、`complete=false`、宾客归档完整、0 次策略迁移、10 个 step 记录 / 8 个 staged 记录**；控制器订的阶段是 stage-01/04/08/09/10/11/12/13/14/16，`selections`、`staging` 都是 0；证据压缩把每步 24–26 MB 收到 1.8–2.0 MB（整次 244,457,355 → 18,741,443 B），最后一个观测快照仍持有 **892 个程序 / 487 个 BTF 对象**，记录还点名一个新缺的 Native provider（`ext4_get_inode_loc_noio`），读回 2507 因依赖失败未执行；`adjacent-pairs.csv` 52 槽仍全空；记录的故障名是"累计的未压缩 RAM 证据与整份 receipt 解析 + 失败 controller 导出时孤儿 staging loader 写盘"，所以这 12 条在本次仍没有一次可用的整体结果（0/12 应用完成）；留下的 `adjacent-pairs.csv` 有 52 个配对槽、**一个都没填** |
| 停止 ring 的观测（2403 + 2409） | experiments/perf/realtime/will-20261124/component/recording-results/stopped-rings-run-2403/summary.json（a14af9b1bf、b68146c9e2） | 2403（1795912475975600459）547.150 s、返回 1，串口 4,327 行 / 312,351 B、0 完成标记；**RIP 落在 `__get_pfnblock_flags_mask+0x44`（2 次）与 `default_idle+0x12`（1 次）**，与 2391 的 `__rmqueue_pcplist+0x7eb` 不是同一处；快照 CPU0 在串口输出、三核空转。**20 个 ring 全部在页表读取前失败**（`ring_owners` 记 20 ring / 0 owner / 72 task，`ring_errors` 每个 CPU 的 `perf_ring_error` 都报 78）：按 PID 查 72 个 leader 找不到被报的 PID 78，恢复 0 个 pending 字节；记录明说这**不能区分 PID 空间错配与观测者已退出/unlink，也不指认更早的破坏者**。2409（1795913087909642565）0.731 s 返回 0，解 785,672 B、0 丢失、42 分配、0 free、before/after refill **各 1,534**、0 个已交付畸形 unlink。后续观测改为由进程名 `ptview-perf` 对 `task_struct.comm` 留存真实 task 指针/KPID/mm，并用 `MAP_POPULATE`（f4bed4becf）。**2412（1795913389361476878，531.613 s，返回 1）跑了这一次**：观测进程成功把 PID 79 命名为 `ptview-perf`，20 个 raw ring 已注册，但随后在装 linked-free 表达式时 `ValueError: ioctl string arg too long`（`fcntl.ioctl` 的不可变 bytes 实参）退出——发生在 20 个 ring 注册之后、global ready 之前；停止遍历回到 init、73 个 leader 里找不到具名 owner，20 个 ring 全失败、0 pending 字节。**记录明说这个具体退出解释本次缺 owner，不必用 PID 空间解释，但不建立 2403 的退出原因**；同次 reader 2413（1795913975387419250）0.713 s 返回 0，解 98,728 B、0 丢失、229 分配、0 free、before/after refill **各 46**、0 畸形 unlink。修复是把完整 perf 过滤表达式经可变 ioctl 缓冲传入（52c3912069）。**2414/2418 跑了修复后的这一对**（2414 诊断 601.834 s 返回 1，串口 4,462 行 / 331,217 B，0 完成标记）：可变缓冲注册**到达全部 24 个 RAW ring 与 ready**（`ioctl_length_exception:false`），4 个 linked-free ring 也注册；快照 owner 匹配走到 `pgd` 却失败（直接成员读取漏了匿名容器的 `pgd` 104），所以 0 个停止 ring 字节被读；解码全部 **2,314,528,808 B、7,285 丢失记录、18,512 分配、0 free、4,165,293 before / 4,104,018 after refill**，**直接观察到 1 个畸形首节点 unlink**（CPU3、`__rmqueue_pcplist+0x7eb`，prev 指向另一页的链节点、next 指向不同页节点，链 `new_slab+0x8f → ___slab_alloc+0x183 → kmem_cache_alloc_noprof+0x18 → do_getname+0x29 → do_sys_openat2+0x3e`）；同页 348 before / 349 after 中 0 个异常插入形状，最后一对在故障 head 前 7,437,528.063 / 7,437,525.773 µs（正常插入）。**记录明说这不指认破坏者、不建立丢失期间无活动、不构成分配器修复**；`snapshot_error:"'pgd'"` 与 7,285 丢失记录是这一对的剩余缺口（9b69c518f1）。**2421 跑了 pgd 修复后的这一对**（1795914808879343256，601.678 s 返回 1，撞原 600 s 上限，1,295 行串口、0 完成/故障记录）：24 个 ring 与 ready 都出现，但**没有故障/停顿触发快照，所以没有验证 pgd 修复后的停止 ring 读取**；reader 2427 因缺参数失败，改正的 2428 在 2.536 s 内解完 204,369,368 B（2,015 分配、0 free、361,714/355,802 refill、606 丢失、**0 畸形 unlink**）——记录明说零样本与诊断超时不构成修复，下一步改为直接针对已观测的 stale-head 传播做"按调用方 head 摘除"的修复单元（`pcp-head-unlink.c`），**原始破坏性写入仍未找到**（90d2376544）。**2435 跑了这个修复臂**（1795916559540395500，469.697 s 返回 1）：首个 workload 臂报 514 个 linked loop entry、233.016618 ms 发布，随后在 `__get_pfnblock_flags_mask+0x44` panic（栈经 `free_pcppages_bulk+0xe2` / `free_frozen_page_commit+0x1e3` / `__free_frozen_pages+0x1bd` / `tlb_remove_table_rcu+0x6f`，RCU softirq；被打断的任务在 `may_open+0x1a`），**head 摘除没有移开阻塞点**，无计时、无完成标记、六 root 只算准备证据；记录明说这是失败的修复尝试、不重放未改动臂，新故障把"RCU 释放页的 PCP 排空"列为下一个来源/调用边界调查方向、仍不指认最初的破坏性写入（f6ce31f7bb）。 |
| 配对 refill 观测（2393 诊断 + 2395 解码 + 2392 独立对照） | experiments/perf/realtime/will-20261124/component/recording-results/linked-refill-run-2393/summary.json（eaeda1fcd6、a14af9b1bf） | 2393（1795911806080167681）305.502 s、返回 1、串口 4,215 行 / 283,096 B，`__rmqueue_pcplist+0x7eb` 4 条 RIP，**0 完成臂、0 完成标记**；修正激活点后 refill 探针首次交付 **1,023 before / 945 after**（2371 是 0），四个 CPU 上两种 refill 过滤都 4/4 打开；**linked-free 注册仍未完成、global ready 缺席**。2395（1795912148864768081）0.706 s 返回 0，解码全部 **420,976 B、0 丢失记录、19 次分配、0 次 free、0 个已交付畸形 unlink**。2392（1795911104346469960）620.783 s 外层 0 但内层 guest 返回 1，**10 个正常结果与 10 份 site 报告全部 open**。记录自限：**0 个已交付畸形事件不等于故障点处没有**——collector 停止时记录可能还留在 guest perf ring 里；这需要直接观测未交付尾部，**不是分配器修复，也无新作用域性能**。 |
| 构建 cgroup 的内核热点（2434） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/build-task-profile-20261129/analysis.md（1d2cd9c678） | 2434（1795916433524284139）一次诊断、不发布组件：2,604 轮寄存器采样 / 10,416 个全 vCPU 样本，2,488 个符号化、2,348 个带 cgroup 关联；**build cgroup 73 占 903 个**，`kernel_init_pages` 297、`cc1` 的 `prep_new_page → kernel_init_pages` 285；BUILD 窗口 405.040597 s、QMP 观测开销 143.846870 s——**开销使它与 2085/2397 的计时不可比**，只能作诊断 |
| head 摘除修复臂与它的身份（2435） | experiments/perf/realtime/will-20261124/ros2-qualify-native-r3-fault.md（f6ce31f7bb、cca5c07be1） | 2435（1795916559540395500）469.697 s、返回 1：首个臂 514 个 linked loop entry / 233.016618 ms 发布后在 `__get_pfnblock_flags_mask+0x44` panic（`free_pcppages_bulk+0xe2` → `free_frozen_page_commit+0x1e3` → `__free_frozen_pages+0x1bd` → `tlb_remove_table_rcu+0x6f`）。02:14 定位：R12 = 冻结镜像 `pgd_list`（`0xffffffff8201ee10`）、RBP = 其减 8，`ptdesc.pt_list` 与 `page.pcp_list` 在偏移 8 重叠——**非页描述符是 `pgd_list`−8，不是另一个 PCP head**；不确立所有权跨越、漏掉的 PGD 析构或最初的 store |
| 同一故障重犯与 LTO 缺口（2453） | experiments/perf/realtime/will-20261124/component/decision-retain-results.csv、callback-text-scoped-run-2453/summary.json（a59eb675f2） | 2453（02:42:01 UTC 结束）666.812 s、返回 1，峰值 PSS 1,968,619,520 B 未超 8 GiB 参考；只试 `00-native-workloads`、无一臂完成，514 个 linked loop entry / 686.529759 ms 发布后仍在同一 `__get_pfnblock_flags_mask+0x44`，两组保留寄存器再次选 `pgd_list`，被打断上下文 `default_idle+0x12`。`CONFIG_LTO_CLANG_FULL` 下 `bpf_operations_visit_changes+0x48..0x6b` 已内联旧 `ebpfos_ptview_pointer_change`，**替换 helper 文本改不到该调用者** |
| operation 文本的来源缺陷（cb404c6148 源审） | experiments/perf/realtime/will-20261124/component/operation-text.c、ros2-qualify-native-r3-fault.md（cb404c6148） | 源审指出**地址来源缺陷**：提议的 operation visitor 在收集时重读**活的原数据槽**，把那个可变值当作不可变的可执行体去 patch，与 component 已用的稳定源身份不同；CPA 观测只证明请求地址非法，没追到产生它的那一次读。改法是用程序根 BTF 里已有的 `component.entry/` 标签解析已有 Native 符号、传局部副本给同一指针变更编码器；选择、目标字节、所有权、错误与收集器布局不变。同批探测：**339 个保留 operation 对象/程序记录、在 53 个对象里，每条恰好一个 `component.entry/` 标签且等于逻辑可调用名；268 个不同名字全部解析到唯一非零 Native FUNC 符号**——记录明说这是输入/传输事实，不是覆盖或执行结果；**2491（1b405a0667，host，10.664 s，rc 0，峰值 PSS 559,684,608 B）把它编出来**：`original_table_slot_reread=false`，四个重定位都在（BTF 类型 0x4b8、decl_tag 0x4e8、symbol 0x500、pointer_change 0x548），源地址走栈偏移 −8；同时复核保留输入 **527 条 operation 行 / 339 条对象-程序记录 / 53 个对象 / 268 个可调用名，0 条缺单一 `component.entry/` 标签、0 个标签与逻辑名不符、0 个名字没有唯一非零 Native FUNC**；记录边界写明这只是编译与输入事实，CPA 故障是否被真正修好仍未证明。**2492**（trial 1795927662075196788，04:47:42 起）是它的 scoped 40 臂运行，选择与 2487 只差原始输出目录；**05:05 时第一个 workload 臂 `00-native-workloads` 已完成**：ROS2 八个服务全 rc 0、`forward_position_controller`/`joint_state_broadcaster` 都 active、53 个 linked 与 53 个 restored 操作，但其 `publication_rc=-2`、`pipeline_findings=150`、tier 是 **1,020 trusted / 0 verified**，同臂 `timing_usable=false`；**已有数字的六个窗口（cycle 0 的四臂，加 cycle 1 的 01-aot-process、01-aot-workloads）在这些字段上逐项相同**：`publication.returncode=-2` 但 `publication_error=0`、`restoration_error=0`，853 个 entry 全部 linked 与 restored、53 张操作表全部 linked 与 restored，差异只在**程序层 1,020 个已加载程序都是 trusted、0 个 verified**，以及聚合返回码被 **150 个 `pipeline_bugs`** 拉成 −2；`timing_usable` 五臂都是 false，同一批里函数层是 1,605 verified（`function_counts`）；PG TPS 各臂 340.71 / 659.06 / 398.12 / 599.16 / 441.02 仅作观测；**2492 已在 05:40:12 结束：返回 1、3,150.096 s、峰值 PSS 2,516,856,832 B（8 GiB 参考之内），六个原始臂完成**；第七个被尝试的臂 `01-native-process` 在 host `pin_vcpus` 读 `qmp_capabilities` 回复时 TimeoutError，串口 264 B / 8 行、无任何应用或完成标记，没有 metrics 与 guest 导出，**该臂不重跑**（续跑把它记作 `retained_incomplete`，与续跑时新出现的异常分开计）；驱动缺陷是一个基础设施异常就退出了整个 scope 循环、留下 33 个原始臂未尝试（新的 `--resume-after-arm` 只续这 33 个，属于同一cohort）；**第六个窗口 01-aot-workloads 在这些发布字段上也相同，但主机 vCPU 等待是 51,336.8 ms（其余五臂 1,784–2,613 ms）、PG TPS 只有 121.46**，同时 `timing_usable` 仍是 false，**续跑（2508，源提交 144c2be259）只补原来未尝试的臂**：表里现在有 **36 行有数字、4 行空**（都只带 `infrastructure_error` 和 `runner: 1`、无指标：`01-native-process` 记 `retained_incomplete`（原始 33 臂里那个未重跑的），`01-native-workloads`、`03-aot-process`、`08-native-workloads` 记 `TimeoutError`；后两个分别出在 01 与 08 的 `collect_ros2` 启动阶段，不是未重跑标记）——续跑补出的 30 个已完成臂（cycle 2 四臂、cycle 3 三臂、cycle 4 四臂、cycle 5 四臂、cycle 6 四臂、cycle 7 四臂、cycle 8 三个有数字、cycle 9 四臂（native-process、native-workloads、aot-process、aot-workloads）；且 cycle 8 的 08-native-workloads 启动超时）在发布字段上与前六臂**逐项一致**（`publication_rc=-2`、150 bugs、853 entry、53 表、1,020 trusted / 0 verified），`timing_usable` 全 false；按 `scope-windows.csv` 的行序（cycle 0 native-workloads 起，同一行给出的两个数就是同一臂）PG TPS 340.71 / 659.06 / 398.12 / 599.16 / 441.02 / 121.46 / 545.36 / 364.04 / 585.38 / 132.69 / 411.48 / 514.57 / 464.23 / 290.27 / 383.3 / 354.79 / 327.13 / 370.08 / 392.97 / 391.09 / 396.33 / 346 / 407.55 / 462.78 / 378.56 / 136.34 / 135.89 / 113.11 / 152.98 / 562.04 / 488.33 / 195.54 / 464.89 / 34.73 / 40.28 / 101.47、host 等待 1,801.8 / 1,784.4 / 2,244.5 / 2,049.1 / 2,613.2 / 51,336.8 / 4,052.4 / 13,056.2 / 1,963.6 / 4,726.4 / 2,205.4 / 4,465.4 / 3,264.9 / 3,863.5 / 2,690.7 / 1,917.5 / 2,100.2 / 1,957.8 / 1,980.4 / 2,043.0 / 2,232.6 / 2,153.1 / 2,214.1 / 1,726.1 / 2,184.6 / 52,345.0 / 58,195.8 / 58,291.0 / 52,496.3 / 2,226.8 / 2,058.4 / 50,906.4 / 2,052.1 / 123,800.5 / 102,848.3 / 81,754.4 ms；两个列表等长 36，第 k 项同属一臂（末尾两项 `40.28 / 101.47` 与 `102,848.3 / 81,754.4` 是 cycle 9 的 native-process 与 native-workloads）——其中**两臂的位置观测是 `[0.0]`**：`09-aot-workloads` 与 cycle 9 的 `09-native-workloads`（其余 34 臂 `[1.0]`），两臂都只是**一个观测点**，不据此推广成规律；`09-aot-workloads` 的 PG p99 4,854.8 ms、host 等待 123,800.5 ms 是全表最高，`commands_completed` 仍 true、两个 controller 都 active、状态观察器返回 0，但 `reported_joint_state_rates_hz` 是**空列表**、`max_reported_state_delivery_gap_ms` 为 null、`max_logged_overrun_loop_ms` 2,446.66 ms；`09-native-workloads` 的状态速率是 434.774 Hz、最大间隔 17 ms、overrun 174.42 ms（PG TPS 101.47）——位置观测与状态速率观测是两组不同的量，不假设因果；**40 臂里 36 个完成、1 个失败、3 个待续跑**（表已有 40 行：36 有数字 + 4 空）；**同 lane 的 2443（anon-map-populate 五对，`anon-map-populate-20261129/analysis.md`）** 记录：02:01:48–02:56:33 跑完，中位差 **+32.878661572 s**（五对 −111.067009 / +9.955405 / +139.058105 / +87.419617 / +32.878662）、**逐对候选÷对照比值中位 1.174666882**（每对的 candidate/control 再取中位；对照÷候选是 0.851305。与"两组中位之比"1.1965 不是同一个量），按预写的"中位差 < 0 才 KEEP"即 **WITHDRAW**。十臂 build/ELF/负载校验与 16 项保留状态全 0，五个候选都 trusted 1 / verified 0、发布恢复 1/1、0 错误；nginx 超时对照 32 / 候选 47（其余指标全 0）；候选 p99 136.6–1350 ms、对照 24.54–318.03 ms（整臂服务分位，不是发布停顿）；对照/候选中位最大子进程 RSS 168,808/172,888 KiB，中位子进程 system CPU 对照/候选 63.422477/80.801910 s、user CPU 对照/候选 243.044216/281.646339 s——记录明说这些是描述性分位、不是配对判定量也不作因果分解；2443 五对的 load1 **17.19–42.05**、运行队列等待 **4,126–671,920 ms**（`cohort/arms.csv`，十臂）；2508 已填 36 臂自己的 load1 4.26–26.35、运行队列等待 1,726–123,801 ms（`scope-windows.csv`）。两者都是共享主机，只作观测。普通/站点对照 2444/2446 返回 0（`controls-summary.json`，`publication_gate=false`）——**原版 entry verified、原版站点 0 失败 / 0 待定**；**候选 −13 拒**（`R2 invalid mem access 'ptr_or_null_'`）、**候选站点 1 失败 / 83 待定**，**不决定发布** |
| 匿名映射填充五对（2443，已跑满） | experiments/usecases/uc2-agent-self-change/will-agent-20261124/anon-map-populate-20261129/plan.md、controls-summary.json（70e0c887e8） | 2443（1795917707541631684，02:01:48 起）`vm_mmap_pgoff` 五对**已跑满 10 臂，build/ELF/校验/返回码全 0**；记录已写 `analysis.md`：02:01:48–02:56:33 跑完，中位差 **+32.878661572 s**（五对 −111.067009 / +9.955405 / +139.058105 / +87.419617 / +32.878662）、**逐对候选÷对照比值中位 1.174666882**（每对的 candidate/control 再取中位；对照÷候选是 0.851305。与"两组中位之比"1.1965 不是同一个量），按预写的"中位差 < 0 才 KEEP"即 **WITHDRAW**。十臂 build/ELF/负载校验与 16 项保留状态全 0，五个候选都 trusted 1 / verified 0、发布恢复 1/1、0 错误；nginx 超时对照 32 / 候选 47（其余指标全 0）；候选 p99 136.6–1350 ms、对照 24.54–318.03 ms（整臂服务分位，不是发布停顿）；对照/候选中位最大子进程 RSS 168,808/172,888 KiB，中位子进程 system CPU 对照/候选 63.422477/80.801910 s、user CPU 对照/候选 243.044216/281.646339 s——记录明说这些是描述性分位、不是配对判定量也不作因果分解；2443 五对的 load1 **17.19–42.05**、运行队列等待 **4,126–671,920 ms**（`cohort/arms.csv`，十臂）；2508 已填 36 臂自己的 load1 4.26–26.35、运行队列等待 1,726–123,801 ms（`scope-windows.csv`）。两者都是共享主机，只作观测。普通/站点对照 2444/2446 返回 0（`controls-summary.json`，`publication_gate=false`）——**原版 entry verified、原版站点 0 失败 / 0 待定**；**候选 −13 拒**（`R2 invalid mem access 'ptr_or_null_'`）、**候选站点 1 失败 / 83 待定**，**不决定发布** |
| 103 对修复的三次重放（2455 / 2469 / 2470 / 2471 / 2488） | experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/offline-evidence-20261129/verdict-summary.json、pair-verdicts.csv（cf5f3beebd、41c2b9fabd、669821b9dd、c4691f501b、a04f4e09be、916f0963e0） | 2455（1795919544872104873，02:52:22→03:13:29）成功返回，11 个 load 里 2 个（batch-032、batch-048，含 pair 27/28/30/31 与 40/41/42/49）返回 137、无 OOM 日志行；**batch 重放补判 36 对、第七个 replay 再补 4 对（27/40/41/42）**，全对合计 **66 双拒 / 17 双过 / 1 拒→过 / 19 未定**，`fully_decided` 84、`correspondence_open` 36（offline 一次读全部七个 replay）。唯一的"拒→过"是 60 `__check_buffer_access`（commit 314bd592 的 old/new 对象哈希不同，新 `verifier.c` 给它加 `u32 *access_end`；旧 site-input-000012 在 −13 第 8 条指令、新 000014 通过），**记录标 `FILE_UNCHANGED`、`changed_hunk=0`**。单对重放 **2469**（03:31:59→03:32:36，Success）把 27 `adjust_reg_min_max_vals` 判成两端 −13（`R7 invalid mem access 'ptr_or_null_'`，第 3 / 2 条指令）；**2470**（03:32:36→03:48:54，Success）单跑 28 `regex_match_full`，两臂仍 `load_infrastructure`、返回 137——即那个 OOM 在单对、8 GiB 下复现；2471（load-006，含 pair 28/49 两条 load-006 记录）03:48:54→04:10:03 返回 rc 0，但它自己的结果里 load-006 是 137、load-007 是 rc 1 且**没有 verdict 目录**（guest 在 `AOT load begin site-input-000000.o` 后 600 s 无输出，只留 `failed-load-*`），所以 pair 49 仍是 `incomplete`、它的引用文件不存在；pair 28 两臂仍是 137。load-006 这 2 对因此仍算在 19 个未定里，没有被任何一次重放判掉 |
| 封闭阶段记录的保留压缩（2479 / 2480） | experiments/usecases/update-stream-20261124/named-repair-20261128/storage-20261129/compression-summary.json、reuse-summary.json（ffdda1a7f0） | 2479 先跑真实 host dry selection、再用 2477 对照，排除仍在用的 16/17/18 输入，选中范围内每个已闭合的 `previous-runs` 记录都在：**28,252 个文件、6,064,791,424 B 逻辑 → 3,141,774,559 B 压缩（gzip level 1，52% 保留）**，`skipped_open` 空、无文件被 append；卷可用空间 30,655,840,256 → 33,111,691,264 B（记录写"about 30.84 GiB"，`df -h` 31G，并注明其他 job 会改变它）。**第二轮 `remaining-compression-summary.json` 又压了 19,445 个文件、4,291,953,780 → 2,245,581,677 B（52.3% 保留）**，两轮合计 47,697 个文件、10,356,745,204 → 5,387,356,236 B，卷可用 30,655,840,256 → 34,639,593,472 B（记录正文只写了第一轮）。2480 的 stage-14 走"未改动的 stage 按依赖时间戳与路径复用已有产物"：107 个 entry，`stage_outputs_reused` true，新结果仅 10,578 B，guest 与镜像构建都没跑 |
| 任务 visitor 闭包重跑（2487） | experiments/perf/realtime/will-20261124/component/recording-results/task-visitor-scoped-run-2487/summary.json（17bbb3c8aa） | 40 臂只跑出 1 臂（`00-native-workloads`，完成 0）、332.6 s、峰值 PSS 1,881,111,552 B，8 GiB 内；bootstrap 十条 trusted 根 返回 0 / linked 10 / pipeline_bugs 0，loop 发布仍是 **−EFAULT(−14)**、linked 0 / operations 0 / pipeline_bugs 150、1,020 次 trusted load；290 行 16,091 B 内核日志里有 1 条 warning（`__cpa_process_fault+0x50c`，`ebpfos_ptview_prepare+0x1c5`，`bpf_kernel_rule_link_create+0x248`，zero-PTE 地址 0x0），无 BUG/Oops；**记录结论：把未改动的 task visitor 编进 component 没有清掉 CPA 地址故障，不支撑 Native 回调边界的假设，只跑一次，不重复这个未改的候选** |
