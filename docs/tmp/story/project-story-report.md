# eBPFOS：把整个 Linux 变成可验证、可按进程组合、可在运行中替换的组件

课题报告第 2 版（2026-11-14）。按 OSDI 论文的章节组织：摘要、引言、背景与动机、设计目标、设计、实现、评估、讨论、相关工作、结论。章节形态参考了仓库里收的几篇论文：Theseus（OSDI'20）[1] 是“引言、背景、概览与设计原则、各设计章节、评估、局限与讨论、相关工作”；cache_ext（SOSP'25）[14] 是“引言、背景与动机、挑战、设计与实现、按问题组织的评估（第一个问题就是真实应用上的 case study）、相关工作”；Asterinas（ATC'25）[2] 是“引言、背景与动机、架构、实现、性能/可信基/安全三类评估、相关工作”。本报告的评估一章写的是评估设计：要回答的问题、每个 case study 的需求、做法、对照和判据。引用编号对应文末参考文献；能找到公开版本的论文都已提交在 `archive/research/2026-11-14-componentized-os/papers/`。

---

## 摘要

一台 Linux 机器上的所有进程共用一份内核代码，于是共用同一种内核行为：同一种抢占模型、同一套中断处理方式、同一组漏洞缓解、同一个版本。需求冲突的进程只能妥协，或者分到两套内核上（双内核、分区虚拟化、虚拟机）。现有的可扩展机制（eBPF 钩子、struct_ops、sched_ext）只开放事先设计好的接口；抢占点、锁的实现、编译进每个函数的缓解代码都在钩子之外。

eBPFOS 把原样的 Linux 源码整体自动编译成 eBPF，由内核自己的 verifier 检查、JIT 编译，预先链接成可启动的镜像。启动之后，内核的每一部分都是一个 eBPF 程序，因此可以按类型和版本链接，可以在运行中替换，可以按进程、cgroup 或对象选用不同版本，多个版本在同一份共享内核对象上长期并存。替换和多版本的正确性由一组静态义务保证：版本一致性、按作用域的精化、跨作用域互不干扰、切换线性化和可回滚，运行时的普通调用路径上只有直接调用。

我们用五个从真实需求出发的 case study 评估它：实时控制环与通用负载同机、数据库与延迟敏感服务各用各的抢占模型、agent 用普通用户权限改写只作用于自己的内核、内核改动在同一台机器上按进程灰度发布、可信服务与低信任租户各用各的漏洞缓解。每一个都运行真实应用，并与针对同一需求的已有方案对比。

---

## 1 引言

内核是软件栈里唯一全局共享、只能整体更换的一层。应用按服务滚动升级，语言运行时在运行中换库，容器给每个应用一份自己的用户态；内核却始终是一个整体程序：同一台机器上的进程共用同一份内核代码。这个结构带来三类长期存在的问题。

第一，同一台机器只能有一种内核行为。2026 年 4 月，Linux 7.0 在主要架构上去掉了 PREEMPT_NONE，AWS 的工程师二分定位到 PostgreSQL 在 96 核 Graviton4 上的 pgbench 吞吐因此减半；调度维护者拒绝恢复旧的默认，建议 PostgreSQL 改用 7.0 新加的 rseq 时间片扩展 [61]。抢占模型对数据库和对延迟敏感的服务是两个相反的最优值，而一台机器只能选一个。机器人和汽车把实时控制环与感知、日志放在同一颗 SoC 上，同样只能在“整机 PREEMPT_RT”“双内核”“分区虚拟化”之间取舍 [52][53][54][57]。

第二，只有 root 能改内核，而且一改就作用于所有进程。eBPF 让普通用户之外的管理员可以安全地加载代码，BPF token 把这项能力委托给用户命名空间 [23]，sched_ext 的 cgroup 子调度器把调度器委托给 cgroup [13]；它们都只覆盖事先开好的接口。agent 已经开始为自己的任务生成内核策略 [66]，可它能改的范围仍然停在这些接口上。

第三，内核演进要重启或停机。livepatch 和 Ksplice 只能小范围修补函数且全局只有一个版本 [30][31]；KUP、LUO/KHO 通过 checkpoint/restore 或 kexec 保留部分状态 [34][35]；Plugsched、Enoki 能热替换调度器 [36][37]。一个内核改动是否会伤害某个真实负载，只能等它在整台机器上线之后才知道 [61]。

已有的系统各自解决其中一角。组件化与安全语言内核（Theseus、RedLeaf、Asterinas、Atmosphere）有正确的结构，代价是重写内核 [1][2][3][4]；按应用定制的内核（Synthesis、Synthetix、MultiK、FACE-CHANGE、SHARD）证明了“每个应用一份内核”的价值，但要么是专门的研究内核，要么在进程启动时固定 [46][47][49][50][51]；eBPF 扩展系统（XRP、cache_ext、PageFlex、bpf_fault、KFlex、Rex）把可编程性推进到存储、页缓存、缺页处理 [15][14][16][17][19][20]，每一个都依赖为它新开的钩子。调研找到的系统最多同时满足下面五点中的两三点：以任意内核组件为替换单位；多个版本按作用域长期并存；共享内存上带检查的布局契约；每个版本在链接时经过验证；分派路径上只有直接调用。

**洞察。** eBPF 已经是内核里“可验证、可加载、可替换的代码单元”，verifier、JIT、BTF 类型信息、struct_ops 的链接方式都在主线里。如果整个内核都由原样的 Linux 源码自动编译成 eBPF，那么内核的每一部分天然就是这样的单元；上面三类问题由同一个机制回答：按作用域发布的、经过验证的、可回滚的组件版本。上游的 inlinable kfuncs RFC 已经把一小段内核 C 编成 BPF 再交给 verifier 内联 [22]，说明这条路在工程上可走；eBPFOS 把它推到整个内核。

**挑战。** C1：内核 C 是为人写的，verifier 看不懂锁、RCU、per-CPU、链表、用户态拷贝等惯用法，还有内联汇编和特权指令。C2：整内核规模，数万个函数、数万个类型，编译和验证的代价。C3：在共享内存、真并发、运行时零中介的条件下，让多个版本同时运行并可切换，还要保证正确。C4：性能接近原生。

**贡献。**
1. 一条把原样 Linux 整体编译成 eBPF 的通用编译路径：只用以 IR、BTF 和内核惯用法为键的通用规则；内联汇编逐条提升，特权指令成为 KOperation，由 verifier 按其语义检查。
2. 预构建的 eBPF 内核镜像：verifier 和 JIT 在构建时处理每个函数，链接进镜像，机器从第一个 C 函数起就运行编译出的 eBPF；verifier 的结论只是验证层级的标签，镜像本身保持原样。
3. 内核视图：按进程、cgroup 或对象晚绑定的组件版本集合，三层差异各有正确性条件；运行中切换的协议和效果账本。
4. 一套形式化保证与证明方法：版本一致性、按作用域精化、跨作用域互不干扰、切换线性化、可回滚、状态迁移正确性、可组合性，全部由静态义务得到。
5. 五个需求驱动的 case study，运行真实应用，与各自领域的已有方案对比。

---

## 2 背景与动机

### 2.1 钩子之外还有一大类全局行为

Linux 的可扩展性集中在事先设计的接口上：tracepoint、kprobe、LSM、XDP、tc、struct_ops，以及建立在 struct_ops 之上的 TCP 拥塞控制和 sched_ext [12]。研究系统沿着这条路继续开接口：XRP 在 NVMe 驱动层执行存储函数 [15]，cache_ext 让每个 cgroup 定义页缓存淘汰策略 [14]，PageFlex 委托分页策略 [16]，bpf_fault 让应用自定义缺页处理 [17]，PeeR 让 eBPF 程序本身可以被调度和抢占 [18]。

另一类行为编译在内核代码的每一处，任何钩子都碰不到：
- **抢占模型**：preempt_enable 是否检查重新调度、中断返回时是否抢占内核态任务、cond_resched 是否让出。PREEMPT_DYNAMIC 把这些做成 static call，让同一个内核二进制在启动时用 preempt= 选择模型 [62]；选择之后整台机器一个模型。
- **实时语义**：PREEMPT_RT 把 spinlock 换成带优先级继承的 rt_mutex，把中断处理线程化 [52]；这是编译期选择。
- **漏洞缓解**：retpoline、return thunk、调用深度跟踪、IBRS、页表隔离，编译或在启动时打补丁进每个函数，用 mitigations= 整机选择 [63][64]。
- **调试与加固插桩**：KASAN、lockdep、KCSAN 这类检查编译进代码，只能整机开或关。

