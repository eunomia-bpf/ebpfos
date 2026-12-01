# Evaluation

- Six numbers per configuration: experiments/measure/rungs/<configuration>/runs.csv; generated function table: docs/function-status.md.
- Claims and their evidence: docs/paper/claims.csv; milestones M1-M10 and their open questions: docs/paper-milestones.md.
- Case studies: docs/implementation.md (2026-11-14 sections); being redesigned with real applications.
- Raw data: each tree's raw/ folder on its Workspace and results/ in the repository.

## 研究问题（RQ），评估按这七个问题组织（operator 2026-11-24："你要确保把这个 RQ 写进 plan"）

来由：operator 2026-11-24："你要看 osdi/sosp 论文是怎么 eval 的? 我们的 RQ 和 eval plane 和他们的差距? 我们的 RQ 是什么?"，以及"你要确保把这个 RQ 写进 plan"。每个实验、每条 lane 任务先说明它回答哪个 RQ；论文恢复修改时，eval.tex 按 RQ1–RQ7 重排（论文目前按 operator 11-23 的话暂停）。完整对照也在 docs/paper-1201/rq.md。

### 现在论文里的问题

eval.tex 开头只问了两个问题：进程、文件、请求能不能有自己的内核函数，值不值；一个进程能不能安全地改自己的内核代码。覆盖率、verify、代价放在后面，当作支撑。

摘要的主张是另一件事：一个现成的单体内核能自动变成可动态组合的系统，任何组件都能在应用运行时替换，两个进程能跑不同的组合，并且有四条保证。两边对不上。

### 对齐摘要的 RQ

| RQ | 问题 | 现有证据 | 还缺 |
|---|---|---|---|
| RQ1 自动化与覆盖 | 不改源码能把单体自动变成组件吗？覆盖多少？行为和原来一样吗？ | 四个配置的六个数；LTP 214、kselftest 125 与 Native 一致；补丁规模；执行过的函数数：四组真实负载合计观察到 1,286 个不同入口，其中 1,165 个是镜像的 31,692 个定义之一（31,691 个开机即运行的定义的 3.68%） | 更长的负载窗口和更多负载（现为 nginx、Redis、PostgreSQL 各 10 轮、ROS 2 一次） |
| RQ2 换成真正不同的实现 | 整个子系统能在应用运行时换成另一个上游实现并回滚吗？带来什么差别、代价？ | virtio-net、ext4 两个镜像都换上并回滚；同一次启动内交替比较（virtio、ext4 AOT） | Native 回滚时回调晚于代码释放（2472）的修复回归；真实更新流（第 21 项）；策略和系统调用类组件（第 23 项） |
| RQ3 组合 | 两个进程能在同一个内核上同时跑不同组合吗？粒度能到文件、请求吗？ | M10；ext4 两个 cgroup（Native 2385、AOT 2400，带执行见证）；case 4 按文件、按请求 | — |
| RQ4 保证 | 四条保证在并发负载和频繁切换下成立吗？ | M10 16 个阶段；切换停顿 | 第 8 项高频切换（数千次，混用计数）；2472 的退役缺口修复后的回归 |
| RQ5 安全准入 | 哪些版本能安全放进来？准入漏掉什么？ | verified 份额与拒绝类别；A–F；位点溯源检查器（case 2 五个版本全拒、正常改动 12/11/5）；103 对真实修复，每对写明一个未定原因（19 个函数不在镜像定义里、58 个两侧同一处入口拒绝且负载没执行到、4 个被到达但同一拒绝、4 个不同缺输入、11 个没留下加载判定、5 个两侧都通过、2 个换了丢类型的根） | 更长的加载窗口；检查器的退役覆盖报告 |
| RQ6 代价 | 跑成 eBPF 相比原生的代价？ | 真实应用（nginx、PostgreSQL、Redis、编译）；内存；规则代价 | 原版 Linux 基线（第 22 项）；安静主机上的计时 |
| RQ7 用途 | 按作用域的内核能满足真实需求吗？ | 五个 case study 各有部分结果；case 2 构建闭环36条提案/30次计时提交，按11-27操作员中位差规则重判有3条提案的完整组保留（下表） | case 2 内核子树输入与其余完整计时组；case 3 在安静主机上的计时组；case 5 的 gVisor/VM 对照 |

### OSDI/SOSP 同类论文一般怎么评估，我们差在哪

