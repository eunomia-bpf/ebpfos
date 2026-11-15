# 现实问题调研（进行中，2026-11-14 23:55 UTC 起）

运营者："这几个你再仔细考虑一下, 能不能也看看别的一些现在的问题?"、"现实问题调研还没开始。????? 必须立刻去做, 以后记住"。每条写明：现象和出处、今天怎么办、传统 eBPF 能否做到、eBPFOS 能做什么、可测的真实应用。状态：已核实 / 待核实。

## 已核实

1. 容器靠内核漏洞逃逸，io_uring 首当其冲。Google 2023 年公布：其 kCTF 漏洞奖励计划收到的利用约 60% 针对 io_uring，已付约 100 万美元；ChromeOS 关闭 io_uring，Android 用 seccomp 让应用够不到，Google 生产服务器关闭，GKE Autopilot 评估默认关闭；Docker 默认 seccomp 配置也移除了 io_uring。数据库等应用需要 io_uring。今天：整机关或开；seccomp 只能整体拦系统调用。eBPF：只能在钩子上拦。eBPFOS：不可信视图只执行已验证代码，可信进程照用 io_uring（case study 5）。出处：security.googleblog.com/2023/06/learnings-from-kctf-vrps-42-linux.html；Phoronix Google-Restricting-IO_uring；oss-security 2023-06-17。
2. 同机应用对全局 sysctl 要求相反：Redis 文档要求 vm.overcommit_memory=1（否则后台保存和复制可能失败，日志告警），PostgreSQL 文档建议 2 以免 postmaster 被 OOM killer 杀掉；ClickHouse 托管 Postgres 全部用 2。两者同机只能选一个（Server Fault 讨论、pgsql-performance 邮件列表）。eBPF：BPF LSM 的 vm_enough_memory 钩子能否对单个进程放宽，待核实。eBPFOS：按进程不同的 overcommit 判断（case study 1 候选）。
3. 加固与性能：init_on_alloc / init_on_free（Potapenko，主线 6471384a）。内核帮助文本：分配清零多数场景 <1%、合成负载最高约 7%；释放清零多数 3-5%；补丁基准里 hackbench 系统时间 +7.62%、内核构建 +8.38%（早期版本 +24%）。今天：启动参数，整机一个值。eBPF：碰不到分配器内部。eBPFOS：只给需要的进程开（case study 1）。
4. 兼容与安全：vm.mmap_min_addr。CVE-2008-0600 之后各发行版把默认值升到 64K；Wine 的 16 位支持需要映射低地址，用户只能把整机改成 0（Ubuntu 开发邮件列表 2008、Launchpad、WineHQ bug）。今天：整机放宽或老程序不能用。eBPF/LSM：只能收紧。eBPFOS：只给 Wine 进程放宽（case study 1）。
5. 内核升级伤到个别应用：Linux 7.0 PostgreSQL 吞吐减半（Phoronix linux-7.0-aws-postgresql-drop；LKML 2604.0/06736）。
6. 只在生产出现的内核错误：在生产跑调试内核后时序改变（Launchpad 1790181）；长时间运行才复现（Jane Street "a higgs bugson"）。
7. 老格式被删：a.out 在 5.1 弃用、5.19 删 x86 部分、6.1 全部删除（Phoronix、LWN）；删除前有用户反对。eBPFOS：只给老程序挂回旧代码。是否仍有真实用户，待核实。
8. GPU 统一内存：NVIDIA UVM 的预取、超额订阅都是驱动模块参数，运行时只读、全局生效（open-gpu-kernel-modules 源码 uvm_perf_prefetch.c、uvm_pmm_gpu.c）。同机的推理服务和训练任务需求不同时只能选一个。驱动代码在钩子之外。与运营者的 GPU 方向工作有交集，值得深入。

## 待核实

- vsyscall=emulate 的真实依赖程序；Android GKI 与多租户新特性需求；LUO/KHO 之外长期运行服务的具体上游改动；rr 等录制回放工具碰到的内核不确定性；共享内核锁导致的租户互扰实例；BPF LSM 能否按进程放宽 overcommit。

## 按"传统 eBPF 能做到"排除

拥塞控制（struct_ops）、调度策略（sched_ext）、页缓存与预读（cache_ext、PageFlex）、透明大页策略（prctl 与 BPF 方案）。

## 第二批核实（2026-11-15 00:10 UTC）

9. BPF LSM 能否按进程放宽 overcommit：vm_enough_memory 钩子在 2024 年改为"0 允许、负数拒绝"，此前正值只表示"按 CAP_SYS_ADMIN 处理"（kernsec 邮件列表 2024-07、2022-11）。所以 BPF LSM 能让某个进程更严或给管理员预留，切换不了一个进程的 overcommit 模式。第 2 条（Redis 与 PostgreSQL）因此成立为"传统 eBPF 做不到"。
10. vsyscall=emulate：glibc 2.13 及更早（CentOS 5、6 镜像）和直接发系统调用的静态程序，在宿主机 vsyscall=none 时段错误，唯一办法是整机启动参数改成 emulate；内核已把 emulate 标为过时（CentOS-virt 邮件列表 2017、Docker、阿里云文档、Debian LXC bug）。eBPFOS：只给老容器挂旧的 vsyscall 处理。
11. 录制回放：rr 不支持 io_uring，因为内核与用户态通过共享内存交互，ptrace 截不到（rr 作者博客与讨论）；共享内存的写入也是 rr 的主要限制。eBPFOS 可为被调试进程提供可记录的内核版本，待进一步论证。
12. Android GKI：每个分支的内核接口固定、长期不变（source.android.com 发布说明），应用拿不到更新内核的特性；证据只说明了机制，缺"某个真实应用因此受限"的实例，仍待核实。
13. 共享内核锁互扰：mmap_lock 竞争是长期问题（LPC 2022 mmap lock scalability、per-VMA 锁、2026 年仍有减少 mmap_lock 竞争的补丁），但多租户互相拖慢的生产实例还没找到，仍待核实。
14. 长期运行服务的内核演进：LUO 文档写明其目标是在 kexec 换内核时保留虚拟机等资源，减少宿主机升级停机（docs.kernel.org core-api/liveupdate）。还缺一个"带数据结构变化、livepatch 做不了"的具体上游改动实例。

## 小结（截至 00:10）

