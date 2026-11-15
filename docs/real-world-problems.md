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