1. **真实更新流。** 动态更新类论文用一串真实更新说话，比如 Ksplice（EuroSys'09）拿三年里的内核安全补丁逐个尝试，报告能在线打上的比例和失败原因；Kitsune、Proteos 用多个真实版本的连续升级。我们只有每个子系统换一个上游版本。→ 第 21 项。
2. **原版基线。** 性能都和原版系统比。我们的 Native 带着自己的内核改动。→ 第 22 项，用上游已编好的同版本内核二进制，不重编。
3. **和现有机制比。** 会被问为什么不用 livepatch/kpatch、sched_ext/struct_ops、容器或虚拟机。目前只有 case 5 计划了 gVisor/VM。→ 至少给出能力对照表；能在冻结前提下跑的对照照跑。
4. **统计和环境。** 专用、安静的机器，多次重复，给出区间。我们是共享主机，ext4 按启动配对被主机负载干扰。→ 计时类实验放到负载低的 will 上跑；同一次启动内交替比较。
5. **压力和故障。** 在更新期间压测、注入故障，检查一致性。2472 正是这类测试发现的真实缺口。→ 修复回归 + 第 8 项。
6. **通用性。** 覆盖多类组件（文件系统、驱动、调度或拥塞控制策略、系统调用）。我们有文件系统和驱动。→ 第 23 项。
7. **工作量。** 改了多少行、工具多大。我们有补丁规模（329 个函数体的改动），工具规模可直接统计。

## 实验计划（按 RQ；operator 2026-11-24："修改 todo, 和实验 plan, 确保这些都做掉, 补充完整"）

每个实验对应 docs/paper-1201/todo.md 里的一项，顺序见 todo 的"审稿人视角：必做与应做"一节。