已核实可用作"传统 eBPF 做不到"的现实问题：1（io_uring 与容器逃逸）、2 与 9（overcommit 冲突）、3（init_on_alloc 开销）、4（mmap_min_addr 与 Wine）、10（vsyscall 与老容器）、5（7.0 回归）、6（生产调试）、8（GPU UVM 全局参数）。证据还不够的：7（a.out 是否仍有用户）、11、12、13、14。

## 第三批（2026-11-15 00:30 UTC）

15. case study 5 可用的真实漏洞利用（只在我们自己的客体里跑）：
- CVE-2024-1086，nf_tables 释放后重用，2014 年引入；作者 Notselwyn 2024-03-26 公开利用代码和写法，被称为"对近年内核一键提权"；已列入 CISA 已知被利用漏洞目录（2024-05-30），后来被勒索软件使用；利用需要普通用户命名空间才能够到 nf_tables，这正是容器场景的前提（CrowdStrike、The Register、Tenable、CISA KEV）。修复提交 f342de4e2f33。
- CVE-2023-2598 与 CVE-2024-0582，io_uring；两者都有公开利用代码（泄露物理内存、Dirty Pagetable/Dirty Cred 提权），Exodus Intelligence 的写法发在 oss-security（2024-04-24）。
- 待做：确认这些利用针对的内核版本与我们的 7.1.8 是否相同；在 7.1.8 上它们已修复，所以实验要把带漏洞的函数版本作为"受信版本"放回不可信视图之外，验证已验证视图挡住利用。这一设计细节需要和 VERIFIED、CORE 一起定。
16. livepatch 做不了的带状态改动：内核文档和 kpatch 作者指南写明，livepatch 没有数据结构的版本化或迁移，改结构布局的补丁需要改写成"只改用到结构的代码"或用影子变量（shadow variables）另存新字段（kpatch patch-author-guide；docs.kernel.org livepatch/shadow-vars）。这说明了 eBPFOS 带迁移的切换填补的空白；仍缺一个具体的真实上游改动实例。

## 第四批（2026-11-15 01:00 UTC）

17. a.out 的真实用户：x86 的 a.out 在 5.1 弃用；2022 年准备删除时，用户 James Jones 在 LKML 上说自己仍在用 a.out 程序，Borislav Petkov 因此暂缓，请他写下用法；之后 5.19 删掉 x86 部分，6.1 删掉其余约 500 行（LWN 888741、LKML 2022-04 "Regarding the phasing out of a.out support"、Phoronix）。另有评论指出 a.out 加载器还能跑部分 ECOFF 程序。结论：删除时确有真实用户，但人数很少；作为 case study 证据偏弱，适合作为"老格式只给需要的进程挂回"的一句佐证。
18. Android GKI：厂商模块只能用 KMI 符号，用了非 KMI 符号的模块加载失败；KMI 在不同 GKI 代之间不兼容，换代要重编全部模块；厂商想加内核功能时，官方建议在已有位置加 vendor hook，由厂商模块挂上去，而不是加新函数（source.android.com stable-kmi、kernel-code、gki-faq）。结论：限制的机制有官方出处；"某个真实应用因此拿不到新内核特性"的实例仍缺，状态不变。
19. 共享内核状态的互扰：mmap_lock 属于单个进程，竞争主要发生在同一进程的线程之间（LinkedIn 2026 年因一次约 3.5 GB 分配触发 mmap_lock 导致整个进程冻结，InfoQ 2026-05；SingleStore 测得每次 mmap 因 mmap_sem 竞争耗时 10–20 ms）。跨进程、跨容器的互扰来自真正共享的状态：同机 pod 共享宿主机页缓存（Conviva 案例），per-memcg LRU 锁合入之前所有 memcg 共用一把 LRU 锁（LWN 893906 一带的讨论）。结论：这类问题落在 eBPFOS 第三级差异（共享状态需要证明），按进程换代码解决不了，不作为 case study 依据。
20. livepatch 做不了的修复：SUSE 文档写明部分修复无法做成 live patch，只能重启，且 live patch 只是重启前的临时措施；Canonical 写明少数更新因 ABI 变化或复杂重构无法 livepatch，此时客户端显示 "reboot required"，之后对不再覆盖的内核显示 "kernel-upgrade-required"（documentation.suse.com SLES-klp、ubuntu.com/blog/linux-kernel-livepatching、Ubuntu Livepatch FAQ）。结论：厂商自己承认存在 livepatch 做不了、只能重启的修复；具体是哪一个 CVE 仍缺，下一步查 Ubuntu 安全通告里标为不可 livepatch 的条目。
21. 录制回放（补第 11 条）：rr 依赖硬件性能计数器，多数云虚拟机不给客户机计数器，rr 在那里跑不起来；rr 只模拟单核，跨进程树的共享内存录不到，io_uring 因为内核与用户态通过共享内存交互、ptrace 截不到而不支持（rr 作者博客 2017、Undo 对比页、rr 讨论）。结论：io_uring 一条与 eBPFOS 有关：可以只给被录制的进程挂一份"完成事件走系统调用返回路径"的 io_uring 版本，其余进程照常；是否值得做成 case study 仍待论证。

## 小结（截至 01:00）

可直接支撑现有 case study 的：1、2、3、4、9、10（case study 1）；1、15（case study 5）；5、6（运行中切换与生产调试）。偏弱或不适用：7、17（a.out 用户极少）；12、18（GKI 缺应用实例）；13、19（共享状态，属第三级差异）；14、16、20（livepatch 空白有厂商出处，缺具体 CVE）；11、21（rr 与 io_uring，待论证）。

## 第五批（2026-11-15）：第 22—33 条

调研日期：2026-11-15。已阅读 `/workspaces/repository/docs/real-world-problems.md` 的现有 21 条。按要求先执行了 `git -C /workspaces/repository pull --ff-only`，返回 `cannot open '.git/FETCH_HEAD': Read-only file system`；去重依据是当前可读文件。第 22—30 条补齐原有问题的证据，第 31—33 条是新增实例。本次只写本文件，研究方式为网页检索和源码只读检查。

“已核实”指公开来源支持相应事实；本报告的应用测试、运行中切换和 verifier 效果均属待做实验。eBPFOS 能力分析以项目给定的作用域替换机制为前提，另行指出状态迁移、共享对象和硬件约束。

### 22. Meltdown：Canonical 明确要求升级重启，修复涉及页表体系和内核入口