这类行为的取值对不同应用有相反的最优解，而今天它们都是整机一个值。

### 2.2 已有路线和它们留下的空白

**扩展接口。** eBPF 与 struct_ops 安全地加入新代码，前提是接口事先存在 [12]。sched_ext 的 cgroup 子调度器在 7.3 完成，父调度器可以把 CPU 能力授予或收回给子调度器 [13]，这是上游第一个按作用域替换内核策略的设计，范围限于调度；出错时退回内置的公平调度类。KFlex 用 verifier 加运行时堆扩展了扩展程序能写的代码 [19]，Rex 用安全 Rust 写扩展以绕开 verifier 的表达力限制 [20]，BCF 用证明引导的抽象细化提升 verifier 精度 [21]；这些工作提升的是“扩展程序”的能力，扩展的挂载点仍是事先开好的。

**活更新。** livepatch 以函数为单位修补，过渡期内每个任务在旧新版本之间切换一次，之后全局只有新版本 [30]；Ksplice 比较目标代码生成补丁，持久数据语义的改变是它明确的难点 [31]；K42 在面向对象的内核里做对象级替换和状态迁移 [32]；DynAMOS 用函数克隆和适配处理器更新仍在运行中的子系统 [33]；KUP 用应用 checkpoint/restore 换整个内核 [34]；LUO 与 KHO（6.16/6.19）在 kexec 换内核时保留选定状态 [35]；Plugsched 把调度器抽成可热替换的模块 [36]；Enoki 让 Linux 调度器可以在约 10 微秒暂停内热更新 [37]；Bento 让 Rust 写的文件系统可以热升级 [38]。它们共同的形态是“一个版本替换另一个版本”，同一时刻全局一个版本，替换单位限于某个子系统或函数，代码绕过 verifier 这样的静态检查。用户态的工作走得更远：WfPatch 让不同线程用不同代码代并共享可写数据 [39]，Luci 对现成共享库做加载器级更新 [40]，Mvedsua 用多版本并行执行提升更新可靠性 [41]；它们都在用户态。

**动态软件更新的理论。** Ginseng 给 C 程序做动态更新 [42]，Proteus 给出类型安全的更新演算 [43]，Neamtiu 等用上下文效果保证事务内版本一致 [44]；这些理论处理时间维度，一个时刻一个活跃版本。Cordis 处理时间和空间两个维度，假设所有共享状态经过运行时上下文中介、执行由原子步交错 [45]。eBPFOS 的条件是共享内存、真并发、运行时零中介，这三点都在这些理论的假设之外。

**按应用的内核。** Synthesis 在运行时为每个打开的文件合成专门的读写代码 [46]；Synthetix 在不变量成立时增量特化 HP-UX 的 read，并在打破不变量的操作处插入守卫 [47]；Morpheus 对 eBPF/DPDK 数据面做运行时特化 [48]；MultiK 在进程启动时给每个应用映射一份裁剪的内核 [49]；FACE-CHANGE 在虚拟机里按应用切换内核视图 [50]；SHARD 按应用、按系统调用特化并在可疑路径上加 CFI [51]；Lupine 和 Unikraft 为单个应用构建专门的镜像 [7][9]。它们证明了按应用定制内核的价值；差别在于：要么是专门的研究内核，要么按代码暴露面裁剪、启动时固定，要么一个镜像一个应用。

**组件化与验证内核。** Theseus 以 cell 为单位在运行中换代并避免状态外溢 [1]；RedLeaf 用 Rust 的语言安全做隔离域 [3]；Asterinas 的 framekernel 把 unsafe 代码收进一个小的可信框架 [2]；Atmosphere 用 Verus 验证微内核的功能正确性 [4]；seL4 有机器检查的完整证明 [5]；Tock 以 capsule 和进程组织嵌入式内核 [6]；OSKit 把旧系统的驱动和协议栈通过胶水代码原样复用 [10]；清华的 Flux（SOSP'26）把 Linux 子系统基本原样地做成高性能库操作系统 [11]。结构上它们都对，代价是重写内核或把 Linux 搬出内核态。

**内核的 C 到安全中间表示。** SVA 把整个商用内核编译到带类型的虚拟指令集上以施加安全检查 [27]；LXFI 给 Linux 内核模块做带 API 完整性的故障隔离 [28]；KSplit 用字段级分析自动化驱动隔离 [29]；PCC 让扩展携带证明、加载时检查、运行时零检查 [26]。eBPFOS 在这条线上用的是 Linux 自带的 verifier 和 JIT，并把“可替换、可按作用域并存”加进来。

**实时与混合关键度。** PREEMPT_RT 在 6.12 进入主线 [52]，整机生效；Xenomai/RTAI 的双内核让实时任务跑在共核上，使用专门的 API 和 RTDM 驱动，调用普通 Linux 服务时退出实时域 [53]；Jailhouse、Bao、ACRN 用分区虚拟化把实时 OS 与通用 Linux 放在同一颗芯片的不同分区 [54][55][56]。混合关键度的综述把“同一平台上不同关键度的任务”作为长期的研究问题 [57]。ROS 2 社区的测量表明 PREEMPT_RT 改善的是中断和调度延迟，执行器层的仲裁仍要另做，而且需要整个系统换内核 [58][59][60]。

### 2.3 eBPFOS 要同时满足的五点

1. 替换单位是任意内核组件，范围覆盖文件系统、驱动、调度、内存管理、网络、系统调用。
2. 多个版本按作用域（全局、进程或 cgroup、对象）长期并存，并在运行中切换。
3. 版本共享同一份内核对象，布局契约在链接时检查。
4. 每个版本在链接时经过同一个 verifier。
5. 普通调用路径上只有直接调用，切换能力的代价在发布和切换时付。

---

## 3 设计目标与威胁模型

### 3.1 十条设计性质

设计文档（docs/design.md）要求每个决定同时保持十条性质。下面逐条写清它的含义、难点和对应的设计决定。

**P1 全部是 eBPF。** 除 KOperation 之外，所有内核代码都是编译出来的 eBPF，包括入口、上下文切换、verifier 和 JIT 本身。难点是汇编、特权指令、硬件入口。决定：内联汇编和汇编文件经 LLVM MC 逐条提升；在 eBPF 里找到含义的指令照常编译，其余每个操作码对应一个 KOperation，由一段 eBPF 证明序列给出语义，verifier 按语义检查，JIT 在原处发出那条机器指令。

**P2 自动。** 只用以 IR、BTF 和内核惯用法为键的通用编译规则；产品路径上的每个函数都由同一套规则处理，逐函数的手工或 AI 改写、生成器脚本都在产品路径之外。失败按类别聚类，最大的类别先修，一条规则覆盖一整类。

**P3 静态验证。** 内核惯用法（锁、分配与所有权、链表与 container_of、per-CPU、RCU、用户态拷贝、带标记的指针、循环、字段写）各自降成 verifier 能检查的形式，每种降级附书面的可靠性论证和真实函数上的例子。准入只来自静态证明；运行时检查从来都在准入路径之外。

**P4 与来源 Linux 语义等同。** 每次降级都保持源码可观察的行为和顺序，包括原子操作、屏障和 RCU 顺序；与同一份源码原生构建的 Linux 做差分测试，原生内核作为独立运行的参照。

**P5 组件：自动发现、组合、运行中安全替换。** 组件按字段归属和操作表算出；链接按 BTF 类型和类型版本；替换遵守第 4.5 节的切换规则。

**P6 性能接近原生。** 组件内是直接 BPF 调用，跨组件调用在发布时绑定成直接调用；内联和链接在组件内进行；验证按函数做、按内容缓存。

**P7 执行上下文正确。** 每个入口带上下文类型（任务、软中断、硬中断、NMI、启动）和能否睡眠；verifier 已有的上下文规则（可睡眠与否、IRQ 与 RCU 状态、锁状态）照常适用。

**P8 硬件与引导。** 镜像预先由 eBPF 构建，开机就运行它；页表和设备访问是带类型的字段与 KOperation。

**P9 整内核规模。** 一次全程序 LTO 构建；按函数编译、按函数验证、按内容缓存。

**P10 按进程的内核。** 在任务入口、对象操作和延迟工作处按规则晚绑定内核视图；三层差异各有正确性条件（第 4.6 节）。

