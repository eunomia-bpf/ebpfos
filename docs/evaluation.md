# Evaluation

- Six numbers per configuration: experiments/measure/rungs/<configuration>/runs.csv; generated function table: docs/function-status.md.
- Claims and their evidence: docs/paper/claims.csv; milestones M1-M10 and their open questions: docs/paper-milestones.md.
- Case studies: docs/implementation.md (2026-11-14 sections); being redesigned with real applications.
- Raw data: each tree's raw/ folder on its Workspace and results/ in the repository.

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