| RQ | 实验 | todo 项 | 状态 |
|---|---|---|---|
| RQ1 自动化与覆盖 | 四个配置的六个数；LTP、kselftest 和 Native 对比；补丁规模；执行过的函数数 | 7 | 六个数（配置 01/02 的两组来自内核 7538567c23，比最终 c6426300d8 早 101 个提交）、LTP 214 与 kselftest 125 一致已完成；执行过的函数数在最终镜像上按时间采样测得：nginx 495、Redis 254、PostgreSQL 200、ROS 2 24 个不同定义，与 2303 的 996 个入口合起来 1,286 个不同入口、1,165 个在 31,692 个定义之内（3.68%），样本 43,072 加 1,599,204 |
| RQ2 换成不同实现 | virtio-net、ext4 整体换成上游实现并回滚（Native、AOT）；同一次启动内比较；退役缺口修复；verified 层；跨多个组件、现在没有钩子的策略（并行目录操作、请求截止时间、租户内存放置）和主线做不了的单组件策略、路径查找系统调用；真实更新流 | 1、24、23、21 | virtio-net、ext4 整体换成上游实现并回滚，Native、AOT 都完成（acd954a799、2381、2394）；同一次启动内比较：virtio 0.94–1.04，ext4 AOT HTTP 0.956、PostgreSQL 0.968、Redis 1.02；退役缺口：实验侧持有者把旧版本全部保留、从不释放，以此避开跳进已释放代码（Native 646 次、AOT 765 次回调，零次）；冻结的释放路径本身的缺口仍在；重复启动 Native 6 次 2 过 4 败、AOT 7 次 3 过 4 败（guest OOM 或 HTTP 连续性），不做组件替换的对照组和只保留可能被存地址的程序的做法排在 VERIFY；第 24 项 virtio 21 verified/78 拒绝、ext4 106 verified/405 拒绝/331 未定，按 verified 层替换 1338、1386 成功，AOT ext4 分层替换（1720，c83292f1b4）99 个 verified、743 个 trusted 按请求加载，800/800 入口换上并恢复；W1 部分（110 个补丁投影 46 个，540 个根编译 328 个；补丁系列改动已并进冻结组件输入，合并冲突逐条保留）；第 23 项：P1 ext4 块分配策略（ext4_mb_normalize_request 的新版本，按可继承的 inode 标志区分数据文件和 WAL，主线没有对应钩子）在运行中整机发布，硬件见证记录到执行（1675），PostgreSQL 数据文件 extent 106→68（−36%）、单文件最多 41→15，WAL 19→13（每段 1 个），同一模板盘、同一负载（df4a689910）；路径查找系统调用：namei_ext 的隐藏策略写成新的 lookup_fast（无钩子、不改内核），只发布到 database cgroup（1727，b3d3da35ad）：同一 guest 同一时刻，database 作用域里 stat 被隐藏的文件返回 ENOENT，build 作用域照常看到文件和它的 25 字节；不发布的对照组两个作用域都看到（experiments/usecases/mballoc-policy-20261124、namei-policy-20261124）；第 21 项真实更新流（v7.1.8 到 v7.2-rc1 的 ext4/virtio 上游改动，14 个候选各在线换上一遍，2d3b0a5bf7）：12/14 在应用运行中换上，10 个完整撤回；换上停顿最短 53 ms、中位 87 ms、最长 429 ms，撤回停顿中位 0.24 ms；10 组跑完，pgbench 失败 0，服务正常；1 个因 45 个组件缺 _raw_spin_lock 未换上，部分候选只换上部分入口（缺失的外部符号逐个写明） |
| RQ3 组合 | M10；ext4 两个 cgroup 同时跑不同组合（带执行见证）；按文件、按请求切换 | 1、6 | 完成：M10；ext4 两个 cgroup 同时不同组合 Native 2385、AOT 2400（同一 guest 内执行见证）；case 4 按文件 38 次字节比较、按请求 994,872 个响应 |
| RQ4 保证 | 负载下高频切换（数千次，数混用）；退役回归（存进内核对象的回调） | 8、1 | 第 8 项完成：每臂 4,000 次切换，Native 816,749、AOT 656,769 个成对操作，混用 0；退役：零次跳进已释放代码，靠持有者保留旧版本；13 次重复启动 8 次整轮失败（详见 RQ2） |
| RQ5 安全准入 | verified 份额与拒绝类别；A–F；位点溯源检查器；真实修复对；整组件包的 verified 份额 | 10、11、19、24 | 位点溯源检查器：case 2 五个版本两镜像 10/10 拒绝，正常改动 12 通过/11 拒绝/5 未定，原函数自比较 2,098 通过；103 对真实修复未定位到上游缺陷（102 对写明未定原因）；第 24 项的 verified 份额见 RQ2 |
| RQ6 代价 | 真实应用表；原版 Linux 基线；安静主机重测；内存；规则代价；切换停顿 | 2、22、26、9 | 共享主机上的真实应用表完成；原版 Linux 7.1.8 四项 40 臂（与 AOT 作业并发，仅初看）；第 26 项原版/Native/AOT 三臂 120 臂 11-25 04:21 起在安静的 will 上运行（1626–1629） |
| RQ7 用途 | 五个 case study 的决定性数字；和现有机制的对照表 | 3、4、5、6、20、25 | case 1 完成并汇总（experiments/case1-per-process-config/summary.md）；case 2 已按9b2312e512及11-27 01:25操作员指示从保留数据重判全部30个构建计时提交，无重跑（[case2-result.md](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/case2-result.md)、[versions.csv](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/versions.csv)、逐组配对差/负载及新判定CSV）。唯一规则为完整组在自身指标上的candidate−control配对差中位数优于0且完整性/发布恢复检查通过；删除lane自行加的全五对同号、0.5%幅度、确认组同号和服务ratio门槛，请求错误仅并列报告。保留组1623（−0.310881336秒）、1794（−1.708308873秒）、1860（−0.652358035秒）、1875（−16.950225115秒），共4条提案；1624独立为+0.303292494秒不保留，不能额外否决1623。最早合格完成组1623结束11-25 03:25:42.965302738 UTC，从1452起点11-24 20:16:05.177032180计25777.788270558秒，即7小时9分37.788秒；这是回溯重判的首次合格时刻，非当时已在线作出保留决定或持续安装。W2 1701兄弟scope/pubrc1、1737/1739/1740/1741候选未在构建scope运行，均未测量；停止/缺陷/完整性失败组不由负raw中位数变成收益。36构建提案=16普通拒绝/3site拒绝/1依赖失败/3同码放弃/8关闭无保留/4有保留组/1计时open，N/M仍36/30。跨lane含1条VERIFY服务提案/1次原计时，合计37/31；1903原组十臂五对完整0，nginx p99配对差[+390,−981.28,−370,−87.8,+218.26]ms、中位−87.8ms，十臂完整性/五次发布恢复通过，按规则保留；仍trusted未验证，拒绝保持，nginx超时控制195/候选106并列，不表示持续安装。构建229臂+服务10=239（1875十臂五对完整0，3/5较快、中位−16.950225115s且完整性/五次verified发布恢复通过，故保留；nginx超时控制170/候选59及load26.14–33.13照录。1921九臂四对描述性中位+9.672971023s，仍未完组）；原始输出、每对差、宿主负载和服务p99/完整性均保留；不改基准/镜像/论文或六数字；Linux臂实际为tools/lib/api而非内核子树；case 3：按作用域组被冻结内核按进程视图的缺陷挡住（每个 loop 入口都建视图，afa12aaa7b；修复只能重编后生效，源码在内核分支 ptview-lazy-drain-20261125）；整机发布 514 个调度/定时器函数对比不发布的对照组，各跑一遍，主机负载 6.2–7.0 对 7.05–7.6（1704 对 1725，e77217ad2e、03de76cb56）：ROS 2 控制环执行中位 101 对 66 µs，p99 258 对 874 µs，最大 4.35 对 6.54 ms，超 1 ms 周期 0.13%（20/15,394）对 0.76%（143/18,849），同时运行的 PostgreSQL 749 对 265 TPS；AOT 整机发布组（1706）控制器栈节点上下文失效、只算部分有效；6 个对象缺外部符号未加载（CONFIG_LOCK_STAT 未开）；case 4 完成；case 5 三臂同为 4096 MiB 完成（0d8265f9c2）：视图内 1368 个版本全部 verified，相比视图外 nginx 吞吐 −10.9%、PostgreSQL 在噪声内（+3.8%），相对 Native nginx 69.9%、PostgreSQL 93.3%；13 个 mm 测试程序视图内外 26/26 退出相同，gVisor/VM 对照完成（048ec1cdf0，17 个作业）：gVisor 容器吞吐约为 Native 的 5%、p99 1.57–1.87 s，旁边的可信服务不受影响；原版 7.1.8 虚拟机比 Native 快 2.9–5.0 倍，来自内核配置（Native 缺半虚拟化客户机支持），共享主机上测得；第 25 项对照表 8 行（84e75b2d48），case 5 那行待数据 |