### 3.2 威胁模型与信任分层

目标是发现编程错误：一个组件版本里的内存错误、越界写、死循环、越权写字段，都应在它运行之前被拒绝。恶意作者在威胁模型之外，这与今天主流发行版对普通用户 eBPF 的立场一致。

代码分两层。**已验证层**是被 verifier 接受的函数，安全论证覆盖它们；**受信层**是其余函数，按 Linux 源码自己的纪律运行，照样编进镜像、照样可以替换。所有保证都写成“在受信层满足其契约的前提下”，随已验证的比例增加而变强。verifier 自身的可靠性是这个设计的基础假设：S&P 2025 的研究报告了多个能让危险程序通过检查的 verifier 缺陷 [24]，也有工作在加固 verifier 本身 [25][68]。

---

## 4 设计

### 4.1 把原样的 Linux 编译成 eBPF

输入是配置好的内核经上游 Clang 做 LTO 得到的 IR，所以所有数据布局与源码完全一致。每个函数是一个编译单元。

**汇编。** 内联汇编和汇编文件经 LLVM MC 逐条提升。内核自己约定的段（alternatives、异常表、jump label、bug 表）按内核头文件的定义解释。

**KOperation。** 在 eBPF 里找到含义的机器操作（中断开关、控制寄存器、TLB 与缓存维护、端口和 MMIO、eBPF 里缺少的原子操作、rep movsb 之类的整块拷贝）各成为一个 KOperation：一条机器指令加一段 eBPF 证明序列描述它的语义。verifier 按证明序列检查调用者；JIT 在原处发出那条指令。每个 KOperation 有一个证明，说明发出的指令实现了它声明的语义。

**惯用法降级。** C++ 写的 LLVM pass 把内核惯用法降成 verifier 原生能检查的形式，规则以 IR 模式、BTF 类型和内核惯用法为键。

**可变调用绑定。** Linux 的 static call（以及建立在它上面的 tracepoint 调用点）是目标会在运行时改变的直接调用。eBPFOS 把它们编译成与跨组件调用相同的“发布时绑定的直接调用”：绑定的原型是定义的 BTF 类型，目标集合来自 IR（初始化、每个更新点、注册接口记录在效果账本里的函数），每个目标都是同原型的已验证函数；更新像切换一样发布。PREEMPT_DYNAMIC 就是用 static call 选择抢占模型的 [62]，所以在 eBPFOS 里，抢占模型自然成为可以按视图绑定的东西（case study 1 和 2 用到这一点）。

**函数指针调用。** 经类型 T 的字段 f 的调用（操作表方法、回调）编译成 BPF callx；verifier 在加载时按 T.f 的 BTF 原型给它定型，JIT 发出原生的间接调用。目标集合是所有存进 T.f 的函数，每个都按 T.f 的原型验证，因此目标集合可以保持开放。

### 4.2 验证

内核自带的 verifier 检查每个程序，外加几条通用、可上游的规则（设计文档列为待加入，加入需要运营者批准）：
- **带类型的指针写。** 从 BTF 类型对象里读出的指针保持类型；写指针时，值必须是字段 BTF 指向类型的指针（或字段允许时为 NULL），处在字段的地址空间，由 verifier 建模的引用、RCU 作用域或所有权转移支撑。每个指针字段带一个从全镜像所有写者推断出的可空性事实。
- **写权限。** 一个函数只能写它自己源码写到的字段集合（由 IR 算出，选项 F 把它放宽到类型级）。
- **全局函数契约。** 已编译全局函数之间的调用可以带 verifier 已有的 kfunc 参数契约词汇（指针与长度成对、可空性、受信指针、引用获取与释放），调用者按契约检查，被调者在契约假设下验证。
- **终止。** 循环由源码的进度契约证明会结束（选项 E），循环里保持源码原样。

**结论只是标签。** 镜像对所有定义走同一条受信加载路径，verifier 对每个定义的结论记录为“已验证”或“受信”标签；verifier 的事实从来都留在检查里，编译出的代码保持原样（2026-11-14 的设计决定）。这样，verifier 的任何改进或缺陷都只影响标签，镜像和它的行为保持稳定。

**证明什么、靠什么。** 每个函数的内存安全和终止由 verifier 证明（假设受信原语满足契约）；对象生命周期在 verifier 建模处检查，其余沿用 Linux 源码自己的锁、RCU 和引用计数纪律；编译后的代码与源码行为一致，靠忠实降级、同源重编译时的翻译确认和与原生 Linux 的差分测试；“另一个实现与旧实现等价”在一般情况下不作声明，需要时用接口契约、差分测试或按组件的精化证明。

### 4.3 预构建镜像与启动

内核自己的 verifier 和 JIT 在构建时处理配置内核的每个组件；JIT 输出可重定位的机器码，链接进镜像替换原生函数体，并记录每个函数的层级。机器启动这个镜像，从第一个 C 函数起运行的就是编译出的 eBPF；终态里只剩汇编入口代码和 KOperation 是原生的。启动之后，同一个 verifier 和 JIT（它们自己也是编译出的组件）接纳新版本，整个过程只有一个加载器。

### 4.4 组件、类型版本与链接

**安全单位是函数和类型。** 函数是编译和验证的单位；替换的单位是它所在的组件，即函数连同它私有的 inline、noinstr 和排除在打补丁范围外的成员。类型是数据版本化的单位：读写某个类型布局的函数从 IR 算出。

**组件是命名的函数组，自动形成。** 每个可打补丁的函数加它的私有成员是一个最小组件；一个共享成员会把所有持有者拉进同一个事务。组件给“一起加载、链接、替换的东西”命名，例如一个文件系统、一个调度类、一个驱动、一个协议；分组的好坏只影响性能和便利，验证、写权限和切换都建立在函数和类型上。

**加载与链接。** 每个组件一个 BPF 对象，每个入口一个程序，成员作为子程序。跨组件调用在发布时按符号、BTF 类型和类型版本绑定成直接调用。

**数据留在原处。** 所有对象在同一份内存里，由 BTF 定型；代码经带类型的指针访问对象，每次调用都直接访问原对象。

**类型版本。** 一个类型的版本是它 BTF 布局的散列。任一时刻每个共享类型只有一个活版本（只在一个视图内可达的类型每个视图一个），每个读写该布局的组件都按这个版本编译，链接拒绝版本不符。改布局是一个纪元：让触及该布局的函数静止，用 BTF 生成的迁移搬迁每个活对象，把按新布局编译的函数一起发布，任何失败都回滚。活对象很多的类型可以在纪元内按对象首次访问时迁移，用每对象的版本标记。

### 4.5 运行中替换

把组件 M 替换为 M′（实现契约 C，具体状态 x，抽象函数 α，迁移 μ）只在下面全部满足时接纳：
- M′ 在任何东西改变之前通过验证，并能按当前类型版本链接；
- 切换时 α_M(x) = α_M′(μ(x))：迁移保持抽象状态，迁移本身是经验证的、由 BTF 生成的组件；
- 每个调用整个运行在旧版本或整个运行在新版本：切换先重绑入口，再等每个 CPU 和任务都经过 M 之外的静止点（与 RCU 和 livepatch 的做法相同），之后才退役 M；因此普通调用为“可切换”付出的代价为零；
- M 对系统其余部分的每个效果都连同它的逆一起记录在**效果账本**里（借鉴 Cordis 的可撤销效果 [45]）：M 做的每个注册（操作表、回调、定时器、工作项、通知链、中断处理、sysfs 条目）由内核成对的注册/注销惯用法编译成一条归属于该版本的记录；切换把这些效果重绑到 M′，移除一个版本时撤销它的全部效果，系统里因此找不到指向已退役代码的裸地址；
- 在 M 里睡眠的调用在定义好的重启点恢复：等待是入口级的重启点，长时间等待留不住旧版本；
- 类型布局只与所有按它编译的组件一起改变；
- 纪元提交前的任何失败都把 M 原样恢复。

切换协议自己依赖的组件（运行时、调度器、分配器、verifier 和 JIT）也走同一个协议，在切换代码与被替换组件互相独立的静止点进行。

### 4.6 按进程的内核视图

**视图。** 一个内核视图是一组组件版本。视图本身与任务、cgroup、对象解耦；一条**绑定规则**（一个经验证的 eBPF 程序）根据操作的上下文为每个逻辑操作选择视图。选择晚绑定：每个绑定点每个规则纪元解析一次，首次使用时解析，然后缓存在视图的内核映射里（默认）或 Linux 本来就经由的那个指针里。规则改变推进它的纪元，每个任务或对象在自己的下一个静止点切换，其他的保持原样。

