# eBPF as a mechanism for replaceable/extensible kernel components, and safe kernel extension research (2020-2026)

Positioning note for the report writer: eBPFOS compiles an unmodified Linux kernel into eBPF components, verifies them with the stock eBPF verifier at link time, and swaps components live per scope. Two papers below (Kops, gpu_ext) list Yusheng Zheng as first author, i.e. the reader's own group; treat them as the reader's prior work, not independent evidence.

## Q1. sched_ext: design, merge into Linux 6.12 and the debate, adoption, 2025-2026 developments

### Takeaway
sched_ext lets a whole CPU scheduling policy be written as a BPF struct_ops table (`sched_ext_ops`); the kernel falls back to the fair class on any error or stall, which is its safety story beyond the verifier. It was merged for 6.12 after Linus overrode the scheduler maintainer's objections; by 2025-2026 Meta runs scx_layered fleet-wide on GPU hosts and is evaluating scx_lavd (born for Valve's Steam Deck via Igalia) as a fleet default, and upstream work has moved to hierarchical cgroup sub-schedulers with capability-based CPU delegation.

### Cited Findings
Design
- Second revision (Jan 2023) by Tejun Heo with David Vernet, Josh Don, Barret Rhoden: new class SCHED_EXT placed between SCHED_IDLE and SCHED_NORMAL; one BPF scheduler system-wide; callbacks include select_cpu(), enqueue(), dispatch(), update_idle(), runnable(), running(), stopping(), quiescent(), cpu_acquire()/cpu_release(); if a runnable task waits too long (30 s default) the BPF scheduler is unloaded — [LWN, "The extensible scheduler class", Feb 10 2023](https://lwn.net/Articles/922405/)
- Userspace loads the scheduler as a `struct sched_ext_ops` table; only `ops.name` is mandatory; default fair-class behaviour is restored when the BPF scheduler exits, on SysRq-S, or on any internal error including stalled runnable tasks ("the default scheduling behavior is restored anytime an error is detected") — [kernel docs, sched-ext](https://docs.kernel.org/scheduler/sched-ext.html)
- Dispatch queues (DSQs): one global FIFO (`SCX_DSQ_GLOBAL`), one local DSQ per CPU (`SCX_DSQ_LOCAL`), custom DSQs via `scx_bpf_create_dsq()`; `scx_bpf_dsq_insert()` (FIFO) and `scx_bpf_dsq_insert_vtime()` (priority order) — [kernel docs, sched-ext](https://docs.kernel.org/scheduler/sched-ext.html)
- `SCX_OPS_SWITCH_PARTIAL`: only SCHED_EXT-policy tasks go to the BPF scheduler; otherwise all SCHED_NORMAL/BATCH/IDLE tasks do — [kernel docs, sched-ext](https://docs.kernel.org/scheduler/sched-ext.html)
- ABI: "the APIs provided by sched_ext to BPF schedulers programs have no stability guarantees"; ops, constants and `scx_bpf_` kfuncs may change between kernels — [kernel docs, sched-ext](https://docs.kernel.org/scheduler/sched-ext.html)

Debate and merge
- Scheduler maintainer Peter Zijlstra on v1: "I hate all of this"; concerns: >10,000 lines of core code, exposure of scheduler internals, risk of fragmenting Linux and stalling CFS work; precedent of the 2004 rejection of pluggable schedulers (Con Kolivas era) — [LWN, Feb 2023](https://lwn.net/Articles/922405/)
- June 11 2024: Torvalds decided to merge for 6.11, "overriding the scheduler maintainer": "I honestly see no reason to delay this any more"; he called it "the major (private) discussion at last year's kernel maintainer summit" — [LWN, "Extensible scheduler class to be merged for 6.11"](https://lwn.net/Articles/978007/)
- It missed 6.11 after technical issues were raised, then was queued in Tejun Heo's for-6.12 branch — [Phoronix](https://www.phoronix.com/news/sched_ext-Ahead-Of-Linux-6.12)
- "[GIT PULL] sched_ext: Initial pull request for v6.12" (Sept 2024) — [LKML archive](https://lkml.iu.edu/hypermail/linux/kernel/2409.1/07472.html); merge commit 88264981 by Linus — [kernel mirror](https://lab.nexedi.cn/kirr/linux/-/commit/88264981f2082248e892a706b2c5004650faac54); 6.12 released with "extensible scheduler" after much debate — [heise](https://heise.de/-9949941)

Adoption
- scx repository README: Meta and Google "are fully committed to sched_ext" and Meta is "in the process of mass production deployment" — [sched-ext/scx GitHub](https://github.com/sched-ext/scx)
- scx_layered described as widely deployed across Meta's fleet — [SREcon24 EMEA slides (Hodges)](https://usenix.org/system/files/srecon24emea_slides-hodges.pdf); [SCaLE 22x slides](https://socallinuxexpo.org/sites/default/files/presentations/SCALE%2022x%20-%20Writing%20Production%20Ready%20Schedulers%20using%20Sched%20Ext.pdf)
- LPC 2025 (Dec 2025): Meta deployed scx_layered to the entire Reality Labs GPU fleet (tens of thousands of GPUs) for AI training, per-job opt-in — [LPC 2025 contribution 2039](https://lpc.events/event/19/contributions/2039/); [slides](https://lpc.events/event/19/contributions/2039/attachments/1872/4016/%5BLPC%5D%20Accelerating_AI_Training_With_Sched_Ext.pdf)
- scx_lavd (Latency-criticality Aware Virtual Deadline) by Igalia's Changwoo Min, motivated by Steam Deck gaming frame rates; Rust userspace + BPF policy — [LPC 2024 slides](https://lpc.events/event/18/contributions/1713/attachments/1425/3058/scx_lavd-lpc-mc-24.pdf); [Phoronix](https://phoronix.com/news/LAVD-Scheduler-Linux-Gaming)
- Bazzite (gaming distro) forum: LAVD on by default on Steam Deck hardware in its testing branch — [Universal Blue forum](https://universal-blue.discourse.group/t/ladv-scheduler-in-bazzites-testing-branch/3062) (community source)
- LPC 2025 talk by David Dai and Ryan Newton (Meta), "How do we make a Steam Deck scheduler work on large servers": need for a default fleet scheduler that "just works"; scx_layered performs well but is hard to tune and maintain — [LPC 2025 contribution 2099](https://lpc.events/event/19/contributions/2099/); [slides](https://lpc.events/event/19/contributions/2099/attachments/1875/4020/lpc-2025-lavd-meta.pdf). Press framed LAVD as Meta's new default ([Slashdot/Phoronix, Dec 2025](https://linux.slashdot.org/story/25/12/23/227227/meta-is-using-the-linux-scheduler-designed-for-valves-steam-deck-on-its-servers)); the LPC abstract frames it as a candidate default — conflicting strength of claim.
- Google: committed contributor per the scx README; no source found describing a Google production deployment — [sched-ext/scx](https://github.com/sched-ext/scx)

2025-2026 developments
- Jan 2026: Tejun Heo posted cgroup sub-scheduler support (v1, for-6.20): schedulers attach to cgroup nodes, max depth four, per-scheduler slice/watchdog/bypass state — [LKML v1](https://lkml.iu.edu/hypermail/linux/kernel/2601.2/10134.html); v2 rebased on for-7.1 with enable/disable and nested dispatch; a sub-sched attaches only if the nearest ancestor implements and grants the attach callback — [LKML v2](https://lkml.iu.edu/2602.3/02071.html); v3 (Mar 4 2026) says Heo planned to apply it soon — [LKML v3](https://lkml.iu.edu/2603.0/07531.html)
- July 2 2026: 32-patch "Capability-based CPU delegation for sub-schedulers" (for-7.3): capabilities SCX_CAP_ENQ_IMMED / SCX_CAP_ENQ / SCX_CAP_PREEMPT per scheduler and CPU ID; root holds all; `scx_bpf_sub_grant()`/`scx_bpf_sub_revoke()`; child set ⊆ parent set; parent can evict a child with `scx_bpf_sub_kill()`; ~3,979 insertions — [LWN 1081314](https://lwn.net/Articles/1081314/)
- LWN (July 16 2026) on the enqueue() series: sub-scheduler work "nearing completion" — [LWN 1082717](https://lwn.net/Articles/1082717/) (via search summary)

### Inferences
- sched_ext's safety argument has two layers: the verifier proves memory/termination safety of each callback, and a runtime watchdog plus fallback to the fair class bounds liveness damage. eBPFOS components replacing scheduler internals would need an equivalent liveness fallback, since verifier acceptance alone says nothing about scheduling progress.
- The sub-scheduler/capability work is the first upstream design for per-scope (per-cgroup) replacement of a kernel policy with nested delegation; it is the closest upstream analogue to eBPFOS's "per-scope versions".
- The explicit "no stability guarantees" stance shows upstream accepts BPF-replaceable subsystems only with an unstable kfunc/ops ABI — compatible with eBPFOS replacing internals at link time against a specific kernel build.

### Gaps
- Merge status of cgroup sub-schedulers into a released kernel (7.1/7.2) not confirmed from a primary source.
- No primary Valve/SteamOS statement found on shipping scx_lavd by default in SteamOS itself (only Bazzite community evidence).
- Google production use of sched_ext: no public evidence located.

## Q2. BPF struct_ops subsystems by 2026; arena, kfuncs, tokens, signed programs

### Takeaway
struct_ops (5.6, 2020) generalized "replace a kernel ops table with BPF"; merged users by 2026 are TCP congestion control, HID (6.11), sched_ext (6.12), Qdisc (6.16), SMC handshake control, and io_uring event loops (7.1). Memory-management users (OOM, memcg, THP order) and cpufreq/cpuidle governors remain RFC/patch series; FUSE-BPF stayed out of tree in Android. Supporting infrastructure (arena 6.9, BPF token 6.9, signed programs 6.18, inlinable-kfunc RFC) has steadily widened what BPF components can hold and who may load them.

### Cited Findings
struct_ops core
- Feb 2020: struct_ops lets BPF replace an "operations structure" of function pointers; first user TCP congestion control (`tcp_congestion_ops`), merged for 5.6; `verifier_ops` checks each replacement function, `check_member()`/`init_member()` decide which members may be BPF-implemented; Corbet: "other uses will show up sooner rather than later", naming LSM hooks and `file_operations` as possible targets — [LWN 811631](https://lwn.net/Articles/811631/)
- ebpf.io struct_ops type list: `tcp_congestion_ops`, `hid_bpf_ops`, `sched_ext_ops`, `Qdisc_ops`, `smc_hs_ctrl_ops`, `io_uring_bpf_ops` — [docs.ebpf.io struct_ops](https://docs.ebpf.io/linux/program-type/BPF_PROG_TYPE_STRUCT_OPS/)

Merged subsystems
- HID: 6.11 rewrote HID-BPF "to use bpf struct_ops instead of a tracing endpoint" — [HID 6.11 pull](https://lkml.iu.edu/hypermail/linux/kernel/2407.2/00508.html); `hid_bpf_ops` callbacks hid_device_event, sleepable hid_rdesc_fixup — [kernel docs v6.11](https://docs.kernel.org/6.11/hid/hid-bpf.html); 6.12 adds hid_hw_request, hid_hw_output_report — [kernel docs v6.12](https://docs.kernel.org/6.12/hid/hid-bpf.html)
- sched_ext: 6.12 (see Q1).
- Qdisc: Amery Hung's series implementing qdiscs via struct_ops (2024-2025) — [patchwork cover](https://patchwork.kernel.org/project/netdevbpf/cover/20250131192912.133796-1-ameryhung@gmail.com/mbox); ebpf.io labels `Qdisc_ops` v6.16 — [docs.ebpf.io Qdisc_ops](https://docs.ebpf.io/linux/program-type/BPF_PROG_TYPE_STRUCT_OPS/Qdisc_ops); Kconfig gated on BPF_SYSCALL && BPF_JIT && DEBUG_INFO_BTF — [commit mirror](https://mirrors.lzu.edu.cn/git/linux-net/-/commit/c8240344956e3f0b4e8f1d40ec3435e47040cacb)
- SMC: `smc_hs_ctrl_ops` with fields name, flags, syn_option, synack_option — [docs.ebpf.io](https://docs.ebpf.io/linux/program-type/BPF_PROG_TYPE_STRUCT_OPS/smc_hs_ctrl_ops/)
- io_uring: Pavel Begunkov's "BPF controlled io_uring" (v4 Jan 27 2026) — [LWN 1056193](https://lwn.net/Articles/1056193/); merge commit "Add a callback driven main loop for io_uring, and BPF struct_ops on top to allow implementing custom event loop logic" — [commit 23acda7c mirror](https://mirrors.lzu.edu.cn/git/linux-nf/-/commit/23acda7c221a76ff711d65f4ca90029d43b249a0); `io_uring_bpf_ops` v7.1, `loop_step` callback replaces io_uring_enter's job; kfuncs `bpf_io_uring_get_region()`, `bpf_io_uring_submit_sqes()` — [docs.ebpf.io io_uring_bpf_ops](https://docs.ebpf.io/linux/program-type/BPF_PROG_TYPE_STRUCT_OPS/io_uring_bpf_ops/)

Proposed (unmerged as of sources found)
- OOM: Roman Gushchin "mm: BPF OOM" — RFC Apr 2025 [patchew](https://patchew.org/linux/20250428033617.3797686-1-roman.gushchin@linux.dev); v1 Aug 2025 [LKML](https://lkml.iu.edu/2508.2/02425.html); v2 Oct 2025 (23 patches): one system-wide `bpf_oom_ops` plus one per memcg, `handle_out_of_memory` runs before the in-kernel killer [patchew v2](https://patchew.org/linux/20251027231727.472628-1-roman.gushchin@linux.dev/20251027231727.472628-7-roman.gushchin@linux.dev); v3 bpf-next Jan 2026 (17 patches): handlers run until memory is freed, else the kernel OOM killer runs; sleepable callback for cgroup iterators — [LKML v3](https://lkml.iu.edu/2601.3/02858.html); [LWN 1056177](https://lwn.net/Articles/1056177/)
- memcg: Hui Zhu "BPF struct_ops for dynamic memory protection and async reclaim" RFC v7 (May 2026), `memcg_bpf_ops` with `memcg_charged` on the charge path; earlier `memcg_nr_pages_over_high`, `get_high_delay_ms` — [LKML v7](https://lkml.iu.edu/2605.3/02290.html); [LWN 1074479](https://lwn.net/Articles/1074479/); `bpf_proactive_reclaim()` kfunc series — [LWN 1092693](https://lwn.net/Articles/1092693/)
- THP: Yafang Shao "mm, bpf: BPF based THP order selection", struct_ops `bpf_thp_ops`, one program at a time, live-updatable; v10 RFC (Oct 2025) warns the capability is unstable and might be removed — [LKML v9](https://lkml.iu.edu/hypermail/linux/kernel/2509.3/05080.html); [LKML v10](https://lkml.iu.edu/hypermail/linux/kernel/2510.1/08291.html); [LWN 1037490](https://lwn.net/Articles/1037490/)
- cpufreq: Yipeng Zou (Huawei) RFC "cpufreq_ext" governor, Sept 2024, callbacks get_next_freq, get_sampling_rate, init, exit — [patchwork linux-pm](https://patchwork.kernel.org/project/linux-pm/patch/20240927101342.3240263-2-zouyipeng@huawei.com); cpuidle: Lin Yikai (vivo) 2025 "BPF-based extensible cpuidle policy via struct_ops" — [bpf list](https://spinics.net/lists/bpf/msg153097.html)
- FUSE: Daniel Rosenberg's fuse-bpf RFC v3 (37 patches, 2023), reviewers asked to split passthrough first — [LKML](https://lkml.iu.edu/hypermail/linux/kernel/2304.2/06148.html); [LWN 937433](https://lwn.net/Articles/937433); fuse-bpf ships in Android out-of-tree kernels — [Android commit mirror](https://git.evolution-x.org/anierin/msm-5.15/commit/f5f4199c102a)

Infrastructure
- BPF arena: merged in the 6.9 merge window as shared memory between BPF programs and user space, alongside cond_break — [LWN 6.9 merge window](https://lwn.net/Articles/965141); proposal by Alexei Starovoitov — [LWN 961941](https://lwn.net/Articles/961941); 2026 patchset for direct kernel-side access to the arena — [LKML](https://lkml.rescloud.iu.edu/2605.2/01396.html)
- BPF token: Andrii Nakryiko, bpffs-based delegation of BPF capabilities to unprivileged (user-namespaced) processes; merged in 6.9 — [Incus docs](https://linuxcontainers.org/incus/docs/main/explanation/bpf-tokens/); series history — [LWN 947723](https://lwn.net/Articles/947723/); [v-final lore](https://lore.kernel.org/r/20240119050000.3362312-1-andrii@kernel.org)
- Signed BPF programs: KP Singh's "Signed BPF programs" series (June-Aug 2025) — [LSM archive v3](https://kernsec.org/pipermail/linux-security-module-archive/2025-August/052205.html); accepted in 6.18 though "not everyone is satisfied with the implementation" — [LWN 1042625](https://lwn.net/SubscriberLink/1042625/1f1af3e850d0b33b); May 2026 "Signed BPF + IPE Policies" for LSM enforcement — [LSM archive](https://kernsec.org/pipermail/linux-security-module-archive/2026-May/057556.html)
- Inlinable kfuncs RFC (Eduard Zingerman, Nov 2024, 11 patches): kfuncs in `kernel/bpf/inlinable_kfuncs.c` are compiled to LLVM bitcode and then to a BPF ELF with `llc`, reusing kernel headers; the verifier clones each body as a hidden subprogram per callsite, verifies and inlines it, with dead-code and constant-branch removal; first targets dynptr kfuncs — [patchwork cover](https://patchwork.kernel.org/project/netdevbpf/cover/20241107175040.1659341-1-eddyz87@gmail.com); [LWN 997401](https://lwn.net/Articles/997401/); LSF/MM/BPF 2025 follow-up: compiling through clang/llc loses static inline functions such as skb header pointer helpers — [bpfconf 2025 slides](https://bpfconf.ebpf.io/bpfconf2025/bpfconf2025_material/lsfmm25-kfuncs-inlining-eduard-zingerman.pdf)
- BPF ISA standardized as RFC 9669 (Oct 2024) — [RFC Editor](https://www.rfc-editor.org/rfc/rfc9669)

### Inferences
- Upstream replaceability is per-ops-table: each subsystem must hand-define a struct_ops type, kfunc allowlist, and `check_member` rules. Coverage after six years is ~6 subsystems; mm (the largest) is still entirely RFC. eBPFOS's "compile the existing kernel into components" sidesteps the per-subsystem interface design that gates each of these series.
- The inlinable-kfunc RFC is the closest upstream precedent to eBPFOS's core move: ordinary kernel C compiled with clang/llc into BPF bytecode and passed through the verifier. Its reported friction (static inline loss, payoff only if many kfuncs benefit) is directly relevant evidence.
- Signed programs + BPF token address who may load components; eBPFOS's link-time verification plus signing could reuse the 6.18 signature path.

### Gaps
- Exact kernel version for `smc_hs_ctrl_ops` and the final merged form of BPF qdisc (6.16 per ebpf.io; not confirmed from kernel.org release notes).
- Merge status (as of Nov 2026) of BPF OOM, memcg_bpf_ops, bpf_thp_ops, cpufreq_ext, cpuidle struct_ops: only patch postings found.
- No 2025-2026 source on fuse-bpf upstream status.
- Merge status of inlinable kfuncs beyond the RFC and the 2025 talk.

## Q3. Safe kernel extension and verification research

### Takeaway
Research splits into three camps: (a) relax or replace the verifier while keeping safety (KFlex: verifier for kernel-interface compliance + runtime SFI for extension memory; Rex: safe Rust with no verifier); (b) make the verifier more precise via proofs computed in userspace and checked in-kernel (BCF, VEP, LPC 2026 proof-carrying verification, Exoverifier); (c) verify or test the verifier and JIT themselves (Agni, State Embedding, Veritas, Jitterbug, Serval, Jitk, PREVAIL as an alternative analyzer). Hardware isolation (MOAT, HIVE, SafeBPF) adds defense in depth. Kops is the reader's own line (native operations with verifier-checked proof sequences).

### Cited Findings
Extension frameworks
- KFlex (SOSP'24; Dwivedi, Iyer, Kashyap): splits safety into kernel-interface compliance (checked statically by reusing the eBPF verifier) and extension correctness (memory safety of extension-owned memory and termination, via lightweight runtime checks/SFI); backward compatible with eBPF bytecode — [project page](https://rs3lab.github.io/KFlex); [paper PDF](https://rishabh246.github.io/files/kflex.pdf); [LPC 2024](https://lpc.events/event/18/contributions/1943/)
- Rex (ATC'25; Jinghao Jia et al.): Rust extensions with no in-kernel verifier; toolchain rejects unsafe Rust; trusted kernel crate wraps helper interface; small runtime handles termination, stack safety, panics; adds the Rust toolchain to the TCB — [USENIX ATC'25](https://www.usenix.org/conference/atc25/presentation/jia); [arXiv 2502.18832](https://arxiv.org/pdf/2502.18832)
- "Kernel extension verification is untenable" (HotOS'23; Jia, Sahu, Oswald, Williams, Le, Xu): verifier has become a liability; helper "escape hatches" bypass its guarantees; proposes safe-Rust extensions — [HotOS'23 PDF](https://sigops.org/s/conferences/hotos/2023/papers/jia.pdf)
- Kops (arXiv 2606.24213, June 2026; Zheng, Ji, Tao, Sun, Zhang, Williams, Quinn): each operation has a proof sequence of ordinary eBPF instructions (checked by the existing verifier) and a native emit (the only per-operation TCB addition); seven operations (e.g. rotate, conditional select); Lean 4 proofs that native emit equals proof sequence; up to 24% on microbenchmarks, up to 12% on production apps (x86-64, ARM64); eBPF up to 2x slower than native; whole-program native replacement 2.358x at larger TCB — [arXiv](https://arxiv.org/abs/2606.24213)

Proof-carrying / refinement verifiers
- BCF (SOSP'25; Hao Sun, Zhendong Su), "Prove It to the Kernel": kernel does lightweight symbolic tracking, userspace produces a proof, ~5k LOC in-kernel linear-time checker; 8M proof checked in ~3 s — [LPC slides](https://lpc.events/event/19/contributions/2179/attachments/1829/3927/main.pdf); RFC "bpf: Introduce proof-based verifier enhancement" (17 patches, Nov 2025) — [LKML](https://lkml.iu.edu/2511.0/06798.html); [patchew](https://patchew.org/linux/20251106125255.1969938-1-hao.sun@inf.ethz.ch)
- VEP (NSDI'25; Xiwei Wu et al., SJTU): annotation-guided C-level verifier (VEP-C), annotation-aware compiler, bytecode-level in-kernel proof checker (VEP-eBPF); handles programs the Linux verifier and PREVAIL reject — [USENIX NSDI'25](https://www.usenix.org/conference/nsdi25/presentation/wu-xiwei)
- LPC 2026 "Proof-Carrying Verification for eBPF" (Fink, Sprokholt, Achermann, Bhatotia, TUM; Oct 5 2026): untrusted userspace generator + SMT, small in-kernel checker with restricted eBPF-specific rules; contrasts Exoverifier (Lean-based general proof objects), VEP (annotations), BCF (refines existing verifier) — [LPC 2026](https://lpc.events/event/20/contributions/2440/)
- PREVAIL (PLDI'19; Gershuni et al.): abstract-interpretation verifier with Zone domain, supports loops, no more false alarms than Linux verifier — [PLDI'19](https://pldi19.sigplan.org/details/pldi-2019-papers/44/Simple-and-Precise-St); [PDF](https://elazarg.github.io/pldi19main-final.pdf)

Verifying/testing the verifier
- Agni (CAV'23; Vishwanathan, Shachnai, Narayana, Nagarakatte): extracts SMT semantics of range analysis from kernel C; checked 16 versions (4.14-5.19); 5.13-5.19 sound; synthesized bug-triggering programs in ~97% of failing cases; first soundness/optimality proofs for tnum add/sub; used in kernel CI — [Agni project](https://people.cs.rutgers.edu/~sn349/agni/); [Springer](https://link.springer.com/chapter/10.1007/978-3-031-37709-9_12); [GitHub](https://github.com/bpfverif/agni)
- Follow-on: "Fixing Latent Unsound Abstract Operators in the eBPF Verifier" (SAS'24) — [SPLASH/SAS 2024](https://2024.splashcon.org/details/sas-2024-papers/10/Fixing-Latent-Unsound-Abstract-Operators-in-the-eBPF-Verifier-of-the-Linux-Kernel-NE)
- State Embedding (OSDI'24; Hao Sun, Zhendong Su): 15 previously unknown verifier logic bugs in one month, 10 fixed, 2 exploitable for LPE — [USENIX OSDI'24](https://www.usenix.org/conference/osdi24/presentation/sun-hao)
- Veritas (EuroSys'24), "Finding Correctness Bugs in eBPF Verifier with Structured and Sanitized Program": 13 verifier bugs — [CityU record](https://scholars.cityu.edu.hk/en/publications/finding-correctness-bugs-in-ebpf-verifier-with-structured-and-san/)

Verified JITs and push-button verification
- Jitterbug (OSDI'20; Nelson, Van Geffen, Torlak, Wang): JIT correctness spec + automated proofs; paper abstract reports 16 new bugs in five deployed JITs and a new verified RV32 JIT; the later dissertation counts >30 JIT bugs — [USENIX OSDI'20](https://www.usenix.org/conference/osdi20/presentation/nelson); [UW dissertation](https://digital.lib.washington.edu/researchworks/bitstreams/789cef8e-ae91-444f-8869-6e39d195a5cd/download)
- Serval (SOSP'19; best paper): automated verifiers for RISC-V, x86-32, LLVM, BPF; 18 new BPF JIT bugs — [UW project page](https://unsat.cs.washington.edu/projects/serval); [PDF](https://www.cs.columbia.edu/~rgu/publications/sosp19-nelson.pdf)
- Hyperkernel (SOSP'17): xv6-derived kernel, 50 trap handlers verified with Z3 at LLVM IR level in ~15 min — [NSF PAR](https://par.nsf.gov/servlets/purl/10049039)
- Jitk (OSDI'14; Wang, Lazar, Zeldovich, Chlipala, Tatlock): CompCert-based verified in-kernel BPF/INET-DIAG interpreter infrastructure — [USENIX](https://usenix.org/node/186145)

Hardware isolation
- MOAT (USENIX Security'24): two-layer isolation (Intel MPK + per-program address space with PCID) for unlimited BPF programs — [USENIX](https://www.usenix.org/conference/usenixsecurity24/presentation/lu-hongyi)
- HIVE (USENIX Security'24): AArch64 isolation using unprivileged load/store for BPF memory and pointer authentication for kernel objects — [USENIX](https://usenix.org/conference/usenixsecurity24/presentation/zhang-peihua)
- SafeBPF: isolates eBPF from the kernel, up to 4% macrobenchmark overhead — [arXiv 2409.07508](https://arxiv.org/pdf/2409.07508)

### Inferences
- Every proof-carrying design (BCF, VEP, TUM, Exoverifier) keeps a small in-kernel checker and pushes search to userspace — the same split eBPFOS uses at link time, but eBPFOS keeps the stock verifier as the checker; BCF is the only one with an upstream RFC.
- The verifier itself is a moving, bug-prone TCB (State Embedding 15 bugs, Veritas 13, Agni pre-5.13 unsoundness); a system that verifies an entire kernel through it inherits this TCB and its JIT (Jitterbug/Serval found 16-30+ JIT bugs).
- KFlex and Kops both keep verifier compatibility while extending expressiveness; Rex is the main counterpoint that abandons the verifier.

### Gaps
- Exoverifier: only described secondhand via the LPC 2026 page; no primary paper located.
- Public upstream RFC for "kinsn"/BPF-Ext (kernel instructions for BPF): lore search blocked (HTTP 403) and web search found nothing; only the Kops arXiv paper is public.
- KFlex mechanisms upstreamed (e.g., may_goto/cond_break, BPF exceptions, resilient spinlocks): LWN 6.9 confirms cond_break merged; attribution to KFlex authors not confirmed from a primary source.

## Q4. Proposals to write whole subsystems/policies in BPF; compiling kernel code itself into BPF

### Takeaway
Research has pushed BPF from hooks into policy-level replacement of page cache eviction (cache_ext), prefetching (FetchBPF), paging (PageFlex), transport (eTran), and GPU memory/scheduling (gpu_ext), each by adding new hooks and kfuncs and rewriting policies by hand. No paper found compiles existing kernel source into BPF components; the nearest relatives are the upstream inlinable-kfunc RFC (kernel C → BPF bytecode → verifier) and Kops (verifier-checked native operations).

### Cited Findings
- cache_ext (SOSP'25; Columbia/IBM): eBPF page cache eviction framework, eight policies, up to 70% higher throughput and 58% lower tail latency; artifact on modified Linux 6.6.8 — [project](https://5ujinkang.github.io/cache_ext/); [NSF PAR](https://par.nsf.gov/biblio/10647289-cache_ext-customizing-page-cache-ebpf); [LPC 2025](https://lpc.events/event/19/contributions/2165/)
- FetchBPF (ATC'24): eBPF prefetching policies with hooks on every page fault and a prefetch_policy hook; negligible overhead vs native implementation — [USENIX ATC'24](https://www.usenix.org/conference/atc24/presentation/cao)
- PageFlex (ATC'25; Google): delegates Linux paging policies to user space via eBPF, <1% slowdown when delegating existing policies (Leap prefetching, Hyperbolic caching) — [USENIX ATC'25](https://www.usenix.org/conference/atc25/presentation/yelam); [Google Research](https://research.google/pubs/pageflex-flexible-and-efficient-user-space-delegation-of-linux-paging-policies-with-ebpf/)
- eTran (NSDI'25): extensible kernel transport on eBPF (maps, BPF timer, XDP) with new hooks; TCP+DCTCP and Homa; up to 4.8x/1.8x throughput and 3.7x/7.5x lower latency vs kernel implementations — [USENIX NSDI'25](https://www.usenix.org/conference/nsdi25/presentation/chen-zhongjie)
- A 2025 workshop paper notes eTran, PageFlex and Syrup expose eBPF complexity to developers, so extensions can fail the verifier — [Brown PDF](https://cs.brown.edu/~malte/pub/papers/2025-ebpf-verifier-safe.pdf)
- gpu_ext (arXiv 2512.12615, Dec 2025; Zheng, Yu et al.): GPU driver/device as programmable OS subsystem; hooks in NVIDIA open UVM fault/prefetch paths on Linux 6.15; device-side eBPF with SIMT-aware verifier; up to 4.8x throughput, 2x lower tail latency — [arXiv](https://arxiv.org/abs/2512.12615v2)
- Upstream mm policy series (OOM, memcg, THP) — see Q2.
- Inlinable kfuncs RFC compiles `kernel/bpf/inlinable_kfuncs.c` (kernel C with kernel headers) into BPF and lets the verifier inline it — [patchwork](https://patchwork.kernel.org/project/netdevbpf/cover/20241107175040.1659341-1-eddyz87@gmail.com)
- Kops reports whole-program native replacement at 2.358x speed with larger TCB — [arXiv](https://arxiv.org/abs/2606.24213)

### Inferences
- Every subsystem effort above re-implements a policy inside a new hook surface; the mechanism (kernel code) stays native. eBPFOS's distinguishing claim is replacing the mechanism code itself, unchanged, as verified components.
- Upstream adoption favors narrow policy hooks with native fallback (sched_ext fallback, BPF OOM falling back to the kernel killer, THP returning -1 for default); eBPFOS components will be compared against this "BPF decides, native fallback" norm.

### Gaps
- No paper located that compiles kernel subsystem source into BPF (beyond the inlinable-kfunc RFC scope); absence from web search is weak evidence and lore/ACM DL full-text search was unavailable.
- Storage-stack-in-BPF works (e.g., XRP OSDI'22, BPF-oF) and older networking ones (Syrup SOSP'21, ghOSt SOSP'21, Electrode NSDI'23) were not re-fetched in this pass.