**现象和出处。** Canonical 的 [LSN-0034-1（2018-01-09）](https://lists.ubuntu.com/archives/ubuntu-security-announce/2018-January/004214.html) 点名 **CVE-2017-5754**：Ubuntu Xenial 的修复进入 `4.4.0-108.131`，因为修复复杂度高，Livepatch 无法交付，用户应升级并重启。通告覆盖 Ubuntu 16.04、14.04 的表列 amd64 4.4 内核。原因具有具体技术内容：[上游 PTI 文档](https://www.kernel.org/doc/html/latest/arch/x86/pti.html) 说明它引入两套页表、系统调用/中断/异常入口出口的 CR3 切换，以及特殊的 `cpu_entry_area` 映射；每个进程的 PGD 分配也改变。这属于地址空间布局、入口汇编和既有状态的联合改变。

**今天怎么办。** 当年的厂商方案是安装修复内核并重启。当前系统使用发行商已维护的修复内核与硬件缓解机制。这里记录的是 Canonical 对特定交付版本的结论，适合说明实际维护窗口。

**传统 eBPF 能否做到。** kprobe 可观察调用；LSM 可实施访问策略。两者的接口均未提供接管 CR3、重建所有既有进程页表并替换异常入口的能力，struct_ops 和 sched_ext 的替换对象也覆盖不到这一整套机制。

**eBPFOS 能做什么。** 函数替换可以作为部署内核侧改动的机制；完整 PTI 热切换还要求页表迁移、跨 CPU 一致性和入口代码切换。此例支撑“实际 livepatch 有边界”，eBPFOS 消除该边界的结论等待专项证明。

**可测的真实应用。** PostgreSQL/Redis 的系统调用密集负载与持续运行的 QEMU/KVM 客户机；观察切换期间连接连续性、延迟、页表一致性和缓解状态。

**状态：已核实**（厂商重启要求和上游技术原因）；**待核实**（eBPFOS 完整运行中迁移）。对应原第 14、16、20 条。

### 23. L1TF：两个明确 CVE，内核修复和微码共同构成重启边界

**现象和出处。** Canonical 的 [LSN-0042-1（2018-08-14）](https://lists.ubuntu.com/archives/ubuntu-security-announce/2018-August/004535.html) 点名 **CVE-2018-3620、CVE-2018-3646**，明确以修复复杂度及完整修复需要 CPU 微码更新为由，要求重启进入更新内核。通告给出的最低版本为 Ubuntu 18.04 的 `4.15.0-32.35`，以及 16.04/14.04 的 `4.4.0-133.159`。[Ubuntu L1TF 安全说明](https://ubuntu.com/security/vulnerabilities/l1tf) 与[上游文档](https://docs.kernel.org/admin-guide/hw-vuln/l1tf.html) 进一步说明：主机侧采用 non-present PTE 地址位翻转；虚拟化侧涉及进入客户机前 L1D 刷新和 SMT 隔离。厂商给出的原因是上述联合变化，直接证据支持这一描述。

**今天怎么办。** 更新内核及微码，在受影响硬件上配置合适的虚拟化缓解。Canonical 当年提供的临时 SMT 关闭措施属于风险缓解；完整保护按其通告升级重启。部分缓解开关在已包含修复的内核上可运行时调整。

**传统 eBPF 能否做到。** eBPF 的策略钩子可以参与隔离与观测；完整 PTE 编码转换、VM-entry 修复和微码交付仍由对应内核及硬件机制完成。

**eBPFOS 能做什么。** 可以研究内核侧修复的全局切换，以及按 VM 对象选择处理函数。PTE 旧状态转换与微码要求必须分别成立；verifier 的内存安全检查与硬件侧信道保护各有自己的证明目标。

**可测的真实应用。** QEMU/KVM 中长时间保持连接的服务，测 VM 继续运行、VM-exit 密集场景的性能和安全缓解状态。

**状态：已核实**（厂商结论、具体 CVE 和原因）；**待核实**（eBPFOS 完整替代重启）。与第 22 条合计给出两组独立通告、三个具体 CVE；这些证据适用于 Canonical 所列内核，其他发行商的覆盖需逐版本判断。

### 24. Android GKI 的具体应用：Droidspaces 需要 IPC，结构布局改变会破坏厂商模块

**现象和出处。** [Droidspaces 官方内核配置文档](https://www.droidspaces.org/docs/kernel-configuration.html) 和[项目仓库对应文档](https://github.com/ravindu644/Droidspaces-OSS/blob/main/Documentation/Kernel-Configuration.md) 给出直接实例：运行完整 Linux 容器需要 `CONFIG_SYSVIPC`、`CONFIG_IPC_NS`、`CONFIG_POSIX_MQUEUE` 等；在 GKI 内核上直接启用会改变核心结构布局，使预编译厂商模块失配并导致 bootloop。项目提供按内核版本区分的 kABI 补丁，把新增字段放进 ABI 预留空间。这补上了原第 12、18 条缺失的“真实应用—具体特性—KMI 障碍”证据链。

**今天怎么办。** 按项目文档应用匹配版本的 kABI 补丁、启用配置、重编并刷入内核，然后使用应用的 Requirements 检查功能。AOSP [GKI 开发规则](https://source.android.com/docs/core/architecture/kernel/kernel-code) 明确要求冻结后配置变化保持 KMI 兼容；[ABI monitoring](https://source.android.com/docs/core/architecture/kernel/abi-monitor) 同时允许追加兼容符号。因此准确结论是“布局改变受限，追加兼容接口仍有通道”。

**符号限制的厂商补证。** 小米作者于 2026 年提交 [3244360d4a92：导出 `blk_mq_in_flight_rw` 供 I/O 性能监控使用](https://android.googlesource.com/kernel/common/+/3244360d4a92c72f974ddb36adda65542cf426c2)，随后以同一 bug 提交 [d687308775e6：更新 Xiaomi KMI 符号表](https://android.googlesource.com/kernel/common/+/d687308775e66c5c5b7609fd8b30c4b6e546b179)。这证明厂商模块的该访问路径需要先扩展 GKI；具体量产机型和用户受到阻塞的持续时间仍待核实。

**传统 eBPF 能否做到。** kprobe 可以采集某些 I/O 指标，故“小米需要监控”本身对 eBPFOS 的区分度有限。Droidspaces 所需的完整 SysV IPC 系统调用实现、IPC 对象和 namespace 生命周期则超出 LSM、kprobe、struct_ops、sched_ext 的现成接口。

**eBPFOS 能做什么。** 按容器/进程选择包含所需 IPC 行为的实现，并保持厂商模块可见布局兼容；新增字段及共享 IPC 对象需要布局兼容或迁移机制。编译时排除的功能还需要先具备对应组件和依赖，作用域路由才有可选代码。

**可测的真实应用。** Droidspaces 启动 Debian 容器，运行使用 SysV 共享内存/信号量的 PostgreSQL；同时检查 Android 相机/GPU、原生应用和厂商模块的稳定性。

**状态：已核实**（Droidspaces 官方支持要求、布局障碍和现行补丁）；**待核实**（eBPFOS Android 移植、具体设备实测；小米量产影响）。

### 25. a.out：James Jones 的原始用法明确，随后已采用用户态替代

**现象和出处。** James Jones 的 [2022-03-12 LKML 原帖归档](https://lwn.net/ml/linux-kernel/4c449fab-8135-5057-7d2c-7b948ce130cc@theinnocuous.com/)（[lore 原始 Message-ID 链接](https://lore.kernel.org/all/4c449fab-8135-5057-7d2c-7b948ce130cc@theinnocuous.com/)）说明，他和至少另一人仍在运行 Atari Jaguar 工具 `mac`、`aln`，此前已用本地补丁恢复 Kconfig 及编译支持。他愿意分享补丁并回退删除改动。

[2022-03-13 的本人补充](https://lwn.net/ml/linux-kernel/785a6348-e1c5-7900-78bc-af8b6923cc8a@theinnocuous.com/) 澄清：`mac`、`aln` 本身是闭源 **x86 a.out 可执行文件**，生成和消费 m68k a.out 对象；配套 GCC 本身是 ELF。旧工具还支持 Jaguar 自定义 RISC 指令集、同一汇编源中的 m68k/RISC 混用，以及专用链接和调试功能。这里的兼容对象是主机端旧二进制。

**今天怎么办。** Kees Cook 编写用户态 QMAGIC 加载器后，Jones 在 [2022-03-17 回信](https://lwn.net/ml/linux-kernel/59fb3d14-423a-d39b-04cb-1e60ee67d3f1@theinnocuous.com/) 确认工作正常、已更新 jaguar-sdk，并明确撤回自己的保留诉求。该加载器涉及 32 位执行和低地址映射条件，仍需按目标主机测试。[当前 jaguar-sdk 官方仓库](https://github.com/cubanismo/jaguar-sdk) 也列出源码替代工具和 DOS 包装运行方式。

**删除后回退或抱怨的证据。** [2022-09 的最终删除提交 `987f20a9dcce`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=987f20a9dcce3989e48d87cff3952c095c994445)（[可读上游提交镜像](https://git.zx2c4.com/linux-dev/commit/fs/binfmt_aout.c?id=987f20a9dcce3989e48d87cff3952c095c994445)）记载，最后两个架构停止构建支持后，尚无导致恢复支持的报告。此次检索了 LKML 删除线程、提交记录、jaguar-sdk，以及 `a.out remove/revert/regression` 的后续检索结果；删除正式落地后的具体用户回退/投诉仍为**待核实**。Jones 的早期回退提议属于删除讨论期。

**传统 eBPF 能否做到。** kprobe/LSM 的接口覆盖不到完整可执行格式加载器；用户态加载器和 binfmt_misc 已构成有竞争力的现行替代。

**eBPFOS 能做什么。** 可以把历史加载语义限定给选定程序；完整加载器、兼容系统调用和低地址映射依赖需要一并满足。此项的实际收益应与已被原用户接受的用户态方案比较。

**可测的真实应用。** jaguar-sdk 中原始 `mac`、`aln` 对 Jaguar 示例程序的汇编、链接和产物比对。

**状态：已核实**（真实用法和撤回诉求）；**待核实**（正式删除后的受损用户实例）。对原第 7、17 条作证据补充，作为核心 case study 的强度偏低。

### 26. rr 与 io_uring：官方仍返回 ENOSYS，内核侧研究已有独立路线

**现象和出处。** rr 官方 [issue #2613，Support io_uring](https://github.com/rr-debugger/rr/issues/2613) 仍处于 open 状态。2021 年 Facebook CI 工程师报告，io_uring 程序触发断言，阻塞 rr rollout；2023 年另有用户报告程序只有 io_uring 后端。当前 [rr `record_syscall.cc`](https://github.com/rr-debugger/rr/blob/master/src/record_syscall.cc) 的 `io_uring_setup` 分支仍模拟返回 `ENOSYS`。这些证据将“录不到”落实为产品行为和实际应用需求。

**今天怎么办。** 支持 fallback 的应用回退到其他 I/O 后端。issue 作者 Robert O'Callahan 提出的支持方案是在 rr 内维护真实/影子 ring，在陷入 rr 时同步和记录 SQ、CQ 及 I/O buffer；这是一条用户态 rr 改造路线。

**内核侧方案查证。** [OSDI 2025 论文 KRR](https://www.usenix.org/conference/osdi25/presentation/zhang-tianren) 的[论文正文 §3.1，第 618 页](https://www.usenix.org/system/files/osdi25-zhang-tianren.pdf) 明确在客户机内核中插桩，记录内核对 io_uring SQ 和 SQE 的读取，处理共享内存输入的不确定性。它证明有人采用了内核侧方法；KRR 的重放对象是内核切片，与 rr 的用户程序重放有不同目标。针对“给 rr 加一个内核接口即可支持完整 io_uring”的具体补丁，本次查过 #2613、rr 当前实现，以及 LKML/io-uring 的 ptrace、record/replay 检索，结论为**待核实**。

**传统 eBPF 能否做到。** 观察 CQ 事件与实现确定性的用户内存可见性协议是不同能力。尤其要计入新接口：[上游 io_uring BPF struct_ops 提交](https://git.zx2c4.com/linux-rng/commit/?id=d0e437b76bd3c979ddaa6205f5e9ad3e0f95faef) 已允许替换 `loop_step` 事件循环。它使局部方案值得重新评估；对任意现有应用、全部异步 buffer 写入和跨线程竞争的完整 rr 兼容性，证据仍待补齐。

**eBPFOS 能做什么。** 可以研究仅对被录制进程绑定可记录的提交、完成及内存发布路径，其他进程保留原行为。完成事件路由、直接 I/O buffer 写入和 ring 共享者必须一起纳入协议；仅延迟 CQE 的发布只能覆盖其中一部分。

**可测的真实应用。** MariaDB 的 io_uring 测试、liburing 测试程序，先验证相同后端下 record/replay 的输出、内存与事件顺序，再测录制开销。

**状态：已核实**（rr 产品限制、真实阻塞和 KRR 内核侧研究）；**待核实**（直接 rr 内核侧补丁、与新 struct_ops 的能力比较及 eBPFOS 实现）。对应原第 11、21 条。

### 27. case study 5：CVE-2024-1086，nf_tables verdict 双重释放

**现象和出处。** `nft_verdict_init()` 接受错误的 DROP 参数，使后续路径发生双重释放。以下提交由 [Ubuntu CVE 记录](https://ubuntu.com/security/CVE-2024-1086) 及 [oss-security 原帖](https://www.openwall.com/lists/oss-security/2024/04/10/22) 相互印证。

| 证据项 | 核实结果 |
| --- | --- |
| 引入提交 | [`e0abdadcc6e1`，netfilter: nf_tables: accept QUEUE/DROP verdict parameters](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=e0abdadcc6e1)，2014 年，进入 3.15 |
| 修复提交 | [`f342de4e2f33e0e39165d8639387aa6c19dff660`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=f342de4e2f33e0e39165d8639387aa6c19dff660)，netfilter: nf_tables: reject QUEUE/DROP verdict parameters |
| NVD 受影响范围 | [NVD](https://nvd.nist.gov/vuln/detail/cve-2024-1086) 的 CPE 区间为 `[3.15,5.15.149)`、`[6.1,6.1.76)`、`[6.2,6.6.15)`、`[6.7,6.7.3)`，并单列 `6.8-rc1`。这是公告的区间表达；发行版实际状态按 backport 判断 |
| 公开利用及作者声明 | [Notselwyn/CVE-2024-1086](https://github.com/Notselwyn/CVE-2024-1086)。README 声明利用适用于大多数 **5.14—6.6** 内核，排除已修复分支；测试架构为 x86-64。作者所称 99.4% 是特定 KernelCTF 镜像上的结果 |
| 特定利用的额外限制 | README 指出 `CONFIG_INIT_ON_ALLOC_DEFAULT_ON=y` 的较新内核会影响该利用，其中包括 Ubuntu 6.5；具体端点按原文及实测确认 |

**配置和权限。** 作者要求 `CONFIG_NF_TABLES=y`、`CONFIG_USER_NS=y`，并允许非特权创建用户 namespace。[Google kernelCTF 收录的漏洞说明](https://github.com/google/security-research/blob/master/pocs/linux/kernelctf/CVE-2024-1086_lts_mitigation/docs/vulnerability.md) 还列出 `CONFIG_NETFILTER` 和 `CAP_NET_ADMIN`。根本权限条件是能够在目标网络 namespace 配置 nf_tables；普通用户利用通常通过 user+network namespace 获得该能力。原始容器内已有 `CAP_NET_ADMIN` 的情形应单独记录。PoC 的具体 namespace 路径还需要 `CONFIG_NAMESPACES`、`CONFIG_NET_NS`；发行版的 userns sysctl、LSM 和容器 seccomp 决定其运行时可达性。

**今天怎么办。** 安装修复内核；在维护窗口前限制 nf_tables 配置权限或相关 namespace 创建。Docker/LSM/seccomp 的限制会改变攻击路径可达性。

**传统 eBPF 能否做到。** 可观测或阻断相关动作；完整保留合法 nftables 功能并替换 verdict 检查及对象释放语义，超出现成 kprobe/LSM 回调接口。[同一 oss-security 公告](https://www.openwall.com/lists/oss-security/2024/04/10/22) 还列出了 Jonathan Wright 的非官方 AlmaLinux kpatch，证明本 CVE 已有函数热补丁实现。此例适合比较“作用域与验证”，热补丁本身已有基线。

**eBPFOS 能做什么。** 按作用域选择已修复的处理路径。若声称 verifier 自动阻止本漏洞，需要给出跨函数释放和别名关系对应的拒绝证据；“修复版本运行成功”和“验证器拒绝漏洞版本”应分别报告。

**可测的真实应用。** nftables/Docker 网络规则正常工作，配合原作者 PoC 观察漏洞触发与提权结果。

**状态：已核实**（提交、公告范围、公开利用和前提）；**待核实**（7.1.8 上的局部复现及 verifier 防护效果）。对应原第 15 条。

### 28. case study 5：CVE-2023-2598，io_uring 注册 buffer 的物理内存越界

**现象和出处。** 发现者 Tobias Holl 的 [2023-05-08 oss-security 公告](https://www.openwall.com/lists/oss-security/2023/05/08/3) 说明，同一 folio 的页面可以重复映射，注册 buffer 时把它们合并成连续 bvec 会造成物理内存越界读写。

| 证据项 | 核实结果 |
| --- | --- |
| 引入提交 | [`57bebf807e2abcf87d96b9de1266104ee2d8fc2f`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=57bebf807e2abcf87d96b9de1266104ee2d8fc2f)，io_uring/rsrc: optimise registered huge pages；进入 **6.3-rc1** |
| 修复提交 | [`776617db78c6d208780e7c69d4d68d1fa82913de`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=776617db78c6d208780e7c69d4d68d1fa82913de)，io_uring/rsrc: check for nonconsecutive pages；进入 **6.4-rc1** |
| stable 范围 | 正式版为 **6.3、6.3.1**，6.3.2 已修复。[kernel.org 的 6.3.2 ChangeLog](https://cdn.kernel.org/pub/linux/kernel/v6.x/ChangeLog-6.3.2) 收录修复及上游 SHA |
| NVD 范围和访问限制 | [NVD 原页](https://nvd.nist.gov/vuln/detail/CVE-2023-2598) 本次回读为空，API 也未成功返回。[CIRCL 展示的 NVD JSON](https://vulnerability.circl.lu/vuln/CVE-2023-2598) 与 [Aqua 的 NVD 数据](https://avd.aquasec.com/nvd/2023/cve-2023-2598/) 均给出 `[6.3,6.3.2)`，与上游公告和 ChangeLog 一致；**NVD 官网直接复核待核实** |
| 公开利用、作者适配目标 | [ysanatomic/io_uring_LPE-CVE-2023-2598](https://github.com/ysanatomic/io_uring_LPE-CVE-2023-2598)，作者 anatomic / Yordan Stoychev。[本人分析](https://anatomic.rip/cve-2023-2598/) 使用 **6.3-rc1** 的布局、结构尺寸和符号。完整 LPE 代码含固定偏移；适用于其他配置/版本的结论等待重新适配 |

**配置和权限。** 触发需要 `CONFIG_IO_URING=y`；作者利用代码还使用 `memfd_create()` 和 TCP socket，实际应具备 `CONFIG_MEMFD_CREATE`、`CONFIG_NET`、`CONFIG_INET` 及所选 socket 选项。普通本地用户可触发，所述利用路径可在原 namespace 执行；`CONFIG_USER_NS`、`CAP_NET_ADMIN` 属于其他可选利用路径的条件。原始公告说明 hugetlbfs/预留巨页可放大可访问范围，普通页也足以触发。运行时还受 seccomp、io_uring sysctl、文件数和 memlock 限额影响。

**今天怎么办。** 使用修复版本，或限制 io_uring 的可达性。[Ubuntu 的 CVE 记录](https://ubuntu.com/security/CVE-2023-2598) 当时将其已发布内核列为未受影响，因为引入提交来自更晚的上游版本；这提示实验要按实际提交判断。

**传统 eBPF 能否做到。** 可以拦截注册或限制功能；安全地重写 folio 合并、bvec 构造和内存有效范围，需要替换实现。SQE 过滤提供额外约束，但注册 buffer 仍有独立生命周期。

**eBPFOS 能做什么。** 给选定 ring/进程使用正确的注册实现，并检验 verifier 是否能表达“逻辑地址长度与实际物理连续范围”的约束。该 bug 包含语义上的长度证明，验证结论需要具体规则及日志支持。

**可测的真实应用。** liburing fixed-buffer 测试、fio 的注册 buffer I/O，以及作者 PoC；同时记录合法请求吞吐和越界是否实际发生。

**状态：已核实**（上游引入、修复、stable 边界及公开利用）；**待核实**（NVD 官网回读、公开 LPE 在其他配置的适用性、eBPFOS 防护）。

### 29. case study 5：CVE-2024-0582，io_uring pbuf ring 映射与释放生命周期失配

**现象和出处。** Jann Horn 发现，用户映射的 provided-buffer ring 在 unregister 后被释放，用户映射仍可访问释放页。[Exodus 的 Oriol Castejón 于 oss-security 发布的原始分析](https://www.openwall.com/lists/oss-security/2024/04/24/3) 说明了根因和 Ubuntu 实际利用目标。

| 证据项 | 核实结果 |
| --- | --- |
| 引入提交 | [`c56e022c0a27`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=c56e022c0a27)，io_uring: add support for user mapped provided buffer ring；进入 **6.4** |
| 修复提交 | [`c392cbecd8eca4c53f2bf508731257d9d0a21c2d`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=c392cbecd8eca4c53f2bf508731257d9d0a21c2d)，io_uring/kbuf: defer release of mapped buffer rings；stable **6.6.5**、主线 **6.7-rc4** 已修复 |
| NVD 受影响范围 | [NVD](https://nvd.nist.gov/vuln/detail/cve-2024-0582) 列出 `[6.4,6.6.5)`，另列 **6.7-rc1、rc2、rc3** |
| 公开代码仓库 | [ysanatomic/io_uring_LPE-CVE-2024-0582](https://github.com/ysanatomic/io_uring_LPE-CVE-2024-0582)，anatomic / Yordan Stoychev；README 引用自己的 socket 利用路线，精确目标内核声明待核实。另有 [Google security-research 的 kernelCTF 提交](https://github.com/google/security-research/tree/master/pocs/linux/kernelctf/CVE-2024-0582_mitigation) |
| 仓库声明的目标 | kernelCTF [metadata.json](https://raw.githubusercontent.com/google/security-research/master/pocs/linux/kernelctf/CVE-2024-0582_mitigation/metadata.json) 指定 **`mitigation-v4-6.6`** 目标、`CONFIG_IO_URING`、空 capability 列表。其 `affected_versions` 字符串写作 `6.4 - 6.6.5`，受影响边界采用 NVD 的 **6.6.5 排除** |
| 原作者验证的发行版目标 | Castejón 明确写出 **Ubuntu 22.04 和 23.10 的 `6.5.0-15-generic`、`6.5.0-17-generic`**；这是其利用策略的实测声明，移植到上述其他仓库代码的成功率另行验证 |

**配置和权限。** 核心触发需要 `CONFIG_IO_URING=y` 和可调用 io_uring 的本地用户。kernelCTF 元数据列出空 capability 要求，其[利用说明](https://raw.githubusercontent.com/google/security-research/master/pocs/linux/kernelctf/CVE-2024-0582_mitigation/docs/exploit.md) 也给出直接调用路径。user namespace 和 Netfilter 属于特定后续利用可能选用的设施；核心 pbuf UAF 本身靠注册、映射和释放即可触达。ysanatomic 的完整 LPE 使用 TCP socket，需额外具备网络配置；Exodus 的另一条路线使用文件对象，依赖打开文件和可利用的页重用条件。

**今天怎么办。** 升级发行商已修复内核，或限制 io_uring。原始分析指出 Ubuntu 当年的补丁交付存在约两个月间隔；[Ubuntu 2024-01-30 修复补丁邮件](https://lists.ubuntu.com/archives/kernel-team/2024-January/148498.html) 提供了实际 backport 证据。

**传统 eBPF 能否做到。** 拒绝相关操作可以缓解；为合法映射正确维持页面寿命，需要调整注册、mmap、unregister 和 release 之间的实现及状态。普通策略钩子与事件循环 struct_ops 覆盖其中有限接口。

**eBPFOS 能做什么。** 按 ring 对象绑定一致的生命周期实现。切换前已建立的 mmap 必须跟随同一对象版本和释放协议；验证器是否证明这个跨用户映射生命周期，等待具体实验。

**可测的真实应用。** liburing provided-buffer 测试或 echo 服务保持正常，配合原始触发器和选定公开 LPE 检验释放页的可达性。

**状态：已核实**（提交、NVD 范围、公开代码和明确列出的目标）；**待核实**（ysanatomic 精确目标版本、7.1.8 适配、verifier 防护）。

### 30. 三个现有配置对漏洞实验的实际含义

**现象和出处。** 任务给定事实是：`minimal`、`network`、`isolation` 都排除了 **IO_URING 和 NETFILTER**。因此在这三个现有镜像中执行上述 PoC，首先测到的是攻击面被编译配置移除。`ENOSYS`、创建 ring 失败、创建 nf_tables 失败等结果只能证明路径不可达。第 27—29 条的一手来源给出了各自真实前提。

**今天怎么办。** 需要具备以下设施，才能进入对应漏洞实验。表中的“利用设施”取决于选定公开实现；Kconfig 的选择依赖由同一基线解析。本次只列研究要求，未修改任何配置或镜像。

| 实验 | 核心配置 | 普通用户/完整利用的附加条件 |
| --- | --- | --- |
| CVE-2024-1086 | `CONFIG_NET=y`、`CONFIG_INET=y`、`CONFIG_NETFILTER=y`、`CONFIG_NF_TABLES=y`；IPv4 路径需 `CONFIG_NF_TABLES_IPV4=y`；`NETFILTER_NETLINK` 由 NF_TABLES 选择 | 原作者 PoC 的 user+network namespace 路径需 `CONFIG_NAMESPACES=y`、`CONFIG_USER_NS=y`、`CONFIG_NET_NS=y`；允许非特权 userns、足够的 namespace 配额，并在新 netns 取得 `CAP_NET_ADMIN`。若选 inet-family 规则，再配 `CONFIG_IPV6` 与 `CONFIG_NF_TABLES_INET` |
| CVE-2023-2598 | `CONFIG_IO_URING=y`，其 Kconfig 选择 `CONFIG_IO_WQ` | ysanatomic PoC 还需 memfd、TCP socket 设施；允许 io_uring 系统调用，提供可满足的 memlock/FD/映射数限制。userns 和 Netfilter 的要求由具体利用路径决定 |
| CVE-2024-0582 | `CONFIG_IO_URING=y`、合法 pbuf ring mmap 路径 | kernelCTF 元数据的核心要求是 IO_URING 且无需额外 capability。选择 socket LPE 时加 NET/INET；选择文件对象路线时确认文件系统、文件和内存条件 |

附加权限检查要记录实际结果：容器 seccomp 是否放行 `io_uring_setup/register/enter`、`unshare/clone` 等所用系统调用；LSM 是否允许 userns；`kernel.io_uring_disabled` 是否允许创建 ring，或目标用户是否属于允许组。[内核 sysctl 官方文档](https://origin.kernel.org/doc/html/latest/admin-guide/sysctl/kernel.html#io-uring-disabled) 说明 `0/1/2` 三种值及组/能力例外。`kernel.unprivileged_userns_clone` 是部分发行版提供的开关，应连同 `user.max_user_namespaces` 和 LSM 的实际行为检查。

**传统 eBPF 能否做到。** seccomp、LSM 以及新 io_uring BPF 过滤均可缩小攻击面，适合作为基线对照。它们提供的是请求策略；本实验要额外证明“合法接口仍正常，内部缺陷被修复或被验证拒绝”。

**eBPFOS 能做什么。** 作用域分流和 verifier 防护必须在相同可达攻击面下比较。未修改的 7.1.8 已晚于这三个修复，三个历史利用也带有旧布局和偏移依赖；若在该底座研究这些历史缺陷，须先验证局部缺陷复现及公开利用适配，再分别报告触发、内存破坏、LPE 和 verifier 结果。单独恢复一个旧函数是否足够，取决于现有结构及调用路径，属于待核实内容。

**可测的真实应用。** 同一底座上的 fio/liburing/nftables 合法负载与对应触发器，记录功能、攻击路径、验证日志和应用连续性。任何后续实验均沿用单一 checkout、单一内核底座和单一镜像；历史版本通过远程提交查证，原始证据保留。

**状态：已核实**（给定配置事实、上游依赖和实验解释）；**待核实**（启用后的构建/验证覆盖、PoC 适配和实测）。

### 31. 新实例，2023：ext4 Direct I/O 回归造成文件内容损坏

**现象和出处。** Debian [bug #1057843](https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=1057843) 记录 `6.1.64-1` 的 ext4 数据损坏，`6.1.66-1` 修复。维护者的[原始总结](https://lists.debian.org/debian-kernel/2023/12/msg00221.html) 指出：已有 `91562895f803`（ext4 O_SYNC direct I/O 同步修复），同时缺少 `936e114a245b`（延后更新 `iomap_dio_complete` 的 `ki_pos`）时，O_DIRECT 写入的文件偏移处理出错。受损的上游组合是 6.1.64 和 6.1.65。[stable 原始讨论](https://lore.kernel.org/stable/20231205122122.dfhhoaswsfscuhc3@quack3/) 给出修复依赖背景，Debian bug 还保留 LTP `preadv03_64` 的错误数据输出。

**今天怎么办。** 安装修复内核并重启，检查故障内核运行期间 Direct I/O 写入的文件。该案例符合本次筛选的“运行中部署正确内核实现”分支；公开来源证明数据损坏及修复，零停机切换需求来自持续写入服务的部署约束。

**传统 eBPF 能否做到。** kprobe 可跟踪 Direct I/O；LSM 可拒绝写入。将 `ki_pos` 更新与 Direct I/O 完成协议一起改成上游修复语义，需要改变文件系统执行路径，现成 struct_ops 和 sched_ext 不提供该替换点。

**eBPFOS 能做什么。** 按文件对象/挂载相关对象或全局切换匹配的 ext4/iomap 实现。共享文件位置和在途 DIO 要跨切换保持一致；已损坏的数据需要独立恢复。此例强调对象和在途状态的一致性。

**可测的真实应用。** MariaDB/InnoDB 的 O_DIRECT 数据写入或备份恢复；以 bug 中 LTP `preadv03_64` 作快速触发，再做持续数据库写入与内容校验。

**状态：已核实**（2023 年真实回归、修复组合、触发证据）；**待核实**（具体数据库受影响实例及 eBPFOS 在途切换）。与原第 5 条 PostgreSQL 7.0 性能回归是独立缺陷。

### 32. 新实例，2023：Cloudflare 慢读 TCP 连接推高共享内存压力，拖累其他连接

**现象和出处。** Cloudflare 工程师 Mike Freemon 的[一手生产报告，2023-05-25](https://blog.cloudflare.com/unbounded-memory-usage-by-tcp-for-receive-buffers-and-how-we-fixed-it/) 记录：某类慢读/小包连接让接收 buffer 超过 autotuning 目标，持续增长到 `tcp_rmem` 上限；大量此类连接使服务器达到 `tcp_mem` 阈值，进而约束所有 TCP 连接。真实冲突是：慢读/WebSocket 会话需要正确背压，高吞吐及低延迟连接需要保留内存预算。相同主机的不同服务会共同承担这些压力。

[上游修复 `b650d953cd391595e536153ce30b4aab385643ac`](https://github.com/torvalds/linux/commit/b650d953cd391595e536153ce30b4aab385643ac) 直接说明根因及复现方式，并在 `tcp_output.c` 增加必要的窗口收缩逻辑和 `tcp_shrink_window` 控制。修复覆盖接收窗口状态机，属于流控语义；这里讨论的对象是 TCP receive window。

**今天怎么办。** 已含修复的内核可使用 `net.ipv4.tcp_shrink_window`；该开关位于 network namespace，具备较粗的选择粒度。旧内核需 backport/升级。Cloudflare 已报告把修复部署到生产并观察到丢包、collapse 工作及内存消耗下降。

**传统 eBPF 能否做到。** sockops 可以调整部分 socket 参数，TC/XDP 可以处理报文，均值得作为缓解对照。单改线上窗口字段还要维持内核记住的窗口右边界等状态；替换接收窗口计算内部协议则超出拥塞控制 struct_ops、LSM 和 kprobe 的现成接口。故比较点是完整流控语义及对象状态，参数调优也有部分收益。

**eBPFOS 能做什么。** 给新建/选定 socket 绑定带窗口收缩修复的函数，实现按连接或服务的逐步部署；已有 socket 切换要保持 `rcv_wnd/rcv_wup` 等协议状态一致。共享 TCP 内存压力仍然存在，收益来自限制致压连接的过量占用。

**可测的真实应用。** NGINX/Envoy 的 WebSocket 服务与同机 HTTP 大流量服务；使用慢读客户端，测 socket 内存、重传、连接存活和邻近服务尾延迟。上游提交的 4 字节/毫秒发送、接收端停止读取可作小规模触发。

**状态：已核实**（2023 年生产问题和上游修复）；**待核实**（按 socket 多版本的实际收益和迁移）。现有 namespace 开关使单纯“分别开关”的区分度降低；旧内核运行中部署和更细对象作用域仍有研究价值。

### 33. 新实例，2025：MariaDB 升级内核后挂起，根因是 io_uring 完成路径缺少内存屏障

**现象和出处。** [Debian bug #1093243](https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=1093243) 的实际运营者报告：备份服务器的 MariaDB 从副本建立 LVM snapshot，再用第二实例导出；升级到 `6.1.123-1` 后导出、复制和 Galera 写入出现挂起，回到 `6.1.119-1` 恢复。`6.1.124-1` 仍受影响，Debian 以 `6.1.128-1` 关闭该问题。

Pavel Begunkov 的[修复提交及差异](https://cos.googlesource.com/third_party/kernel/+/74a37ce697f3fa393324990c872a3a8933344f64%5E%21/) 将根因明确归于 `io_uring: wake up optimisations` 的 backport：缺少屏障，使 waiter 丢失唤醒；修复在完成队列发布后的唤醒前补回 `smp_mb()`。[Linux 6.1.128 发布邮件](https://lists.openwall.net/linux-kernel/2025/02/01/371) 与 [Debian 发布记录](https://tracker.debian.org/news/1614448/accepted-linux-signed-amd64-611281-source-into-proposed-updates/) 均列出此修复。

**今天怎么办。** 使用已修复内核；临时可以恢复已知可用内核或在适用 MariaDB 版本中切换 I/O 后端，并接受维护窗口或后端差异。此例属于“长时间运行服务需要部署内核正确性修复”分支，故障与原第 1、15 条的 io_uring 安全漏洞独立。

**传统 eBPF 能否做到。** 探针适合统计等待和完成事件；将屏障插入 CQ 发布与唤醒之间的精确执行次序，属于内核同步实现的修复。改变 I/O 策略或注入定时唤醒可以产生缓解效果，完整保持原协议需要改动相应函数。新 io_uring `loop_step` struct_ops 管理事件循环，现成接口也覆盖不到任意完成路径的屏障替换。

**eBPFOS 能做什么。** 对数据库 ring 对象部署正确的完成/唤醒函数，并在同机保留其他对象的处理版本。切换时必须保证在途完成和旧 waiter 的发布协议连续。该修复也说明功能正确性证明有独立价值：内存屏障次序需要并发测试，verifier 内存安全验收本身承担不同目标。

**可测的真实应用。** 原报告的 MariaDB 异步副本、snapshot 导出、Galera 写入；重点记录挂起次数、长尾完成延迟、导出内容及切换期间连接连续性。

**状态：已核实**（2025 年生产实例、原因和实际修复）；**待核实**（eBPFOS 对在途 ring 的切换）。

### 小结（第五批）

现有 **case study 5** 的证据以第 27—29 条最直接：三个漏洞都有明确引入/修复提交、公开代码及可达性前提。第 30 条给出实验成立的必要条件：当前三个配置移除了攻击面，7.1.8 又已包含历史修复，只有完成相同攻击面下的缺陷复现、利用适配和验证日志，才足以归因到 eBPFOS。第 29 条的映射生命周期尤其适合检验对象作用域；第 28 条的 NVD 官网回读和两个 ysanatomic 利用的跨配置适用性保留待核实标记。第 24 条 Droidspaces 可支撑按应用提供完整内核功能及布局兼容的动机，也补强原有 GKI 调研。第 31、33 条为运行中切换提供文件系统正确性和数据库可用性实例，第 32 条补充真实连接间共享资源压力，适合作为现有切换/对象作用域论证的支撑材料，实验效果等待实测。第 22、23 条足以支撑发行商 livepatch 边界，硬件、页表和入口状态让它们成为较重的实现目标。第 25 条 a.out 已有被原用户接受的替代，动机偏弱；第 26 条 rr 的需求真实，KRR 提供内核侧相关研究，直接 rr 集成及与新 io_uring struct_ops 的比较仍需补证。本报告提供研究证据，现有 case-study 列表、设计、论文和 benchmark 设置保持原样。