状态列由 coordinator 按已发布的结果更新（最近一次 2026-11-25 22:04 UTC）。

VERIFY服务侧case2的1903原组10/10臂、5/5对完成，parent0。按operator记录
9b2312e512和11-27 01:25更正规则，成对nginx p99差（候选−控制）为
+390/−981.28/−370/−87.8/+218.26ms，中位−87.8ms；十臂完整性与五次候选
发布恢复1/1、错误0通过，最终保留。3/5较快只是描述，无全对同号或幅度门槛。
请求超时控制195/候选106，其余connect/read/write/HTTP错误0，与判定及逐对
主机负载并列保留；不是额外gate，无排除或重跑。候选仍trusted未验证，普通
−13和site拒绝保持；结果不表示verified-safe、显著性或持续安装，逐臂绑定已恢复。
完整十臂原始结果、配对差、parent收据及最终判定在cohort-1903/result.json。

真实修复批次终态为61个保留包guest均结束、54份发布收据：25次完整发布恢复、
2次部分发布、27份无可运行绑定，另7次无判定=4次OOM、2个执行故障缺最终状态、
1次加载前hpet时钟预检退出；18条无包生产失败另列，pending0。1822/1823父回执
均rc1，错误完整保留。统计读器修正早退导出遗漏，旧59个已完成行逐字段不变，
历史快照及六数字定义不改。最终逐版本表/原始记录见final-20261127T0506。
最后bpf_bprintf_prepare普通/受信均−2缺.str.9291，processed0、未发布；
六clientworker/初末字节/构建数据库检查0、nginx错误0，不作新版本执行或收益证明。
早退的__perf_event_disable/__perf_remove_from_context无加载或服务判定，
所有缺失字段保持未知，批次结果收集完成，不重跑。
新增get_data普通verified17（114insns）发布恢复1/1，250.341749/0.095593ms；
reserve_mem_release_by_name和map_kptr_match_type普通/受信均−2缺字符串符号，
processed0、未发布。三臂clientworker/构建数据库及五阶段或初末字节检查0，
nginx请求错误0，缺失阶段保持未知；get_data撤回后FD仍持17、map7另列，
未取得专门入口执行、完整组合或退役证明，不作配对收益结论。
新增copy_process普通/受信均−2缺copy_signal.__key，processed0，未发布、
无函数体安全判定。六clientworker/初末字节和构建数据库检查0，nginx请求错误0；
初末快照三client均活跃，中间发布阶段未知，零错误不作新版本执行或收益证明。
新增__sched_fork普通verified16（29insns），包为私有table-only、0文本请求，
实际绑定/恢复0/0，列无绑定而非完整更新；publish/detach125.771640/0.342238ms
是零绑定事务控制区间。六clientworker/五字节/构建数据库检查0，nginx70次超时
照录；发布后仅Redis活跃，撤回后FD仍持16，未取得入口执行或完整退役证明。
新增eventfs_iterate普通/受信均−2缺.str.13.22222、processed0/stack64，未发布、
无函数体安全判定。六clientworker/初末字节和构建数据库检查0，nginx56次超时
照录；初末快照仅Redis活跃，中间发布阶段未知，无入口/完整组合或退役证明。
新增eventfs_create_dir在libbpf解析kmalloc_caches外部BTF数组类型时−22，
未进入代码验证或发布；导出verified_error0不算verified通过。六clientworker、
初末字节和构建数据库检查0，nginx91次超时照录；初末快照仅Redis活跃，
中间发布阶段未知，无入口执行、完整组合或退役证明。
新增vm_normal_page普通/受信均−2缺.str.10.13042，processed0，未发布、
无函数体安全判定；_printk varargs及legacy stack注记完整保留。六clientworker、
初末字节和构建数据库检查0，nginx45次超时照录；初末快照仅Redis活跃，
中间发布阶段缺失保持未知，无入口执行、完整组合或退役证明。
新增internal_create_group在verifier复制状态时guest OOM，image-link被终止，
controller137，无最终代码判定或发布收据。Redis/数据库worker1、pg_amcheck1、
撤回后字节检查1；nginx59次超时照录，中间发布阶段缺失保持未知。构建/ELF验证0
及pgbench0失败不覆盖后续服务失败；完整原始输出已保留，无重跑或设置变化。
新增post_alloc_hook/prep_new_page普通均−22后trusted21/18发布恢复2/2，
publish345.213403ms、detach0.484551ms；rb_iter_reset/iter_advance普通−13后
trusted22/17，iter_dropped verified19（10insns），混合包发布恢复3/3，
249.733661/0.440569ms。两guest六clientworker/五字节/构建数据库检查0，
nginx32/52次超时保留；发布时仅Redis活跃，撤回后FD仍持程序，未取得
专门入口执行、完整组合或物理退役证明。
新增statmount_mnt_idmap普通/受信均−2缺.str.15097，processed0、未发布；
flush_rcu_sheaves_on_cache普通−13后trusted18发布恢复1/1，publish255.645954ms、
detach1.051324ms。构建/字节/数据库与六clientworker检查0，nginx55/47次超时保留；
发布快照仅Redis活跃，未取得专门入口执行或完整组合/退役证明。
新增irq_work_sync普通verified16（43insns）发布恢复1/1，loader publish区间
9971.552809ms、detach0.032351ms原样保留，不等同guest停顿或推定原因。
六clientworker/五字节/构建数据库检查0，nginx仍30次超时；发布时仅Redis活跃，
未取得专门入口执行或完整组合/退役证明。
新增ns_ioctl普通−13后trusted18发布恢复1/1，publish454.322000ms、
detach0.335718ms；六clientworker/五字节/构建数据库检查0，nginx仍16次超时。
发布时仅Redis活跃，撤回后FD仍持18；完整原始记录保留，未取得专门入口执行
或完整组合/退役证明。
新增process_srcu/srcu_gp_start_if_needed普通均−13后trusted17/21发布恢复2/2，
publish201.613346ms、detach0.217185ms；六clientworker/五字节/构建数据库检查0，
nginx仍36次超时。发布时仅Redis活跃，撤回后FD仍持17/21；完整原始记录保留，
未取得专门入口执行或完整组合/退役证明。
新增dma_map_resource普通verified16（3insns/26B JIT）发布恢复1/1，
publish216.666994ms、detach6.388001ms；六clientworker/五字节/构建数据库检查0，
nginx仍32次超时。发布快照仅Redis活跃，未取得DMA入口执行或完整退役证据。
新增memfd_add_seals普通−13后trusted17发布恢复1/1，publish366.613449ms、
detach0.624884ms；六clientworker/五字节/buildELFvalidation/pg退出0，nginx仍有
30次超时。发布快照仅Redis活跃，撤回后FD仍持program17；不作入口执行或
完整组合/退役证明，原始数据和42个结束guest的快照已保留。
新增__get_vm_area_node在kmalloc_caches外部数组类型解析时−22，未进入普通
验证、0加载、未发布，不把verified_error0当通过。构建/初末字节/数据库和
六clientworker退出0，nginx仍有51次超时；中间发布阶段记录缺失保持未知。
最新serial8250_handle_irq普通verified16（87insns），try_to_unmap_one普通−22
后trusted18，两者发布恢复各1/1、错误0，六clientworker/五字节/buildELFvalidation/
pg退出0；nginx仍分别32/48次超时。发布快照仅Redis活跃，不作专门入口执行
或完整退役结论，原始数据和40个结束guest的状态快照已保留。
新增 send_sigio/send_sigurg 普通均拒绝−13，trusted程序20/17发布恢复2/2，
发布529.542565ms、撤回0.395309ms；发布快照仅Redis客户端仍活跃，
不据三worker退出0称三个服务同时活跃。faux两入口因缺符号−2及外部数组类型
不匹配−22均未加载或发布。两guest构建/字节/数据库检查0，nginx仍有45/28次
超时；完整raw和逐版本表见更新流分析。没有新增guest、编译或准入规则变化。
新增 rt_mutex_start_proxy_lock 普通/受信两次均因缺.str.2.5370而−2，
processed0、0加载、未发布，不作代码安全判定。该guest构建/字节/数据库检查0，
nginx6次超时保留；此前35个完成版本的记录未变。
新增 dentry_create 普通−13后trusted18发布恢复1/1，发布345.734166ms、
撤回0.256457ms，服务/字节/数据库检查和nginx请求错误0；发布快照仅Redis活跃。
另一新增 zap_other_threads 普通−13后trusted17发布，随后两次NULL写Oops，
位于本体+0x29/0xf9、CR2=0x70；没有最终导出或恢复观察，不计完整成功或OOM。
原始串口、资源及逐版本表已保留，字段归因另作保留对象核对；此前36行未变。