**两个绑定点，Linux 里本来就有。**
- **任务入口**：系统调用、缺页和其他来自用户态的入口按绑定规则选出的视图分派，每个视图有自己的入口表，正如 Linux 本来就用一张表分派系统调用。内核里组件之间是该视图发布时绑定的直接调用；各视图间相同的组件在每个视图里是同一份程序。
- **对象**：Linux 的对象自带操作（file->f_op、inode->i_op、sock->ops、vm_area_struct->vm_ops）。在某个视图里创建的对象带着该视图的操作，之后任何任务经继承或传递的描述符到达它，都运行这个对象自己的实现。

任务之外的上下文（硬中断、软中断、内核线程）取绑定规则为它选的视图；排队或注册的工作（定时器、工作项、等待项、通知）继承排队那个操作的决定。

**三层差异和各自的正确性条件。**
1. **同源、不同特化。** 同一份 Linux 源码为某个程序编译的变体：固定常量和 sysctl、内联热路径、去掉用不到的功能，或者选择不同的编译期配置（抢占检查、缓解代码、插桩）。编译器的变换保持语义，所以变体可以与其他视图在共享对象上并发运行。特化记录它依赖的假设（例如某个 sysctl 的值），假设改变时经切换协议退役或重编。
2. **视图私有对象的不同实现。** 一个程序的管道、事件对象、描述符表或地址空间策略可以用不同的算法、不同版本的 Linux 或不同的布局。条件是这些对象只从该视图的任务、经对象自己的操作可达，这由该类型的所有权与可达性分析确立。别的视图的任务拿到这样的对象，也只经由对象的操作访问它，布局因此保持私有。
3. **共享的全局状态。** 运行队列、页分配器、页缓存这类每个任务都用的状态。两个实现会在同一批对象上交错运行，这比切换更强（切换时旧新版本从来都在不同时刻运行）。这类组件默认整个系统一个实现、为所有人一起切换；按视图不同，需要证明两个实现在交错下保持相同的布局、锁协议和不变量。

写权限在每个视图里相同：函数源码写到的字段，按选项 F 放宽到类型级。

**代价。** 任务切换时切换视图的内核映射；一次入口一次查表，与 Linux 相同；内存增加的是各视图间不同的组件代码。

### 4.7 形式化保证

所有保证都由静态检查得到，运行时零检查：
1. **时空版本一致性（底线）。** 每次执行都等价于一次这样的执行：每个逻辑操作整个运行在一个版本配置下，即它最外层绑定点解析出的那个。逻辑操作是一次系统调用、一次对象的操作表调用或一个中断处理，连同它排队的延迟工作。
2. **按作用域精化。** 每个作用域的行为如同它有一个自己的系统、运行自己的版本；共享状态只经声明的契约交互。
3. **跨作用域互不干扰。** 绑定在一个作用域里的版本，只能经声明的共享数据、在契约范围内影响另一个作用域观察到的东西。这需要内存安全，已验证层提供它；受信层在声明的信任假设下成立。
4. **切换线性化。** 一次切换在每个作用域里于一个瞬间生效，每个逻辑操作整个在它之前或之后。
5. **进展与可回滚。** 操作到达边界后，每次切换在有限步内完成或回滚；之前的配置总能恢复（已发生的 I/O 按观察等价计）；每个入口始终有可运行的版本。
6. **状态迁移正确。** 迁移是新旧状态之间的模拟关系。
7. **可组合。** 加入或替换一个组件只需要它自己的义务。
8. **已验证层端到端。** 编译出的 eBPF 内存安全（verifier 证明），并精化它的源码（原样源码靠翻译确认，改过的源码靠差分效果）。

**证明方法。** 先是局部的两版本义务：共享不变量（每个版本在它写的每个共享键上保持对方的表示不变量，即两版本 rely-guarantee）；效果（在共享键上两个版本的效果相同或可交换，否则效果限于版本自己拥有的键）；向后兼容（新版本能写出的每个状态旧版本都接受，回滚因此可以从那里继续）；边界与退役（只在操作边界切换，绑定跟着对象走，旧代码在静止后才退役）。然后一个组合定理：每个版本都满足局部义务时，上面的保证对任意数量的版本、任意作用域、任意切换和回滚序列成立。Cordis 的保持、恢复精确、顺序和解析一致性结果被推广到作用域和真并发 [45]。Cordis 假设的运行时中介在内核里换成三件事：每个逻辑操作在最外层绑定点解析一次，内层绑定点和排队的工作继承这个决定；缓存的选择只在规则纪元改变后的静止点改变；旧代码保留到栈检查把它退役。

### 4.8 性能设计

数据零拷贝，布局与源码相同，所以剩下的代价和对策是：代码质量（LLVM 在 BPF 后端之前按 O2 优化，JIT 一对一映射；BPF 寄存器少、缺向量指令，字符串和拷贝循环用单条指令的 KOperation）；调用（组件内直接 BPF 调用，跨组件在发布时把调用点补丁成被调者入口，路径上只有直接调用）；切换（用静止状态检测，普通调用零额外代价）；内联（LTO 在组件内自由内联，分组让热边留在组件内）；为 verifier 塑形的代码（空检查和边界来自源码或 verifier 事实，循环靠源码进度契约终止，代码里保持源码原样）。

---

## 5 实现

eBPFOS 基于 Linux 7.1.8 和 LLVM。编译器由 C++ 写的 LLVM pass 和 libbpf 的 C API（处理 BTF）组成；内联汇编的提升用 LLVM MC。verifier 和 x86-64 JIT 是内核自己的，在构建时运行；JIT 产生可重定位目标代码，由链接器放进镜像。运行时（加载、链接、纪元、迁移、回滚、上下文定型）本身也是编译出的组件加 KOperation。Linux 的配置按功能逐级累加，从只有 BusyBox 与 virtio 的最小配置，到网络、文件系统、容器隔离、BPF，直到完整配置；同一个测量命令对每个配置报告六个数：定义数、编译数、启动即运行数、已验证数、可热替换数、原生数。形式化部分用 Lean 机械化，每条规则写明实现它的内核或运行时代码，每个假设写明由哪个链接时检查来满足。

---

## 6 评估

评估回答下面的问题。第 6.1 节是系统本身的三个问题，第 6.2 到 6.6 节是五个 case study，每个 case study 都按“需求、今天的做法与代价、eBPFOS 的做法、实验、新在哪里、前提与风险”来写。所有对照都在同一台机器、同一份 Linux 源码的原生构建上进行。

### 6.1 系统本身

- **Q1 完整性与忠实度。** 每个配置有多少定义编译、启动即运行、通过验证、可热替换；编译出的内核与同源原生内核在 LTP、内核自测和真实应用上的输出是否逐例一致。
- **Q2 稳态开销。** nginx、Redis、PostgreSQL 在编译出的镜像上与原生相比的吞吐和尾延迟，十对交替配对；开销拆到函数体、调用和入口。
- **Q3 切换的代价与保证。** 在 nginx、Redis、PostgreSQL 运行到一半时，分别按进程、按文件、按请求切换组件版本并回滚：失败请求必须为零，记录切换前、中、后的吞吐和 p99、切换与回滚耗时、数据完整性（PostgreSQL 用 pg_amcheck），以及“另一方始终运行自己的版本”。

### 6.2 Case study 1：实时控制环与通用负载在同一个 Linux 上

**需求。** 机器人、工业控制器和汽车域控制器为了成本和功耗，把 1 kHz 量级、抖动预算几十微秒的控制环，与感知、规划、日志、网络和人机界面放在同一颗多核 SoC 上 [57]。ROS 2 已是机器人的通用中间件，控制环（ros2_control）和感知节点运行在同一个系统里 [58]。

**今天的做法与代价。**
- 整机 PREEMPT_RT [52]：所有进程都换成实时内核的行为，spinlock 变成可睡眠、带优先级继承的 rt_mutex，中断全部线程化，通用负载为此付出吞吐；ROS 2 的研究同时指出它只改善中断和调度延迟，执行器层的仲裁要另做，并且要求整个系统换内核 [59][60]。
- 双内核 Xenomai/RTAI [53]：实时任务运行在共核上，使用专门的 API 和 RTDM 驱动；实时任务一旦调用普通 Linux 服务就退出实时域；同一个设备要维护两套驱动。
- 分区虚拟化 Jailhouse、Bao、ACRN [54][55][56]：CPU、内存、设备静态切分，实时分区运行 RTOS 或第二个 Linux；两套操作系统、两套驱动，分区之间只经共享内存或虚拟网络通信。

