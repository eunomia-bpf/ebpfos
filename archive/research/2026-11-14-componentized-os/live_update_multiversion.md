# Live update, hot replacement and multi-version techniques for OS kernels (focus 2018-2026)

Scope note: items before 2018 are marked **[Background]**. Positioning target: eBPFOS (unmodified Linux compiled into eBPF components, verified by the eBPF verifier at link time, replaced live with different versions per scope: global, per process/cgroup, per object, on shared memory, no runtime mediation).

## Q1. Linux function-level live patching: livepatch, kpatch, kGraft, Ksplice (guarantees, consistency model, limits, upstream status)

### Takeaway
Upstream Linux livepatch replaces whole functions via ftrace redirection under a per-task consistency model (kGraft's lazy per-task switching plus kpatch's stack checking, merged in 4.12); it converges every task to one global patch state, never touches data layouts (extra data goes to shadow variables), and since Linux 6.19 its patch-generation tool is the in-tree klp-build, with out-of-tree kpatch deprecated. Ksplice [Background] pioneered object-code diffing with a stop_machine stack check.

### Cited Findings
**Mechanism and granularity (upstream livepatch)**
- Livepatch redirects calls to new function implementations using dynamic ftrace; patches are kernel modules; the unit is `struct klp_func`, grouped per `klp_object` (vmlinux or one module) inside a `klp_patch`; a patch is rejected if any function cannot be resolved — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)
- Limits: only traceable functions can be patched; redirection needs the ftrace call at the very start of the function (`-fentry` on x86_64); ftrace-based kretprobes conflict with patched functions; kprobes in the original function are silently ignored after redirection — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)

**Consistency model**
- The model "uses kGraft's per-task consistency and syscall barrier switching combined with kpatch's stack trace switching"; each task switches individually when safe — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)
- Switch points: (a) stack check of sleeping tasks, which requires `HAVE_RELIABLE_STACKTRACE` (objtool port); (b) kernel exit (return to user space from syscall, user IRQ or signal); (c) idle "swapper" tasks call `klp_update_patch_state()` in the idle loop. There is "not yet such an approach for kthreads"; architectures without reliable stack traces "are not considered fully supported" — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)
- Per-task state is visible: `/proc/<pid>/patch_state` = 0 unpatched, 1 patched, -1 no transition; `/sys/kernel/livepatch/<patch>/transition` = 1 during transition. Children inherit the parent's patch state; an interrupt handler inherits the state of the interrupted task — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)
- Stuck transitions: a fake signal is sent automatically every 15 s; a transition can be reversed by writing the opposite value to `enabled` mid-transition; `force` clears pending flags on all tasks, "may cause harm to the system", and permanently disables module removal — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)
- Cumulative patches with the `.replace` flag atomically replace all earlier patches; the doc recommends cumulative patches for consistency — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)