RQ5 的 trusted 层边界已有实际故障归因：真实更新流 ad1cafa1bdaa 的
release_task 普通加载拒绝 −13，随后 trusted 程序19发布并执行了旧布局访问。
保留对象的 `p->real_cred->ucounts` 偏移为 `0x590`、`0x68`，实际 Native
镜像为 `0x610`、`0x70`；故障指令先从当前任务的 CPU timer 队列根取到0，
再读 `0+0x68`。对象没有 CO-RE 字段重定位，JIT 保留了对象的旧偏移。
具名原因是历史布局对象与当前镜像不匹配，发生在补丁改动的 sighand
协议之前；不归为上游修复源码本身的错误，也不归为 verified 安全准入。
三次 Oops、反汇编、字段表及限制见
[更新流分析](../../experiments/usecases/update-stream-20261124/analysis.md)。
这说明 trusted 路径能接入普通验证未接受、且布局不匹配的程序；发布成功不代表
布局或组合安全。此次只读取保留数据，没有重跑 guest、重编或改变准入规则。

RQ5 的三次无最终判定 OOM 已定位到普通 verifier 的状态复制：
walk_page_range_debug 与 __trace_probe_log_err 的分配栈对应
`bpf_func_state.stack` 的128字节栈槽状态数组；regex_match_full 对应1856字节
`bpf_func_state` 帧。不可回收 slab 从12–14MiB涨至约1622/1628/1626MiB，
占2GiB guest 可用总内存的约81.4–81.7%，加载器被杀后降回约11MiB。
这是验证期间的内核内存耗尽，已连带杀掉服务与加载器；不计为验证接受、
拒绝或 trusted 执行。两对象版本的 vmap_range_noflush 另有已记录的缺符号 −2，
不抹去该结果。保留分配栈和 Native 反汇编能识别失败的分配对象，
但没有逐 cache/逐 state 记录来归属全部 slab 或证明永久泄漏。
逐版本表及原始记录见同一[更新流分析](../../experiments/usecases/update-stream-20261124/analysis.md)。