**eBPFOS 的做法。** 控制进程绑定一个“实时组合”的视图，其他进程用通用视图，同一个 Linux、同一套驱动：
- 控制进程进入内核的路径（clock_nanosleep、futex、epoll、它的设备 read/write/ioctl）在它的视图里绑定完全抢占的模型（第一层：同源、不同的 static call 绑定）；
- 它设备的中断处理在它的视图里按线程化方式绑定，线程优先级随控制进程；
- 它私有的对象（自己的 eventfd、管道、定时器、设备文件）使用面向实时的实现（第二层：视图私有对象）；
- 它排队的延迟工作继承它的视图，在它所在的 CPU 上处理；
- 运行队列、页分配器这类共享状态（第三层）保持一个实现；控制进程按实时惯例预分配并锁定内存、隔离 CPU，热路径避开与通用进程共享的锁。仍然共享的锁是这个 case study 要正面回答的问题：先测出只用第一、二层差异能把最坏延迟压到哪里，再决定哪些锁需要第三层证明。

**实验。**
- 应用：ros2_control 的 1 kHz 控制环驱动真实伺服或其硬件在环仿真；同机通用负载是真实应用：CPU 上的视觉感知流水线、rosbag2 把传感器数据录到磁盘、视频经网络推流、一个 PostgreSQL 记录生产数据。
- 对照：原生 Linux（默认的 lazy 抢占）；原生 PREEMPT_RT；Xenomai 共核；Jailhouse 分区（实时 Linux 分区加通用 Linux 根分区）；eBPFOS 只给控制进程实时视图。
- 指标：控制周期抖动的最大值和 99.99 分位、每小时错过截止期的次数（24 小时连续运行）；通用应用的吞吐（感知帧率、录制带宽、数据库事务率）相对原生通用内核的比例；需要维护的第二套内核和驱动数量。
- 额外一组：调试期控制进程先用通用视图，进入运行期时在线切到实时视图；运行中更新控制进程用到的一个内核路径，机器人保持运行。
- 判据：控制环的最坏延迟落在 PREEMPT_RT 的同一量级，同时通用应用的吞吐保持在原生通用内核的水平；整个系统只有一个内核和一套驱动。

**新在哪里。** PREEMPT_RT 是整机的选择，双内核和分区是两套系统。sched_ext 和 PeeR 能调度任务或 eBPF 程序 [12][18]，内核态的抢占点、中断处理方式和锁的实现编译在代码里，在任何钩子之外。按进程选择这些行为、同时共享一个内核和一套驱动，已有工作里找不到。

**前提与风险。** 最坏延迟受硬件（SMI、缓存）和共享锁影响；第三层差异需要证明；目前只有 x86-64 的 JIT，机器人常用的 ARM64 需要另一个 JIT 后端。

### 6.3 Case study 2：数据库与延迟敏感服务各用各的抢占模型

**需求。** Linux 7.0 去掉 PREEMPT_NONE 之后，PostgreSQL 在 96 核 Graviton4 上的 pgbench 吞吐约为原来的一半；分析把原因归到持有用户态自旋锁的后端在缺页处理中被抢占，其他后端随之空转 [61]。同一台机器上的 Web 服务、交互式服务需要的恰恰是可抢占的内核。维护者给出的方向是让 PostgreSQL 改用 rseq 时间片扩展，社区里也有人反对“用 7.0 才有的新机制去修 7.0 才出现的回归” [61]。

**今天的做法与代价。** PREEMPT_DYNAMIC 让同一个内核二进制在启动时用 preempt= 选择 none、voluntary、full 或 lazy [62]，选择作用于整台机器；7.0 之后 none 在主要架构上也消失了。rseq 时间片扩展需要修改应用。sched_ext 管的是调度决策，内核态是否可被抢占由编译在内核代码里的检查决定，它碰不到。

**eBPFOS 的做法。** PREEMPT_DYNAMIC 本来就把抢占模型做成一组 static call（preempt_schedule、cond_resched、might_resched、中断返回时的 irqentry_exit_cond_resched）[62]；在 eBPFOS 里 static call 是发布时绑定的直接调用（第 4.1 节），可以按视图绑定。PostgreSQL 的视图绑定 none 模型，Web 服务的视图绑定 lazy 或 full。中断返回时是否抢占，由被中断任务的视图决定。两个模型都是同一份源码的合法配置，preempt_count 在两者中都照常维护，这属于第一层差异。

**实验。**
- 应用：PostgreSQL（pgbench，复现报告里的配置）与 nginx（wrk 测 p99、p999）和 Redis（memtier 测 p99）同机。
- 两种放置：各自的 cpuset（常见的部署方式）；共享 CPU（量化同 CPU 上仍然存在的相互影响）。
- 对照：全机 lazy（7.0 默认）；全机 none（保留 none 的内核上用 preempt=none）；PostgreSQL 改用 rseq 时间片扩展；eBPFOS 按视图绑定。
- 运行中切换：pgbench 运行到一半时把 PostgreSQL 的视图从 lazy 切到 none 再切回，观察吞吐在几秒内随之变化。
- 判据：PostgreSQL 的吞吐达到全机 none 的水平，同时 nginx 和 Redis 的尾延迟保持在全机 lazy 的水平，应用代码保持原样。

**新在哪里。** 抢占模型过去一直是编译期或启动期的整机选择；按进程选择它、并在运行中切换，已有工作里找不到。

**前提与风险。** 共享 CPU 时，none 进程的内核段仍会推迟同 CPU 上的其他任务，这是语义本身决定的，实验如实报告；结论的主要形式是“各自 cpuset 下两边都拿到最优值”。

### 6.4 Case study 3：agent 用普通用户权限改写只作用于自己的内核

**需求。** agent 已经在为具体负载改写系统行为：SchedCP 用 LLM agent 生成 sched_ext 调度器并验证后部署 [66]；页缓存、分页、缺页处理都出现了由应用定义策略的工作 [14][16][17]。编码 agent 通常以普通用户身份运行在容器或 CI 沙箱里，它们的负载（大仓库构建、海量小文件的路径查找与 stat、测试框架的管道和事件唤醒）恰好落在内核里，而改内核需要 root、改了就作用于整台机器。

**今天的做法与代价。** root 加载模块或 livepatch，作用于全机、绕过静态检查 [30]；BPF token 把 BPF 委托给用户命名空间，范围是已有的程序类型和钩子 [23]；sched_ext 子调度器把调度器委托给 cgroup，CPU 能力可授予可收回，范围是调度 [13]；虚拟机或 microVM 给 agent 一个私有内核，代价是一整个内核和与宿主共享对象的能力。

**eBPFOS 的做法。** agent 为自己的操作会到达的任意内核函数提交新版本；verifier 检查它，普通用户提交的版本只接受已验证层；版本只发布到 agent 自己的视图；跨作用域互不干扰（第 4.7 节保证 3）把影响限制在它的作用域；任何时候都可以回滚。触及第三层共享状态的版本需要证明，普通用户提交时直接拒绝。

**实验。**
- 应用：真实的编码 agent 执行真实任务，例如在大型仓库上构建并运行测试套件（Linux 内核构建、一个大型单体仓库的测试）。agent 用 perf 或 bpftrace 剖析自己的负载，找到热的内核路径，写出特化版本并提交。
- 同机租户：nginx 和 PostgreSQL 一直运行。
- 对照：原生内核；同一批提议中能用 BPF token 加现有钩子（struct_ops、sched_ext、cache_ext）表达的部分；给 agent 一个 microVM。
- 注入错误：在 agent 的提议里注入内存错误和逻辑错误。
- 指标：任务完成时间；提议被接受、被拒绝的比例与原因；内存错误在发布前被拒；逻辑错误只影响 agent 自己（同机租户的 p99 和数据完整性保持原样）；回滚时间。
- 判据：一部分有收益的提议只有在“任意内核函数”这个范围里才能表达；所有注入的内存错误在运行前被拒；同机租户在整个过程中保持原样。

**新在哪里。** 可改的范围是任意内核函数，权限按作用域隔离、普通用户即可，变更经过验证、在线生效、可回滚。已有工作把范围限定在预先设计的钩子上，或者需要 root，或者给 agent 一个独立的内核。

