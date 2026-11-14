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