同一故障包的 companion `lock_task_sighand` 记录为普通验证通过的程序16，
但其保留对象把 `task_struct.sighand` 放在 `0x5d8`，当前镜像为 `0x670`；
前者在镜像中属于 CPU timer work 的 callback 指针。这个接受结果不能代替
共享表示匹配的独立前提。该函数没有保留完整 resident JIT、入口见证或完整
验证日志，因此不据此宣称它执行了错误偏移、发生第二个故障或普通验证证明不可靠。

后续只读对象和固定源码的入口契约核对补充了原因边界：该对象的 tsk、flags
均标记 `arg:nonnull`，现有 native 入口路径从程序自己的 BTF 构造参数权限，
分别以2368字节和8字节内存范围验证。旧 sighand 读到1504字节末端，仍在
对象声明的范围内；这不是当前镜像中字段对应的证明。已核对的发布辅助函数
选择程序地址，也不提供该共享布局前提。该结论来自对象元数据和 c642 源码，
完整运行时验证轨迹仍缺失，未新增任何检查或加载。

对已有发布收据的布局核对覆盖14个版本、16个已绑定入口（普通通过4、trusted12）。
18个直接完整结构指针参数中，3个的大小或顶层字段坐标不同；其余15个只表示
所查坐标一致，不是共享类型闭包已证明。`futex_pivot_pending` 的 mm 大小虽变，
实际两个直接字段偏移仍一致；`do_kmem_cache_create` 的保留对象则在 `0xb8`
写 per_node[0].node，镜像对应 `0xc0`，旧位置属于 barn。普通通过的
`proc_ns_get_link` 对 get_pid_task 返回对象也使用旧 task/signal 偏移
`0x5d0/0x2b0`，镜像是 `0x668/0x3d0`。这补充了 provider 返回对象的
表示前提；没有完整 resident JIT、入口见证和验证轨迹，不推断这些访问实际执行
或新增运行故障。对象/镜像元数据、逐入口表和反汇编见上述更新流分析。

### 执行过的函数数怎么测（RQ1，第 7 项）

最终 AOT 镜像上按时间采样，不再依赖 bpf_stats（静态 AOT 定义不经过它）。will 上没有 perf 和 tracefs，
用 `tools/kvm_guest/rip_sampler.py`：每一轮经 QMP 取 `info registers -a`，拿到全部 vCPU 的 RIP；为了拿到
一致的快照，这一轮会先停住所有 vCPU，采完再继续。间隔 0.1 s（每秒 10 轮）。