**前提与风险。** 依赖 verifier 的可靠性 [24]；逻辑错误会被接受，只是它的后果限于 agent 自己；威胁模型针对善意 agent 的错误，恶意提交者在范围之外，这与今天主流发行版对普通用户 eBPF 的立场一致。

### 6.5 Case study 4：内核改动在同一台机器上按进程灰度发布

**需求。** 一个内核改动是否伤害某个真实负载，测试往往发现得太晚：7.0 的抢占回归是在发布之后由用户报告的 [61]。大规模部署按机器分批升级内核，在不同机器之间比较；硬件和负载的差异会淹没小的回归，发现回归之后的回滚意味着重启。

**今天的做法与代价。** livepatch 和 Ksplice 以函数为单位修补，过渡完成后全局一个版本，适合小的安全修复 [30][31]；KUP 和 LUO/KHO 通过 checkpoint/restore 或 kexec 换整个内核，伴随停机 [34][35]；Plugsched、Enoki 只覆盖调度器 [36][37]；按线程的多代码共存（WfPatch）和多版本执行（Mvedsua）都在用户态 [39][41]。

**eBPFOS 的做法。** 把一个上游改动涉及的组件编译成新版本，只发布到一个服务的视图（金丝雀），机器上的其他服务继续用旧版本；两组在同一硬件、同一时间、交错地运行，直接比较；结果好就推广到全局，结果坏就回滚，全程在线。改动属于第一、二层差异时直接可做；属于第三层时需要证明，这类改动按全局切换处理。

**实验。**
- 改动：从上游回归跟踪记录中挑三到五个有明确修复提交、影响真实应用的回归，覆盖抢占、页缓存或预读、网络协议、文件系统；7.0 的抢占回归是其中一个。
- 应用：nginx、Redis、PostgreSQL 同机，各自在运行到一半时被选为金丝雀，按进程、按文件、按请求三种粒度发布新版本。
- 对照：同机按进程 A/B 与跨机器 A/B 比较；整机 livepatch。
- 指标：发现回归所需的时间和统计功效（同机交错 A/B 对跨机器 A/B）；切换和回滚中的失败请求数（应为零）、数据完整性；推广到全局和回滚的耗时。
- 判据：同机 A/B 以更短的时间、更小的样本检出回归；金丝雀之外的服务在整个过程中保持旧版本的行为。

**新在哪里。** 同一个内核里多个版本按进程并发运行在共享对象上、经验证、可在线推广或回滚，使“在生产机器上对内核改动做 A/B”第一次成为可能。已有的内核活更新是全局一个版本，多版本共存的工作都在用户态。

**前提与风险。** 适用范围取决于改动落在哪一层；第三层的改动比例需要如实统计。

### 6.6 Case study 5：可信服务与低信任租户各用各的漏洞缓解

**需求。** 针对瞬态执行攻击的缓解（retpoline、return thunk 与调用深度跟踪、IBRS、页表隔离）编译或在启动时打补丁进每个内核函数，用 mitigations= 整机选择。它们的代价很大：Phoronix 在 Retbleed 缓解发布时测得 PostgreSQL 等数据库和上下文切换明显变慢，受影响的是 Skylake 到 Coffee Lake 和 Zen 2 及更早的处理器 [64]。一台机器上同时有可信服务和低信任租户时，可信服务也要为所有缓解付费，或者整机关掉缓解。

**今天的做法与代价。** mitigations= 是整机开关；prctl 的推测执行控制只覆盖存储旁路和间接分支推测，并且只在支持的平台上按任务生效 [63]；core scheduling 让 SMT 兄弟线程只运行同一信任域的任务 [65]；专用主机按机器隔离。

**eBPFOS 的做法。** 同一份源码编译两次：带缓解和去掉缓解（第一层，同源、不同代码生成）。可信服务的视图绑定去掉缓解的版本，低信任租户保持全部缓解；CPU 层面用 core scheduling 和信任域切换时的 IBPB 隔离预测器状态，让低信任方训练出的预测器状态触及可信服务的内核执行之前就被清掉。

**实验。**
- 应用：Redis、PostgreSQL、nginx 作为可信服务，与运行混合负载的低信任容器同机。
- 平台：受影响最大的 Skylake 一代 Intel 和 Zen 2，加一款当前的处理器。
- 对照：整机 mitigations=on；整机 mitigations=off（性能上界，安全上留下全部风险）；可信服务独占主机。
- 指标：可信服务的吞吐和尾延迟；低信任租户的性能；安全验证用公开的 Spectre v2 和 Retbleed 概念验证代码，从低信任一侧攻击可信服务和其他租户。
- 判据：可信服务接近 mitigations=off 的性能，低信任租户保持 mitigations=on 的防护，概念验证代码在两种情况下都失败。

**新在哪里。** 已有的按任务控制只覆盖少数可以用 MSR 位开关的推测特性；编译进每个函数的缓解只能整机选择。按进程选择任意一种编译进代码的缓解，已有工作里找不到。

**前提与风险。** 安全论证依赖信任域之间的预测器隔离，需要把论证写严，并请安全方向的人审查；结论只覆盖被测的攻击类别。

---

## 7 讨论与局限

**已验证的比例。** 保证在已验证层上最强；受信层的代码按 Linux 自己的纪律运行，保证写成“在受信层满足契约的前提下”。提高已验证比例的手段是通用的惯用法降级和 KOperation 语义，按类别推进。

**第三层差异。** 共享全局状态上的按视图差异需要两实现交错下的证明。五个 case study 的设计先用第一、二层；需要第三层的地方单独说明并给出证明或改成全局切换。

**汇编与原生代码。** 终态里只有汇编入口和 KOperation 保持原生；在此之前，LLVM BPF 后端或 JIT 还处理不了的函数按分阶段计划保持原生，并在每个配置的六个数里如实报告。

**verifier 的可靠性。** verifier 的缺陷会直接削弱已验证层的保证 [24]；验证 verifier 本身的工作 [25][68] 与本设计互补。

**内存。** 每个视图增加的是与其他视图不同的那部分组件代码；共享的组件在各视图里是同一份程序。

**社区接受度。** 主线目前接受的是窄的 BPF 策略插件加回退（sched_ext）和 Rust 作为第二语言；“整个内核可替换”需要以可上游的通用 verifier 规则为起点逐步推进。

**更多场景。** 同一机制还支持按进程的调试内核：只给一个可疑进程的内核路径打开 KASAN 或 lockdep 类插桩，其他进程照常运行，在生产环境里定位只在生产中出现的错误。这个场景依赖分配器维护影子内存，属于第三层，留作后续工作。

---

## 8 相关工作

第 2.2 节已按路线比较；这里按 eBPFOS 的每个设计点归纳最接近的工作。

**按作用域的多版本。** sched_ext 子调度器是上游最接近的设计：按 cgroup 选择调度器、父子之间委托 CPU 能力，范围限于调度且出错退回公平调度类 [12][13]。struct_ops 的 TCP 拥塞控制按 socket 选择算法，范围限于拥塞控制。cache_ext 按 cgroup 选择页缓存淘汰策略 [14]。MultiK 和 FACE-CHANGE 按应用切换内核代码视图，目的在于缩小攻击面，进程启动时固定或依赖虚拟机 [49][50]。WfPatch 让不同线程运行不同代码代并共享数据 [39]。eBPFOS 把按作用域的多版本推广到任意组件，并给出共享内存、真并发下的保证。

**内核活更新。** Ksplice、livepatch、K42、DynAMOS、KUP、LUO/KHO、Plugsched、Enoki、Bento [31][30][32][33][34][35][36][37][38]。eBPFOS 的差别：替换单位是任意组件；新版本在链接前经 verifier 检查；多个版本并存；切换带效果账本和可回滚保证。

**安全扩展与验证。** PCC、SVA、LXFI、KSplit 提供了“加载时证明、运行时零检查”和“把商用内核放到可检查的表示上”的先例 [26][27][28][29]；KFlex、Rex、BCF 扩展了 eBPF 扩展的表达力与 verifier 的精度 [19][20][21]；inlinable kfuncs 把内核 C 编成 BPF 交给 verifier [22]。eBPFOS 把整个内核作为编译对象，verifier 的结论作为验证层级的标签。