**Data changes**
- Shadow variables attach new data to existing objects via a global hashtable keyed by `<obj, id>`; parent structures are "left unmodified"; `klp_shadow_get_or_alloc()` handles in-flight parents; example: adding a spinlock to `struct sta_info` (mac80211) as a shadow variable instead of a new field; callers provide their own synchronization — [kernel.org shadow-vars doc](https://docs.kernel.org/livepatch/shadow-vars.html)

**History [Background, 2014-2017]**
- SUSE kGraft and Red Hat kpatch were both released around 2014; kGraft migrated processes lazily, kpatch paused the system and inspected stacks — [LWN 734765](https://lwn.net/Articles/734765/)
- The hybrid consistency model entered mainline in 4.12 (pull request of 2 May 2017, described as "a hybrid of SUSE's kGraft and RH's kpatch"); initially limited to architectures with reliable stack dumping; Josh Poimboeuf did most of the work — [SUSE blog](https://www.suse.com/c/upstream-live-patching-yet); [LKML pull](https://lkml.org/lkml/2017/5/2/482)
- In 2017 patches could opt out of per-task consistency with an `immediate` flag (e.g., for `schedule()`) — [LWN 734765](https://lwn.net/Articles/734765/)

**kpatch and klp-build (current status)**
- kpatch-build compiles the kernel with and without the source patch and diffs object files (`create-diff-object`); the result is a livepatch module that registers with in-kernel livepatch — [kpatch GitHub](https://github.com/dynup/kpatch)
- kpatch-build limits: patches to `__init` functions rejected; changes to statically allocated data detected and rejected; changes in how functions use dynamically allocated data "may or may not be safe" and cannot be verified; vDSO functions and functions without fentry (e.g., some `lib/string.o`) unsupported; ftrace/kprobes incompatibilities; workaround for data via callbacks or shadow variables — [kpatch GitHub](https://github.com/dynup/kpatch)
- "Starting with Linux 6.19, the kpatch project is deprecated and in maintenance mode"; generation moves to upstream klp-build — [kpatch GitHub](https://github.com/dynup/kpatch)
- klp-build (objtool-based livepatch module generation from a source `.patch`) was merged in the v6.19 objtool pull (Dec 2025); first RFC Sept 2024, v3 (64 patches) June 2025, v4 (63 patches) Sept 2025; initial target x86-64 behind `CONFIG_KLP_BUILD` — [objtool v6.19 pull](https://lkml.iu.edu/hypermail/linux/kernel/2512.0/00371.html); [v3 klp-build patch](https://lkml.indiana.edu/hypermail/linux/kernel/2506.3/06136.html); [RFC thread](https://lkml.iu.edu/hypermail/linux/kernel/2409.1/04354.html)
- Reviewer Petr Mladek flagged symbol matching across same-demangled names as "quite error prone" in the RFC — [RFC review](https://lkml.rescloud.iu.edu/2409.1/05009.html)

**Ksplice [Background, EuroSys 2009]**
- Prepares updates at object-code level ("pre-post differencing" and "run-pre matching") from a source patch with minimal programmer involvement; corrected 88% of Linux kernel vulnerabilities in its study interval without new code — [MIT DSpace](https://dspace.mit.edu/handle/1721.1/51698); [paper PDF](https://pdos.csail.mit.edu/papers/ksplice:eurosys.pdf)
- Uses `stop_machine` to check that no replaced function is on any thread's stack; retries after a delay and abandons after repeated failure; functions always on some kernel stack ("non-quiescent") cannot be patched; a human must confirm the patch makes no semantic data-structure changes — [OSNews quoting paper](https://www.osnews.com/?p=21836); [MEng thesis](https://vm-web.pdos.csail.mit.edu/papers/ksplice:jbarnold-meng.pdf)
- stop_machine cost about 0.7 ms (reading-group slides) — [TU Dresden slides](https://os.inf.tu-dresden.de/Studium/ReadingGroupArchive/slides/2013/20130109-haehnel-ksplice.pdf)
- Ksplice (Oracle), KernelCare (TuxCare) and kpatch (Red Hat) monetize patches as subscriptions; some change types (semantic structure modifications) are explicitly unsupported; Ksplice is classed as function-level and "opted not to implement execution code path dispatching" — [Islam et al. survey, arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)

**Finer-grained / security variants**
- Instruction-level hot-patching appears in Android kernels: KARMA (kernel integrity), InstaGuard (filters malicious inputs), Vulmet (auto-generated patches) — [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)
- eBPF used as a hot-patch vehicle: eBPF LSM policies to live-patch kernel security issues without a module or reboot — [Cloudflare blog](https://blog.cloudflare.com/live-patch-security-vulnerabilities-with-ebpf-lsm); HotBPF RFC (July 2023) isolates vulnerable objects into separate SLUB caches via eBPF, evaluated on v5.15 — [LKML RFC](https://lkml.iu.edu/hypermail/linux/kernel/2307.2/04791.html); RapidPatch uses two types of eBPF patches with an eBPF patch verifier on embedded real-time devices and hot-patches over 90% of tested vulnerabilities — [RapidPatch abstract](https://bohrium.dp.tech/paper/arxiv/62f135cfb049ab000c634915)

### Inferences
- Livepatch guarantees per-task version consistency only during a transition: a task executes either all-old or all-new functions of one patch, then all tasks converge to the single global state. Mixed versions across tasks are transient by design; there is no API to pin a task, cgroup or object to a version.
- The unit is the function and the object is the patch module; data layout is frozen (static data changes rejected; dynamic data unverifiable), so state transfer is manual (shadow variables, callbacks).
- The safety checks are structural (traceable function, stack not containing old code, reliable unwinder) with no semantic or type check of the new code; correctness rests on the patch author.

### Gaps
- Whether the 2017 `immediate` flag still exists in current kernels was not verified (believed removed later; not confirmed from a fetched source).
- Exact mainline versions for atomic replace and the system-state API were not fetched.
- The 2009 Ksplice paper's full algorithm was not read; details come from abstract, thesis and secondary write-ups.

## Q2. Whole-kernel and subsystem live update (KUP, PROTEOS, DynAMOS, K42, Plugsched, Orthus, KShot, LUO/KHO, 2022-2026 work)

### Takeaway
Beyond functions, live update work splits into (a) whole-kernel replacement through kexec with preserved state (KUP 2016, upstream KHO in 6.16 and LUO in 6.19), (b) whole-subsystem replacement in place (Plugsched for the scheduler, Enoki for scheduling policies, Bento for file systems, sched_ext's load/unload with automatic fallback, Orthus for the KVM/QEMU stack), and (c) research OS designs built for update (PROTEOS, K42, Theseus). All of them replace one global version; rollback is either "old instance still alive" (Orthus, multikernel), reload of the previous module (Plugsched), or fallback to the built-in path (sched_ext).

### Cited Findings
**Whole-kernel replacement**
- KUP (USENIX ATC'16, Kashyap et al.): userspace checkpoint-and-restart (CRIU) around a kexec into the new kernel, no OS modification, about 3 s overall downtime, handles "any type of real kernel patches (e.g., security, minor or even major releases)", and outperforms ksplice-style hot patching in coverage; adds memory persistence for disk-less systems via binary patching and dynamic linking — [USENIX page](https://www.usenix.org/conference/atc16/technical-sessions/presentation/kashyap); [PDF](https://usenix.org/system/files/conference/atc16/atc16_paper-kashyap.pdf)
- Kexec HandOver (KHO, Mike Rapoport) was merged for 6.16 — [LWN 1033364](https://lwn.net/Articles/1033364)
- Live Update Orchestrator (LUO, Pasha Tatashin, Google) was merged for 6.19 via Andrew Morton's non-MM tree and builds on KHO — [Phoronix via linux.org](https://www.linux.org/threads/phoronix-live-update-orchestrator-luo-merged-for-linux-6-19.59788/latest); [LPC'25 slides](https://lpc.events/event/19/contributions/2052/attachments/1729/4180/LPC'25%20Live%20Update%20Orchestrator.pdf)
- LUO semantics: kexec-based update that preserves selected userspace state and keeps devices running (DMA may continue); primary use is cloud hypervisor hosts; enabled with `liveupdate=on`; userspace creates named sessions on `/dev/liveupdate` holding `struct file`s (memfd, vfio, iommufd examples) plus File-Lifecycle-Bound global objects (e.g., IOMMU core state); phases Preserve, Freeze (inside reboot syscall), Deserialize, Retrieve, Finish; abort by closing the session fd; a failed freeze unfreezes and the reboot syscall returns an error — [kernel.org LUO doc](https://docs.kernel.org/core-api/liveupdate.html)
- LUO's serialization format is a stable ABI versioned by `_COMPATIBLE` strings; compatibility is guaranteed only between kernels supporting the same ABI version — [kernel.org LUO doc](https://docs.kernel.org/core-api/liveupdate.html)
- Multikernel RFC (Cong Wang, 18 Sept 2025): several independent kernel instances on separate CPU cores sharing hardware; use cases include active-backup kernels and zero-downtime upgrade via KHO; reviewers asked for evidence and questioned it versus namespaces/cgroups/VMs; the author acknowledged spawned kernels are not prevented from affecting each other — [kexec list RFC](https://lists.infradead.org/pipermail/kexec/2025-September/033955.html); [LKML replies](https://lkml.iu.edu/2509.3/01065.html)
- Multikernel LiveUpdate (vendor, 2026): new kernel boots beside the running one on separate cores, workloads migrate gradually with per-migration validation, the old kernel "keeps running until you commit", rollback is instant; open source plus paid edition; claims are vendor-only — [multikernel.io](https://multikernel.io/products/liveupdate.html)

**Subsystem replacement in Linux**
- Plugsched (ASPLOS'23, Ma et al., Alibaba/SJTU, pp. 194-207): a boundary analyzer extracts the scheduler into a separate module; interface functions are redirected into the module; a "sched-rebuild" step reconstructs scheduler state — [GitHub README](https://github.com/aliyun/plugsched/blob/master/README.md); [ACM DOI](https://dlnext.acm.org/doi/10.1145/3582016.3582054); [researchr](https://researchr.org/publication/MaCWDS0G23/bibtex)
- Plugsched details: runqueue and sched-class state are private and reinitialized; a parallel kpatch-like stack safety check precedes redirection; "inner fields" (only scheduler-accessed) may change semantics, non-inner fields may not; struct size may change only if all fields are inner; ported Group Identity to a 4.19 kernel (7 files, >2,500 lines); example on 64 CPUs/~667 threads: load ~1.1 ms, unload ~14.2 ms; rollback by removing the RPM (direct `rmmod` unsupported); argues livepatch/kpatch lack expressiveness and eBPF "only allows small policy changes" for scheduling — [Alibaba Cloud blog](https://www.alibabacloud.com/blog/plugsched-live-update-linux-kernel-scheduler_598916)
- Plugsched cannot change data-structure size or semantics of original fields (talk slides) — [Speaker Deck](https://speakerdeck.com/wkb8s/reading-plugsched)
- Enoki (EuroSys'24): Linux schedulers in safe Rust with live upgrade of new policies, a pause of about 10 µs, and performance within 1% of CFS on average — [Enoki PDF](https://foci.uw.edu/papers/eurosys24-enoki.pdf); [Duke listing](https://scholars.duke.edu/publication/1631074)
- Bento (FAST'21): Rust kernel file systems with live upgrade at about 15 ms downtime; BentoFS stops calls, the old FS returns a state struct (`upgrade_prepare`), the new FS initializes from it (`upgrade_transfer`); new code must remain compatible with the on-disk layout — [USENIX page](https://www.usenix.org/conference/fast21/presentation/miller); [FAST'21 slides](https://www.usenix.net/sites/default/files/conference/protected-files/fast21_slides_miller.pdf); [summary](https://sliu583.gitbook.io/blog/specific-work/seminar-and-talk/fall-21-reading-list/high-velocity-kernel-file-systems-with-bento)
- sched_ext: a BPF scheduler (`struct sched_ext_ops`) can be turned on and off at any time; on error, stalled runnable task, or SysRq-S the BPF scheduler is aborted and all tasks return to the fair class; bypass mode runs during load/unload/error recovery; `SCX_OPS_SWITCH_PARTIAL` restricts it to SCHED_EXT tasks — [kernel.org sched-ext doc](https://docs.kernel.org/scheduler/sched-ext.html)

**Hypervisor/VMM stack**
- Orthus (ASPLOS'19, Alibaba/FSU, "Fast and Scalable VMM Live Upgrade in Large Cloud Infrastructure"): replaces the whole KVM/QEMU stack with three techniques: dual KVM, VM grafting, device handover; positioned against kernel live patching (cannot handle changed persistent data structures) and live migration (long delays) — [paper PDF](https://cs.fsu.edu/~zwang/files/asplos19.pdf); [Alibaba blog](https://www.alibabacloud.com/blog/alibaba-cloud-releases-major-paper-at-asplos19_594741)
- Follow-ups: KVM Forum 2022 (Alibaba) loads the new QEMU via fork+exec with device state in shared memory, noting several seconds of downtime for large VMs before optimization; KVM Forum 2020 (ByteDance) reports 12-38 ms vCPU downtime with passthrough devices — [KVM Forum 2022](https://kvm-forum.qemu.org/2022/kvm-forum-2022-Deep-Optimization-of-VMM-Live-Upgrade.pdf); [KVM Forum 2020](https://kvm-forum.qemu.org/2020/Kvm-live-upgrade-with-properly-handling%20of%20passthrough%20devices.pdf)

**Trust-reduced patch delivery**
- KShot (DSN'20, runner-up best paper): function-level patching that does not trust the target kernel; patches prepared in an SGX enclave, applied from SMM, which also keeps runtime state; evaluated on 30 critical kernel vulnerabilities — [Boise State record](https://scholarworks.boisestate.edu/cs_facpubs/385); [DSN slides](https://ningzhenyu.github.io/files/kshot-dsn20-slides.pdf)
- KShot journal extension (IEEE TDSC): ~70 µs downtime to update a 1 KB binary, 18 MB memory overhead — [IEEE Xplore](https://ieeexplore.ieee.org/document/10197440); [PDF](https://compass.sustech.edu.cn/paper/kshot-tdsc23.pdf)

**Update-oriented OS designs**
- PROTEOS (ASPLOS'13) [Background]: "state quiescence" restricts updates to safe states expressed as runtime-checked boolean "state filters"; process-level state transfer with automated state checking, hot rollback, hardware-isolated sandboxing of state transfer; 50 real updates evaluated — [VUSec PDF](https://download.vusec.net/papers/asplos-2013.pdf); [VU record](https://research.vu.nl/en/publications/safe-and-automatic-live-update-for-operating-systems/)
- "Back to the Future" adds time-traveling state transfer for fault-tolerant live update [Background] — [VU record](https://research.vu.nl/en/publications/back-to-the-future-fault-tolerant-live-update-with-time-traveling/)
- DynAMOS (EuroSys'07) [Background]: "adaptive function cloning"; execution "can be switched adaptively among multiple editions of functions, possibly concurrently running"; no kernel source changes, reversible updates, updates of non-quiescent subsystems — [IBM Research page](https://research.ibm.com/publications/dynamic-and-adaptive-updates-of-non-quiescent-subsystems-in-commodity-operating-system-kernels); [IBM report](https://dominoweb.draco.res.ibm.com/reports/rc24204.pdf); 2007 release built with gcc 3.3/2.95 only — [LKML announcement](https://lkml.iu.edu/0707.2/4045.html)
- K42 (USENIX'05) [Background]: each resource (open file, process) is a set of object instances that can be hot-swapped on the fly; with a module loader this supports dynamic update of both code and data structures — [USENIX'05 paper](https://static.usenix.org/event/usenix05/tech/general/full_papers/baumann/baumann_html/index.html)
- Theseus (OSDI'20): names "state spill" as the root obstacle to live update; components are "cells" (crates) whose metadata enables cell swapping; an old cell is dropped only when no other cell references it; reports live evolution of core components beyond prior work, including joint application-kernel evolution — [USENIX page](https://usenix.org/conference/osdi20/presentation/boos); [NSF PAR](https://par.nsf.gov/biblio/10250904)

**Taxonomy**
- A 2023 survey identifies seven granularity levels, two strategies and four capabilities of runtime patching; process-level approaches commonly rely on multi-version execution; reaching a quiescent state may never happen for highly loaded software — [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)

### Inferences
| System | Granularity | Consistency / safe point | State transfer | Rollback | Several versions at once |
|---|---|---|---|---|---|
| livepatch | function | per-task (stack check, kernel exit) | shadow vars, manual | revert transition, disable patch | transient per task, then global |
| Ksplice [Bg] | function | stop_machine, no old code on stacks | none (human check) | n/a in sources | no |
| Plugsched | scheduler subsystem | parallel stack check, redirect | sched-rebuild, private data reinit | reinstall old (RPM removal) | no |
| Enoki / Bento | scheduler policy / file system | pause calls (10 µs / 15 ms) | explicit state struct handoff (Bento) | not stated in sources | no |
| sched_ext | scheduling class | load/unload with bypass mode | none; tasks re-enqueue | auto fallback to fair class | per cgroup with sub-schedulers (Q3) |
| KUP / LUO | whole kernel | kexec reboot | CRIU / registered fds via KHO | abort before reboot (LUO) | no |
| Orthus | KVM+QEMU | VM grafting | device handover | old stack alive | two KVMs during upgrade |
| Multikernel | whole kernel | per-workload migration | workload migration, DAXFS | old kernel alive | yes, per core set |
| PROTEOS [Bg] | OS process (microkernel server) | state filters | automated, checked | hot rollback | no |
| Theseus | cell (crate) | swap when references allow | avoids state spill by design | not in sources | old cell kept while referenced |
(Each cell restates findings cited above.)
- Every in-place subsystem replacer constrains data layout (Plugsched inner-field rule, Bento on-disk compatibility, livepatch shadow variables); the whole-kernel replacers avoid layout constraints only by serializing a narrow, versioned ABI (LUO) or user-visible process state (KUP).

### Gaps
- Orthus downtime and scale figures were not retrieved (PDF returned HTTP 403).
- Enoki's state-transfer mechanism and Theseus's swap cost numbers were not read from full text.
- No 2025-2026 peer-reviewed paper on whole-kernel live upgrade was found beyond the LUO/KHO/multikernel upstream work; a search of OSDI/SOSP/EuroSys/ATC 2025-2026 proceedings returned none.
- The exact mainline version where sched_ext first landed was not confirmed from a fetched source.

## Q3. Multi-version and per-process / per-container / per-object kernels (MultiK, FACE-CHANGE, kernel views, specialization, debloating)

### Takeaway
Per-scope kernel variants exist mostly as security specialization: MultiK maps a debloated kernel per application at launch via page tables, FACE-CHANGE [Background] swaps per-application kernel views through VM introspection, SHARD specializes per application and per system call with CFI on suspicious paths. Live, per-scope versions of functional code exist upstream only behind narrow BPF interfaces: per-socket TCP congestion control via struct_ops, and per-cgroup sched_ext sub-schedulers (feature complete in 7.3, 2026).

### Cited Findings
**Per-application kernels**
- MultiK (arXiv 2019, Kuo et al.): a generic "kernel0" manages specialized kernels; at application launch the customized kernel is mapped into a new physical memory region and page-table entries redirect that application's kernel execution; "no runtime intervention is required" after this one-time cost; overhead < 1%; specialization via D-KUT (dynamic) and S-KUT (static) profiling; unmodified full kernels can run alongside; no application recompilation; integrates with Docker — [arXiv 1903.06889](https://arxiv.org/pdf/1903.06889); [project page](https://sibin.github.io/projects/multik)
- Kuo's 2022 UIUC dissertation covers MultiK plus DKut/SKut profiling — [IDEALS](https://www.ideals.illinois.edu/items/125276)
- FACE-CHANGE (DSN'14) [Background]: per-application customized kernel views built from profiling, switched transparently by a hypervisor at process context switch using VMI; missing kernel code is recovered (and logged) when an application leaves its view — [Purdue PDF](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf); KASR measured a 40% worst-case overhead for FACE-CHANGE on Apache/httperf — [KASR arXiv 1802.07062](https://arxiv.org/pdf/1802.07062); MultiK also cites FACE-CHANGE's VMI overhead as motivation for page-table switching — [arXiv 1903.06889](https://arxiv.org/pdf/1903.06889)
- SHARD (USENIX Security'21): specializes the kernel at application and system-call level, exposes ~181x less kernel code than native, dynamically enables CFI hardening in suspicious contexts; overhead NGINX 10-36%, Redis 3-10%, SPEC CPU2006 0-2.7%; prevents 90% of evaluated attacks — [USENIX page](https://www.usenix.org/conference/usenixsecurity21/presentation/abubakar)
- No 2023-2024 paper on per-container kernel specialization surfaced; closest are MultiK (Docker integration) and SHARD (per application) — [search context: MultiK](https://arxiv.org/pdf/1903.06889); [SHARD](https://www.usenix.org/conference/usenixsecurity21/presentation/abubakar)

**Per-object and per-cgroup versions behind BPF interfaces**
- BPF struct_ops TCP congestion control: a `bpf_link` update replaces a BPF CC implementation under the same name; the replacement must have identical type and name and `BPF_F_LINK`; the selftest checks that "newly created connections using the same cc name now run the new implementation"; sockets pick an algorithm per socket by name via `setsockopt(TCP_CONGESTION)` and `bpf_setsockopt()` — [commit 06da9f3b](https://kernel.googlesource.com/pub/scm/linux/kernel/git/ast/bpf/+/06da9f3bd6418e06719f15340202996f7a4c258d); [merge 226bc6ae](https://upd.dev/kernel/linux/commit/226bc6ae6405c46a6e9865835c36a1d45fc0b3bf); [patch series](https://lore.kernel.org/all/20230310043812.3087672-6-kuifeng@meta.com/)
- The merge lists `synchronize_rcu()` in `tcp_update_congestion_control()` and the TCP CC subsystem holds a reference on a registered BPF algorithm until it is unregistered — [merge 226bc6ae](https://upd.dev/kernel/linux/commit/226bc6ae6405c46a6e9865835c36a1d45fc0b3bf); [patchwork cover](https://patchwork.kernel.org/project/netdevbpf/cover/20230316023641.2092778-1-kuifeng@meta.com/mbox)
- sched_ext cgroup sub-schedulers (Tejun Heo): BPF schedulers attach to cgroup nodes in a hierarchy up to `SCX_SUB_MAX_DEPTH` = 4; a parent controls which CPUs each child may use; skeleton Sept 2025, v1 21 Jan 2026, v3 4 Mar 2026 — [v1 patchset](https://lkml.iu.edu/hypermail/linux/kernel/2601.2/10134.html); [v3 patchset](https://lkml.iu.edu/2603.0/07531.html); [LWN 1055490](https://lwn.net/Articles/1055490/)
- With Linux 7.3 (Phoronix, 22 Aug 2026) sub-scheduler support is "feature complete", adding per-CPU capability delegation from parent to child and fixing cgroup migration across sub-scheduler boundaries — [Phoronix](https://phoronix.com/news/Linux-7.3-sched-ext); [7.3 merge](https://upd.dev/kernel/linux/commit/11260c335ec6071af5543aef73000b28f041c124)
- Current sched_ext docs reference a "root" scheduler, per-scheduler `events` files and `CONFIG_EXT_SUB_SCHED` bypass DSQs — [kernel.org sched-ext doc](https://docs.kernel.org/scheduler/sched-ext.html)

**Concurrent versions in update systems**
- DynAMOS [Background] switches among "multiple editions of functions, possibly concurrently running" — [IBM report](https://dominoweb.draco.res.ibm.com/reports/rc24204.pdf)
- Orthus runs "dual KVM" during VMM upgrade — [paper PDF](https://cs.fsu.edu/~zwang/files/asplos19.pdf)
- Livepatch exposes per-task old/new state only while a transition is in progress — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html)
- Multikernel runs independent kernels per core set with no isolation between them yet — [LKML replies](https://lkml.iu.edu/2509.3/01065.html)
- Compiler "function multiverse" approaches implement dynamic variability at function level — [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)

### Inferences
- MultiK is the closest prior art to per-process kernel versions without runtime mediation (page-table switching), but its variants are subsets of one kernel image fixed at launch; there is no live replacement after launch and no new code, only removed code.
- struct_ops and sched_ext sub-schedulers already give per-object and per-cgroup version selection with verifier-checked code on shared kernel memory, but only at predefined ops-table hooks (`tcp_congestion_ops`, `sched_ext_ops`), not for arbitrary kernel components; sched_ext adds hierarchical mediation (parent delegates CPUs).
- From the struct_ops evidence, updating a named algorithm changes what new sockets get; whether existing sockets keep the old implementation is not stated in the fetched text (the RCU sync and per-algorithm reference suggest old code stays alive while referenced, but this is an inference).

### Gaps
- Whether MultiK shares kernel data between the specialized kernels, and how it handles shared kernel threads and interrupts, was not confirmed from full text.
- Per-container kernels via virtualization (Kata, gVisor, X-Containers) were not researched here; they provide per-container kernel versions through mediation (VM or sandbox boundary), which is the contrast case.
- Existing-socket behavior on struct_ops link update needs a read of `tcp_update_congestion_control()` source.

## Q4. Dynamic software update theory: version consistency, Ginseng, Kitsune, Rubah, Mvedsua, formal correctness

### Takeaway
DSU theory centers on when an update may happen (update points, quiescence, transactional version consistency) and how state is transformed (eager vs lazy). Formal work proves update correctness against client specifications on a merged old/new program (Hayden et al., VSTTE'12) and defines version consistency in core calculi (Proteus-tx). Mvedsua (ASPLOS'19) runs old and new versions side by side and rolls back on divergence, the only DSU line that keeps two versions live, and it does so in separate processes with syscall interception.

### Cited Findings
- Ginseng [Background, PLDI'06]: function indirection and type wrappers; developer annotations define safe update points — [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)
- Kitsune [Background, OOPSLA'12]: whole-program updating for C (not per-function); single- and multi-threaded; tool support generates state transformation/transfer code with light annotation — [UMD DRUM](https://drum.lib.umd.edu/handle/1903/12496); [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)
- Rubah [Background, OOPSLA'14]: DSU for Java on a stock JVM via libraries and bytecode rewriting; eager parallel state transfer or lazy transfer where proxies transform outdated objects on first access and then remove themselves — [SPLASH 2014](https://2014.splashcon.org/details/splash2014-artifacts/3/Rubah-DSU-for-Java-on-a-stock-JVM); [paper draft](https://www.dpss.inesc-id.pt/~lveiga/papers/oopsla-2014-rubah-pina-accepted.pdf)
- Mvedsua (ASPLOS'19, Pina, Andronidis, Hicks, Cadar): Kitsune + Varan multi-version execution; the update runs in parallel with the original (no service delay); responses are compared on the same inputs; programmers specify expected differences; unexpected divergence triggers rollback; the new version is made permanent after a warm-up; evaluated on Redis, Memcached, Vsftpd — [Imperial SRG](https://srg.doc.ic.ac.uk/publications/19-mvedsua-asplos.html); [PDF](https://www.cs.umd.edu/~mwh/papers/mvedsua.pdf)
- Mvedsua requires program modifications and intercepts system calls (per Sinatra's related-work comparison) — [arXiv 2106.04655](https://arxiv.org/pdf/2106.04655)
- Transactional version consistency (TVC): programmers mark blocks that must execute entirely under one version; formalized in the Proteus-tx calculus with contextual effects — [Neamtiu et al. TR](https://www.cs.ucr.edu/~neamtiu/pubs/ctxeffs-tr.pdf)
- Hayden, Magill, Hicks, Foster, Foster (VSTTE'12): client-oriented specifications checked by off-the-shelf verifiers against a merged program combining old and new versions; the merge is formalized and proved correct; C implementation on Redis updates found faulty patches; ~4x slowdown in verification vs single-version programs — [UMD page](https://www.cs.umd.edu/~mwh/papers/hayden12dsucorrect.html); [DRUM](https://drum.lib.umd.edu/handle/1903/12167)
- Bierman et al. proposed an update calculus for reasoning about type safety and semantic correctness of updates — [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)
- Katana detects safe update points automatically by monitoring stacks but gives no time bound; TEDSUTO systematically tests old vs new behavior before deployment — [arXiv 2203.12132](https://arxiv.org/pdf/2203.12132)
- Theseus attributes difficulty of live update to "state spill" and found it in 94% of Android system services (STATESPY study) — [Theseus OSDI'20 page](https://usenix.org/conference/osdi20/presentation/boos); [EuroSys'17 slides](https://www.theseus-os.com/kevinaboos/docs/State%20Spill%20Slides%20EuroSys%202017.pdf)

### Inferences
- Classical DSU correctness notions (TVC, update points, Hayden's merged-program specs) assume one program moves from version v to v+1; none defines correctness for N versions coexisting indefinitely over shared state, which is the per-scope case.
- Lazy per-object transformation (Rubah proxies, livepatch `get_or_alloc` shadow variables) is the DSU primitive closest to per-object versioning, but it migrates objects forward rather than letting objects stay on different versions.

### Gaps
- Ginseng's PLDI'06 text was not fetched directly; facts come from the survey.
- No 2018-2026 formal DSU work specific to kernels (e.g., mechanized proofs of livepatch consistency) was found.

## Q5. What none of these provide that a per-scope multi-version design (eBPFOS) would need

### Takeaway
No surveyed system combines (1) arbitrary kernel components (not only predefined hooks) as the replaceable unit, (2) several versions live at once and selected persistently per process, cgroup or object, (3) shared memory state between versions with a checked layout contract, (4) a machine safety check of every version at link time, and (5) dispatch with no runtime mediation layer. Each prior line covers at most two or three of these.

### Cited Findings
- Livepatch: function unit, global target state, per-task mixing only during transition, data layout frozen, no semantic check — [kernel.org livepatch doc](https://docs.kernel.org/livepatch/livepatch.html); [kpatch GitHub](https://github.com/dynup/kpatch)
- Plugsched: whole scheduler, one version, data-layout restrictions, stack check — [Alibaba Cloud blog](https://www.alibabacloud.com/blog/plugsched-live-update-linux-kernel-scheduler_598916)
- KUP/LUO: whole kernel, one version, state limited to checkpointed processes or registered file handlers, ABI version must match — [KUP](https://www.usenix.org/conference/atc16/technical-sessions/presentation/kashyap); [LUO doc](https://docs.kernel.org/core-api/liveupdate.html)
- MultiK: per-application kernels without runtime mediation, but chosen at launch and limited to debloated variants — [arXiv 1903.06889](https://arxiv.org/pdf/1903.06889)
- FACE-CHANGE: per-application views through VMI mediation, up to 40% overhead — [KASR arXiv 1802.07062](https://arxiv.org/pdf/1802.07062)
- sched_ext sub-schedulers and struct_ops CC: verifier-checked, per-cgroup / per-socket versions on shared memory, but only for scheduling and congestion-control ops tables; sched_ext uses parent-to-child CPU delegation — [Phoronix 7.3](https://phoronix.com/news/Linux-7.3-sched-ext); [commit 06da9f3b](https://kernel.googlesource.com/pub/scm/linux/kernel/git/ast/bpf/+/06da9f3bd6418e06719f15340202996f7a4c258d)
- Mvedsua: two live versions with divergence-based rollback, but in separate processes with syscall interception and only until the update is committed — [Imperial SRG](https://srg.doc.ic.ac.uk/publications/19-mvedsua-asplos.html); [arXiv 2106.04655](https://arxiv.org/pdf/2106.04655)
- Orthus/multikernel: two whole stacks coexist, but partitioned (per VM / per core set) and only for the duration of migration or by explicit workload placement — [Orthus PDF](https://cs.fsu.edu/~zwang/files/asplos19.pdf); [multikernel.io](https://multikernel.io/products/liveupdate.html)
- KShot secures patch delivery against an untrusted kernel but checks no property of the patch code itself — [Boise State record](https://scholarworks.boisestate.edu/cs_facpubs/385)
- Caveat for a verifier-based design: an IEEE S&P 2025 study reports the eBPF verifier "has proven unreliable, with numerous vulnerabilities allowing unsafe programs to bypass its checks" — [nebelwelt.net PDF](https://www.nebelwelt.net/files/25Oakland.pdf)
- Plugsched authors state eBPF only supports small scheduling policy changes — [Alibaba Cloud blog](https://www.alibabacloud.com/blog/plugsched-live-update-linux-kernel-scheduler_598916)

### Inferences
- Missing pieces a per-scope design must supply itself:
  1. **Version selection as persistent state** per task/cgroup/object, versus livepatch's transient per-task flag and LUO/KUP's single successor kernel.
  2. **Co-existing versions over one copy of shared data**: prior in-place systems freeze or narrowly constrain layouts (shadow variables, Plugsched inner fields, Bento on-disk compatibility); whole-kernel systems serialize a versioned ABI. A per-scope design needs an explicit per-structure compatibility contract checked when a version links.
  3. **A correctness notion for N concurrent versions**: TVC and Hayden-style merged-program verification define v to v+1 correctness; cross-version interaction on shared objects (object created by version A, used by version B) has no counterpart in the surveyed theory.
  4. **Safe points per scope**: livepatch's stack check and kernel-exit switching are per task; a per-object scope needs a rule for objects reached from tasks of different scopes (sched_ext handles this only for cgroup migration across sub-scheduler boundaries).
  5. **Per-scope rollback**: sched_ext's fallback to the fair class and Mvedsua's divergence rollback are the only automatic rollback mechanisms found; both are whole-scheduler or whole-process.
  6. **Mediation-free dispatch for arbitrary components**: MultiK (page tables) and struct_ops/sched_ext (ops tables) are mediation-free, each at one fixed boundary.
- Positioning sentence the evidence supports: prior systems vary along granularity (function, subsystem, whole kernel) for one global version, or vary per scope only at a few predefined BPF hook tables or as launch-time debloated images; eBPFOS's claim is per-scope live versions of arbitrary compiled kernel components with link-time verification.

### Gaps
- Whether any 2025-2026 work proposes per-cgroup or per-process livepatch (versions pinned to scopes) was searched for indirectly and none was found; a targeted LKML search on "per-cgroup livepatch" was not run.
- Verifier-reliability numbers (count of bypass CVEs) from the S&P 2025 study were not extracted.