| 负载 | 轮数 | 样本 | 不同定义 | 样本落在定义内 | 落在镜像文本但不是定义 | 无文本符号 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| nginx（10 轮，每轮 5 s 预热 + 30 s） | 10 | 13,048 | 495 | 7,634 | 4,497 | 917 |
| Redis（同上） | 10 | 14,640 | 254 | 2,716 | 2,518 | 9,406 |
| PostgreSQL（同上） | 10 | 14,640 | 200 | 10,862 | 2,583 | 1,195 |
| ROS 2（一次整臂，含 stress-ng + pgbench 干扰） | 1 | 744 | 24 | 202 | 176 | 366 |

ROS 2 那一臂第一次跑（作业 1732）没采到样本：`collect_ros2` 收了 `--pilot-sample` 却从没传给 `execute`，
`metrics.json` 里 `commands_completed: true` 但没有 RIP。这是一个具名缺陷，修好（79b3bb3b3e）后只重跑了这一臂
（1733，`20261125-will-executed-ros2-02`），没有再跑第二次。四个负载各自的并集是 615 个定义，ROS 2 只多出
`pollwake` 一个（它已在 2303 的 996 里）。

方法偏差，写进论文时照抄：每轮停住全部 vCPU，空闲 vCPU 也各计一个样本，所以这些样本不偏向 VM exit
（不像 2303 的 perf kvm exit 采样那样只在退出时取），也不是频次估计（停住会让被采到的 vCPU 在那一轮里
不前进）。落在镜像文本符号之外、又不是定义里的样本是用户态与 JIT 代码，单列，不计成未执行的定义。

偏差之二：一轮停住所有 vCPU，等锁的 vCPU 停在等待状态被采到，锁的慢路径被放大。nginx 第 1 轮里
`queued_spin_lock_slowpath` 占 712 个定义内样本的 378 个（53.1%，占该轮全部 1,276 个样本的 29.6%），
`default_idle` 47 个。计数是集合，不受影响；这个采样器给出的逐函数权重不报。

与 2303 的 996 个入口合并：1,286 个不同入口，其中 1,165 个属于 31,692 个定义，占 31,691 个开机即运行的
定义的 3.68%。这是下界：窗口只有每负载 30 s（ROS 2 一次），更多负载和更长窗口只会增加。

测量规则（operator 2026-11-25："以后不允许继续要求 安静主机计时. 跑完一遍不允许跑第二遍, 除非我同意或者有 bug"）：计时类实验各跑一遍，不要求安静主机；每组记录主机负载和运行队列等待；不剔除任何一组；跑完的实验不再重跑，除非 operator 同意或查出 bug（写明是什么 bug）。

复用以前的工作：namei_ext（路径查找策略、agent_workspace 负载、钩子版对照）；sched_ext 切换测量（2026-10-26）；按文件命名函数的代价测量（10 月）。用法写在 todo 的同一节。

## Case-study standard (operator, 2026-11-14: "这些要求必须记录下来")

The operator asked that these requirements be recorded. Text as the coordinator wrote it and the operator endorsed it, verbatim:

"传统 eBPF 做不到"这条标准：OSDI 审稿人看到 eBPF 相关的工作，第一个问题一定是："用 sched_ext、struct_ops、cache_ext、bpf_fault、kprobe 能不能做？"能做的，就证明不了"整个内核都能替换"这个主张的价值。所以每个 case study 都应该落在钩子之外：
- 调度策略：sched_ext 能做，7.3 起还能按 cgroup 用子调度器，所以不选。
- 页缓存淘汰、预读、缺页策略：cache_ext、PageFlex、bpf_fault 都覆盖了。USECASE 现在做的预读策略正好属于这一类，按这条标准应该换。
- eBPF 碰不到、只有 eBPFOS 能改的：内核态什么时候能被抢占、锁怎么实现（自旋还是可睡眠、带不带优先级继承）、中断用不用线程处理；编译进每个函数的缓解代码；现有内核函数的函数体本身（按调用场景特化掉检查和分支）；没有钩子的子系统代码，比如文件系统元数据路径、管道、inotify；带状态地换掉整个子系统的实现。

怎样才算 OSDI 水平（对照 Theseus OSDI'20、cache_ext SOSP'25、bpf_fault SOSP'26 最佳论文的写法），好的 case study 有五个共同点：
1. 一个 case 证明论文的一条核心主张。我们的主张有四条：钩子之外的任意内核代码都能换；多个版本按作用域并存在同一份共享对象上；经过验证，普通用户也能安全地改；运行中带状态替换。五个 case 要各自承担其中一条，合起来全覆盖。
2. 需求真实，今天的系统做不到。要点名最接近的已有工作，说清它卡在哪里。
3. 真实应用、标准负载、最强对照。对照组要选同一需求下今天最好的做法，例如实时就和 PREEMPT_RT、Xenomai 比。
4. 一个能写进摘要的数字。比如"控制环的最坏延迟和 PREEMPT_RT 同一量级，同时数据库吞吐保持非实时内核的水平"。
5. 广度。五个 case 分别落在不同子系统，选择粒度覆盖进程、文件、请求，新版本的作者覆盖开发者、运营者、agent。