**组件化与安全语言内核。** Theseus、RedLeaf、Asterinas、Atmosphere、seL4、Tock、Unikraft、FlexOS、Lupine、OSKit、Flux [1][3][2][4][5][6][7][8][9][10][11]。eBPFOS 从现有的整体式 Linux 出发，保持 ABI 和生态，得到组件化的结构。

**动态更新理论。** Ginseng、Proteus、上下文效果的版本一致性、Cordis [42][43][44][45]。eBPFOS 的形式化把它们从“一个时刻一个版本”和“运行时中介”推广到“多作用域并发版本”和“零中介的共享内存”。

**按应用特化。** Synthesis、Synthetix、Morpheus、SHARD [46][47][48][51]。eBPFOS 的第一层差异就是特化，区别在于它运行在一个与 Linux 兼容的内核里，与其他视图共享对象，并能在运行中改变。

**实时与混合关键度。** PREEMPT_RT、Xenomai、Jailhouse、Bao、ACRN、ROS 2 执行器 [52][53][54][55][56][58][59][60]。eBPFOS 在一个内核里按进程给出实时行为。

**agent 与操作系统。** SchedCP 用 agent 生成调度器 [66]，KernelGPT 用 LLM 生成内核模糊测试规格 [67]。eBPFOS 给 agent 一个范围更大、隔离到作用域的改写面。WebAssembly 组件模型 [71] 在用户态给出“可组合、可替换的组件”这一目标形态，eBPFOS 把它带到内核。

---

## 9 结论

eBPFOS 把原样的 Linux 整体编译成由内核自己的 verifier 检查的 eBPF，让内核的每一部分都成为可按作用域组合、可在运行中替换的组件。这使一类长期只能整机选择的内核行为（抢占模型、实时语义、漏洞缓解、内核版本本身）第一次可以按进程选择，并让 agent 用普通用户权限安全地改写只作用于自己的内核。五个 case study 用真实应用检验这些能力，并与各自领域的已有方案直接对比。

---

## 参考文献

已提交的论文在 `archive/research/2026-11-14-componentized-os/papers/` 下，文件名写在每条末尾。