Every case study, plan and lane task is checked against this standard before work starts. The approved case studies are in docs/implementation.md ("Case studies the operator approved come first").

VERIFY 2026-11-27, RQ2 P1: [r4 PostgreSQL cohort plan](../../experiments/usecases/mballoc-policy-20261124/pg-cohort-plan.md), supporting evidence for whether the observed layout benefit improves large-table scan time and TPS. Earlier unpaired throughput is confounded by host contention; one five-pair cohort uses scale 200, 16 clients, four workers, 60 seconds and identical guest paths/placement. Fresh plan review found no blocker; ten actual guest script preparations returned zero. Job2014 ended in the first control setup: the old warm-ready preparation deadline expired during scale200 primary-key creation, with zero timed pairs. Raw failure is retained; repair b44de15718 and ten script preparations passed. Job2017 retained four complete arms/two pairs, then pair02 control ended on console-idle600s with no final export. All four complete integrity statuses and two candidate exported1/1 publication/restoration receipts pass. Scan benefits are -96.409/+69.565ms, TPS benefits +68.731222/+186.962926; these partial results carry no five-pair keep judgment. Only the five unstarted original arms continue; the failed timed arm is retained, not repeated. Raw paths and limits are in the linked analysis. Paper impact is the tested policy/workload boundary; no paper edit.

P1 continuation2033 retained02-r4 with scan3971.810ms/TPS601.147663 and
complete integrity/pub-rest0, but the existing overlap check rejects its
finished nginx client. No pair02 control data is available; no paired benefit
is assigned. Four unstarted arms remain; continue those once, preserve all
failures, and perform final interpretation after their terminal results.

P1 job2034 terminated after all remaining03/04 cells: four more console-idle
600s incomplete guests. All ten planned cells are terminal (four runner
passes, one exported overlap rejection, five incomplete). Two metric pairs
exist; the original five-pair keep rule cannot be computed. Independent
result review of raw/code/plan is pending; missing rows remain explicit.

P1 final independent review: [result review](../../experiments/usecases/mballoc-policy-20261124/pg-cohort-result-review.md). All ten planned timed cells were attempted; four runner passes, one exported overlap/phase-integrity failure and five console-idle600s incomplete guests leave two complete pairs. Run status incomplete; tested hypothesis inconclusive; supporting evidence bounded to this policy/workload. Scan benefits -96.409/+69.565ms and TPS benefits +68.731222/+186.962926 do not provide a five-pair keep decision. The02-r4 PostgreSQL check passed but before/after-withdraw HTTP phase checks failed when nginx had exited; the per-arm CSV separates those outcomes. Raw data and missing rows remain, with no new run or paper edit.

VERIFY coordinator12:41Z, RQ7/RQ5: [full Linux-kernel coding-agent loop](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/plan.md). Profile the official7.1.8 tinyconfig/vmlinux build through the shared RIP sampler, then propose behaviour-preserving hotspot C versions through the existing producer/site checker and matched build cgroup. Each admitted version gets one five-pair cohort, median candidate-control build time<0 plus integrity/pub-rest, with service p99 beside it. Prior tools/lib/api profiles and coordinator1875 cohorts do not answer this new profile-guided version question. First profile/versions are pending; role is supporting application evidence, no paper edit.

VERIFY full-Linux agent profile2049: the instrumented build/ELF/guest and
five phase checks passed, but QMP sampling stopped after114.331s within a
429.990s BUILD window. Keep sampling_valid/collection_valid=false. The retained
3620-RIP prefix has1254 resolved kernel samples and2366 user/unknown, with
per-function shares in linux-kernel-agent-20261127/hot-functions.csv. These
are exploratory co-run prefix observations, not complete-build attribution.
Candidate selection uses them with source contracts; no gain is yet measured.

VERIFY full-Linux loop cohort2060: ten arms/five pairs complete with all build,
ELF, PG, service and five-phase integrity statuses0. Five candidate bindings
are verified1/trusted0 and publish/restore1/1 errors0. Independent raw review
confirms median candidate-control build time +19.257882332s: withdraw the C
memset version by its prewritten rule. Service tails/host rows remain in
linux-kernel-agent-20261127/cohort-2060. This is a supporting version-specific
negative result, not a universal causal slowdown. No kept gain through the
11017.766606s observed boundary; the prefix-profile/site/reach limits remain.