[1] K. Boos et al. Theseus: an Experiment in Operating System Structure and State Management. OSDI 2020. https://www.usenix.org/system/files/osdi20-boos.pdf （theseus-osdi20.pdf）
[2] Y. Peng et al. Asterinas: A Linux ABI-Compatible, Rust-Based Framekernel OS. USENIX ATC 2025. https://arxiv.org/abs/2506.03876 （asterinas-framekernel-atc25-arxiv2506.03876.pdf）
[3] V. Narayanan et al. RedLeaf: Isolation and Communication in a Safe Operating System. OSDI 2020. https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf （redleaf-osdi20.pdf）
[4] Atmosphere: a verified Rust microkernel. SOSP 2025. https://mars-research.github.io/doc/2025-sosp-atmo.pdf （atmosphere-sosp25.pdf）
[5] G. Klein et al. Comprehensive Formal Verification of an OS Microkernel. ACM TOCS 2014. https://sel4.org/Research/pdfs/comprehensive-formal-verification-os-microkernel.pdf
[6] A. Levy et al. Multiprogramming a 64 kB Computer Safely and Efficiently (Tock). SOSP 2017. https://tockos.org/assets/papers/tock-sosp2017.pdf （tock-sosp17.pdf）
[7] S. Kuenzer et al. Unikraft: Fast, Specialized Unikernels the Easy Way. EuroSys 2021. https://arxiv.org/abs/2104.12721 （unikraft-eurosys21-arxiv2104.12721.pdf）
[8] H. Lefeuvre et al. FlexOS: Towards Flexible OS Isolation. ASPLOS 2022. https://arxiv.org/abs/2112.06566 （flexos-asplos22-arxiv2112.06566.pdf）
[9] H.-C. Kuo et al. A Linux in Unikernel Clothing (Lupine). EuroSys 2020. https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf （lupine-eurosys20.pdf）
[10] B. Ford et al. The Flux OSKit: A Substrate for Kernel and Language Research. SOSP 1997. https://bford.info/pub/os/oskit-sosp16.pdf （oskit-sosp97.pdf）
[11] Flux：把 Linux 子系统基本原样地做成高性能库操作系统。SOSP 2026（清华）。论文列表：https://pchaigno.github.io/academic/2026/08/03/sosp-2026-papers.html
[12] Linux 内核文档：Extensible Scheduler Class (sched_ext)。https://docs.kernel.org/scheduler/sched-ext.html
[13] T. Heo. sched_ext cgroup sub-scheduler 补丁集 v3（2026-03）https://lkml.iu.edu/2603.0/07531.html ；Capability-based CPU delegation, LWN https://lwn.net/Articles/1081314/ ；Linux 7.3 完成，Phoronix https://phoronix.com/news/Linux-7.3-sched-ext
[14] T. Zussman et al. cache_ext: Customizing the Page Cache with eBPF. SOSP 2025. https://arxiv.org/abs/2502.02750 （cache_ext-sosp25-arxiv2502.02750.pdf）
[15] Y. Zhong et al. XRP: In-Kernel Storage Functions with eBPF. OSDI 2022. https://www.usenix.org/conference/osdi22/presentation/zhong （xrp-osdi22.pdf）
[16] PageFlex: Flexible and Efficient User-space Delegation of Linux Paging Policies with eBPF. USENIX ATC 2025. https://www.usenix.org/conference/atc25/presentation/yelam （pageflex-atc25.pdf）
[17] It's the Kernel's Fault!（bpf_fault，用 eBPF 自定义缺页处理）。SOSP 2026 最佳论文；早期报告：https://pchaigno.github.io/assets/ebpf24-slides/ebpf24_slides-zussman.pdf （bpf_fault-ebpf24-slides.pdf）
[18] J. Carin et al. PeeR: First-Class Scheduling for Latency-Critical eBPF Applications. OSDI 2026. https://www.usenix.org/conference/osdi26/presentation/carin （peer-osdi26.pdf）
[19] K. K. Dwivedi et al. Fast, Flexible, and Practical Kernel Extensions (KFlex). SOSP 2024. https://rishabh246.github.io/files/kflex.pdf （kflex-sosp24.pdf）
[20] J. Jia et al. Rex: Closing the language-verifier gap with safe and usable kernel extensions. USENIX ATC 2025. https://www.usenix.org/conference/atc25/presentation/jia （rex-atc25.pdf）
[21] H. Sun et al. Prove It to the Kernel: Precise Extension Analysis via Proof-Guided Abstraction Refinement (BCF). SOSP 2025. https://haosun.info/assets/pdf/BCF.pdf （bcf-sosp25.pdf）
[22] E. Zingerman. bpf: inlinable kfuncs（RFC，2024-11）。https://patchwork.kernel.org/project/netdevbpf/cover/20241107175040.1659341-1-eddyz87@gmail.com ；LWN https://lwn.net/Articles/997401/
[23] A. Nakryiko. BPF token（Linux 6.9）。LWN https://lwn.net/Articles/947723/
[24] eBPF verifier 缺陷研究。IEEE S&P 2025. https://www.nebelwelt.net/files/25Oakland.pdf （ebpf-verifier-bugs-sp25.pdf）
[25] Brown University. eBPF verifier 安全性研究（2025）。https://cs.brown.edu/~malte/pub/papers/2025-ebpf-verifier-safe.pdf （ebpf-verifier-safe-brown25.pdf）
[26] G. Necula, P. Lee. Safe Kernel Extensions Without Run-Time Checking. OSDI 1996. https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking （pcc-osdi96.pdf）
[27] J. Criswell et al. Secure Virtual Architecture. SOSP 2007. https://llvm.org/pubs/2007-SOSP-SVA.pdf （sva-sosp07.pdf）
[28] Y. Mao et al. Software Fault Isolation with API Integrity and Multi-Principal Modules (LXFI). SOSP 2011. https://pdos.csail.mit.edu/papers/lxfi:sosp11.pdf （lxfi-sosp11.pdf）
[29] Y. Huang et al. KSplit: Automating Device Driver Isolation. OSDI 2022. https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf （ksplit-osdi22.pdf）
[30] Linux 内核文档：Livepatch（一致性模型）。https://docs.kernel.org/livepatch/livepatch.html
[31] J. Arnold, M. F. Kaashoek. Ksplice: Automatic Rebootless Kernel Updates. EuroSys 2009. https://pdos.csail.mit.edu/papers/ksplice:eurosys.pdf （ksplice-eurosys09.pdf）
[32] A. Baumann et al. Providing Dynamic Update in an Operating System (K42). USENIX 2005. https://www.usenix.org/legacy/event/usenix05/tech/general/full_papers/baumann/baumann_html/ （k42-dynamic-update-usenix05.pdf）
[33] K. Makris, K. D. Ryu. Dynamic and Adaptive Updates of Non-Quiescent Subsystems in Commodity Operating System Kernels (DynAMOS). EuroSys 2007. https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf
[34] S. Kashyap et al. Instant OS Updates via Userspace Checkpoint-and-Restart (KUP). USENIX ATC 2016. https://www.usenix.org/conference/atc16/technical-sessions/presentation/kashyap （kup-atc16.pdf）
[35] Linux 内核文档：Live Update Orchestrator 与 Kexec HandOver。https://docs.kernel.org/core-api/liveupdate.html ；https://docs.kernel.org/core-api/kho/abi.html
[36] T. Ma et al. Efficient Scheduler Live Update for Linux Kernel with Modularization (Plugsched). ASPLOS 2023. https://doi.org/10.1145/3582016.3582054 ；代码 https://github.com/aliyun/plugsched
[37] S. Miller et al. High Velocity Kernel Scheduler Development (Enoki). EuroSys 2024. https://foci.uw.edu/papers/eurosys24-enoki.pdf （enoki-ekiben-eurosys24-arxiv2306.15076.pdf）
[38] S. Miller et al. High Velocity Kernel File Systems with Bento. FAST 2021. https://www.usenix.org/conference/fast21/presentation/miller （bento-fast21.pdf）
[39] F. Rommel et al. From Global to Local Quiescence: Wait-Free Code Patching of Multi-Threaded Processes (WfPatch). OSDI 2020. https://www.usenix.org/system/files/osdi20-rommel.pdf （wfpatch-osdi20.pdf）
[40] B. Heinloth et al. Luci: Loader-based Dynamic Software Updates for Off-the-shelf Shared Objects. USENIX ATC 2023. https://www.usenix.org/system/files/atc23-heinloth.pdf （luci-atc23.pdf）
[41] L. Pina et al. Mvedsua: Higher Availability Dynamic Software Updates via Multi-Version Execution. ASPLOS 2019. https://www.cs.umd.edu/~mwh/papers/mvedsua.pdf （mvedsua-asplos19.pdf）
[42] I. Neamtiu et al. Practical Dynamic Software Updating for C (Ginseng). PLDI 2006. https://www.cs.umd.edu/~mwh/papers/ginseng.pdf （ginseng-pldi06.pdf）
[43] G. Stoyle et al. Mutatis Mutandis: Safe and Predictable Dynamic Software Updating (Proteus). POPL 2005/TOPLAS 2007. https://www.cs.umd.edu/~mwh/papers/proteus-popl.pdf （proteus-popl07.pdf）
[44] I. Neamtiu et al. Contextual Effects for Version-Consistent Dynamic Software Updating and Safe Concurrent Programming. POPL 2008. https://www.cs.ucr.edu/~neamtiu/pubs/popl08neamtiu.pdf （version-consistency-popl08.pdf）
[45] Shi, Zhang, Cui. Cordis: A Programming Paradigm for Spatiotemporal Composability. arXiv 2608.25512. https://arxiv.org/abs/2608.25512 （cordis-arxiv2608.25512.pdf）
[46] C. Pu, H. Massalin, J. Ioannidis. The Synthesis Kernel. Computing Systems 1988. https://www.usenix.org/legacy/publications/compsystems/1988/win_pu.pdf （synthesis-cs88.pdf）
[47] C. Pu et al. Optimistic Incremental Specialization: Streamlining a Commercial Operating System (Synthetix). SOSP 1995. https://faculty.cc.gatech.edu/~calton/publications/sosp95.pdf （synthetix-sosp95.pdf）
[48] S. Miano et al. Domain Specific Run Time Optimization for Software Data Planes (Morpheus). ASPLOS 2022. https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf （morpheus-asplos22.pdf）
[49] H. Kuo et al. MultiK: A Framework for Orchestrating Multiple Specialized Kernels. arXiv 1903.06889. https://arxiv.org/abs/1903.06889 （multik-arxiv1903.06889.pdf）
[50] Z. Gu et al. FACE-CHANGE: Application-Driven Dynamic Kernel View Switching in a Virtual Machine. DSN 2014. https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf （face-change-dsn14.pdf）
[51] M. Abubakar et al. SHARD: Fine-Grained Kernel Specialization with Context-Aware Hardening. USENIX Security 2021. https://www.usenix.org/conference/usenixsecurity21/presentation/abubakar （shard-usenixsec21.pdf）
[52] PREEMPT_RT 合入 Linux 6.12。Phoronix https://phoronix.com/news/Linux-6.12-Does-Real-Time ；LWN https://lwn.net/Articles/992185/
[53] Xenomai 项目。https://xenomai.org/
[54] R. Ramsauer et al. Look Mum, no VM Exits! (Almost)（Jailhouse）。OSPERT 2017. https://arxiv.org/abs/1705.06932 （jailhouse-ospert17-arxiv1705.06932.pdf）
[55] J. Martins et al. Bao: A Lightweight Static Partitioning Hypervisor for Modern Multi-Core Embedded Systems. NG-RES 2020. https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.NG-RES.2020.3 （bao-ngres20.pdf）
[56] Project ACRN。https://projectacrn.org/
[57] A. Burns, R. I. Davis. Mixed Criticality Systems: A Review. https://www-users.york.ac.uk/~ab38/review.pdf （mixed-criticality-review-burns-davis.pdf）
[58] C. San Vicente Gutiérrez et al. Towards a distributed and real-time framework for robots: Evaluation of ROS 2.0 communications for real-time robotic applications. arXiv 1809.02595. https://arxiv.org/abs/1809.02595 （ros2-rt-communication-arxiv1809.02595.pdf）
[59] 基于全局就绪队列的速率单调 ROS 2 执行器。arXiv 2603.18238. https://arxiv.org/abs/2603.18238 （ros2-rm-executor-arxiv2603.18238.pdf）
[60] H. Teper et al. ROS 2 执行器中的 anytime 处理。TU Dortmund 2026. https://daes.cs.tu-dortmund.de/storages/daes-cs/r/publications/teper2026anytime.pdf （ros2-anytime-teper26.pdf）
[61] AWS Engineer Reports PostgreSQL Performance Halved By Linux 7.0. Phoronix https://phoronix.com/news/linux-7.0-aws-postgresql-drop ；LKML 讨论 https://lkml.iu.edu/hypermail/linux/kernel/2604.0/06736.html
[62] PREEMPT_DYNAMIC 与 preempt= 启动参数。LKML https://lkml.iu.edu/hypermail/linux/kernel/2102.1/02814.html ；LWN https://lwn.net/Articles/944686
[63] Linux 内核文档：Speculation Control（PR_SET_SPECULATION_CTRL）。https://docs.kernel.org/userspace-api/spec_ctrl.html ；man https://man7.org/linux/man-pages/man2/PR_SET_SPECULATION_CTRL.2const.html
[64] Benchmarking The Linux Mitigated Performance For Retbleed. Phoronix https://www.phoronix.com/review/retbleed-benchmark
[65] Linux 内核文档：Core Scheduling。https://docs.kernel.org/admin-guide/hw-vuln/core-scheduling.html
[66] Towards Agentic OS: An LLM Agent Framework for Linux Schedulers (SchedCP). arXiv 2509.01245. https://arxiv.org/abs/2509.01245 （schedcp-arxiv2509.01245.pdf）
[67] C. Yang et al. KernelGPT: Enhanced Kernel Fuzzing via Large Language Models. ASPLOS 2025. https://yangchenyuan.github.io/files/ASPLOS25-KernelGPT.pdf （kernelgpt-asplos25.pdf）
[68] H. Vishwanathan et al. Verifying the Verifier: eBPF Range Analysis Verification (Agni). CAV 2023. https://people.cs.rutgers.edu/~sn349/agni/
[69] J. Humphries et al. ghOSt: Fast & Flexible User-Space Delegation of Linux Scheduling. SOSP 2021. https://doi.org/10.1145/3477132.3483542
[70] Linux 内核文档：Kexec HandOver ABI。https://docs.kernel.org/core-api/kho/abi.html
[71] Bytecode Alliance. Why the Component Model? https://component-model.bytecodealliance.org/design/why-component-model.html
