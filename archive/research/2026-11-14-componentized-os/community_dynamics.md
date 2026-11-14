# Community and engineering dynamics around modular / componentized operating systems, 2022-2026

Collection date for all GitHub figures below: 2026-11-14 (~09:30 UTC), via the GitHub REST API (`repos/{owner}/{repo}` for stars/forks/last push; `contributors?anon=1` page count for contributor totals, which counts distinct commit identities on the default branch and therefore runs higher than "active developers"; `releases` for release dates). Each figure cites the repository URL it came from.

## 1. Linux kernel community: Rust for Linux, sched_ext, BPF-replaceable subsystems, live patching, LSF/MM/BPF and LPC tracks

### Takeaway
By late 2026 the mainline community has accepted two forms of "replaceable kernel parts": Rust as a permanent second language (experiment declared concluded at the December 2025 Maintainers Summit) and BPF struct_ops policy plug-ins, with sched_ext merged in 6.12 (Sept 2024) and grown into hierarchical cgroup sub-schedulers by 7.3 (Aug 2026); memory-management and page-cache BPF hooks (BPF OOM, cache_ext-style policies) are the active 2025-2026 frontier and are still in patch-review / summit-discussion stage. Live patching gained an in-tree toolchain (klp-build, Linux 6.19), and LPC 2026 runs dedicated sched_ext, Live Patching and Live Update microconferences, which are the natural venues for eBPFOS.

### Cited Findings

**Rust for Linux: status and policy**
- LWN (2025-12-13) reports a 2025 Maintainers Summit session, led by Miguel Ojeda, that concluded the Rust experiment was a success; Linus Torvalds said that after nearly five years it was time to end the experimental status; Greg Kroah-Hartman cited increased compiler-developer support. — [LWN: The state of the kernel Rust experiment](https://lwn.net/Articles/1050174/)
- Same session: Ojeda said the amount of Rust code is "exploding", growing about fivefold over the previous year. — [LWN](https://lwn.net/Articles/1050174/)
- Same session: Rust users named were the Nova NVIDIA GPU driver (pieces in mainline), the Android binder driver (merged for 6.18) and the ashmem module, shipping in Android 16 devices on the 6.12 kernel; Ojeda said "millions" of real devices run kernels with Rust code; Debian enabled Rust in kernel builds for "forky". — [LWN](https://lwn.net/Articles/1050174/)
- Same session: DRM maintainer Dave Airlie said DRM is "about a year away" from disallowing new C drivers and requiring Rust; Airlie also said core-kernel dependencies on Rust should wait another year or two; Kroah-Hartman said no CVE had yet been issued for Rust code. — [LWN](https://lwn.net/Articles/1050174/)
- Dissent recorded at the same session: Arnd Bergmann raised concerns about Rust on rarely used architectures (PowerPC, s390, big-endian); minimum Rust version was 1.78 with a proposal to move to 1.85 and track Debian stable. — [LWN](https://lwn.net/Articles/1050174/)
- Ojeda posted "[PATCH] rust: conclude the Rust experiment" on 2025-12-13, removing the "experiment" section from documentation. — [patchew](https://patchew.org/linux/20251213000042.23072-1-ojeda@kernel.org); [LKML reply](https://lkml.iu.edu/2512.1/06000.html)
- Rust GPU drivers through 2026: Tyr (Rust Arm Mali DRM driver, by Collabora) was submitted for Linux 6.18; Rust DRM pull for v7.0-rc1 in January 2026; Nova gained a "NovaCoreApi" for child drivers in the Linux 7.4 DRM Rust pull (October 2026). — [Phoronix: Tyr for 6.18](https://phoronix.com/news/Rust-DRM-Drivers-Linux-6.18-Tyr); [LKML: DRM Rust changes for v7.0-rc1](https://lkml.iu.edu/2601.3/02647.html); [Phoronix: Nova Linux 7.4](https://phoronix.com/news/NVIDIA-Nova-Linux-7.4-Changes); [Phoronix: Nova Linux 7.3](https://phoronix.com/news/NVIDIA-Nova-Rust-Linux-7.3)
- LSF/MM/BPF 2025 held a cross-track session "A process for handling Rust code in the core kernel". — [LWN LSFMM+BPF 2025 index](https://lwn.net/Articles/lsfmmbpf2025/)

**Rust for Linux: controversies 2024-2025**
- Sept 2024: Wedson Almeida Filho (Microsoft engineer) stepped down as a Rust for Linux maintainer, citing "nontechnical nonsense"; the trigger cited in coverage was a filesystem-bindings talk in which Ted Ts'o said "you're not going to force all of us to learn Rust"; Filho wrote "I truly believe the future of kernels is with memory-safe languages". — [The Register, 2024-09-02](https://www.theregister.com/2024/09/02/rust_for_linux_maintainer_steps_down/); [Neowin](https://www.neowin.net/news/rust-for-linux-team-suffers-blow-as-its-leader-steps-down-over-nontechnical-nonsense/)
- Jan-Feb 2025: Christoph Hellwig rejected Rust DMA-mapping bindings ("No Rust code in kernel/dma, please") and likened a mixed-language codebase to "cancer"; the patch actually lived under rust/kernel, not kernel/dma. — [The Register, 2025-02-05](https://www.theregister.com/2025/02/05/mixing_rust_and_c_linux/)
- 2025-02-20: Torvalds replied on the "Rust kernel policy" thread, stating that a maintainer controlling who may use the DMA code to block Rust users was the problem; LWN reported the conversation settled once Torvalds made clear the code would be accepted. — [LKML: Re: Rust kernel policy (Torvalds, 2025-02-20)](https://lkml.iu.edu/hypermail/linux/kernel/2502.2/08504.html); [Slashdot summary](https://tech.slashdot.org/story/25/02/22/0524210/); [LWN: Linus on Rust and the DMA layer](https://lwn.net/Articles/1011197)
- Hellwig subsequently stepped down from maintaining the DMA-mapping code (Marek Szyprowski took over) and relinquished two of six maintainer roles. — [LWN](https://lwn.net/Articles/1011819); [heise](https://heise.de/-10296521)
- 2025-02-13: Asahi Linux lead Hector Martin resigned from the project, citing burnout, demanding users and Torvalds's handling of Rust integration; he had earlier left his upstream Apple-ARM maintainer role after Torvalds criticized his conduct in the dispute. — [The Register, 2025-02-13](https://www.theregister.com/2025/02/13/ashai_linux_head_quits/)

**sched_ext merge politics and evolution**
- Torvalds intended to merge sched_ext for 6.11 ("I honestly see no reason to delay this any more"), but it slipped after technical issues raised on the list; Tejun Heo's initial sched_ext pull for v6.12 was merged in September 2024 (commit 88264981) and the 6.12-rc1 announcement listed "sched_ext also got merged". — [LWN: sched_ext merged](https://lwn.net/Articles/990750); [LKML pull thread, 2024-09](https://lists.openwall.net/linux-kernel/2024/09/13/45); [Phoronix](https://www.phoronix.com/news/sched_ext-Ahead-Of-Linux-6.12)
- heise reports Torvalds spoke clearly in favor of inclusion at the Maintainer Summit while several scheduler developers opposed it. — [heise: Linux 6.12](https://heise.de/-9949941)
- 2026: cgroup sub-scheduler groundwork landed via the sched_ext pull for v7.1 (April 2026; patchset v2/v3 Feb-Mar 2026); Phoronix reports sub-scheduler support "feature complete" in Linux 7.3 (August 2026), letting a root BPF scheduler hand a cgroup subtree to a nested sub-scheduler. — [LKML: sched_ext changes for v7.1](https://lkml.iu.edu/2604.1/08965.html); [LKML: sub-scheduler patchset v3](https://lkml.iu.edu/2603.0/07531.html); [Phoronix: Linux 7.3 sched_ext](https://phoronix.com/news/Linux-7.3-sched-ext)
- LPC 2026 sched_ext MC lists an open conflict: CONFIG_SCHED_PROXY_EXEC=y and CONFIG_SCHED_CLASS_EXT=y are currently mutually exclusive build options. — [LPC 2026 sched_ext session](https://lpc.events/event/20/sessions/258/); [CFP, June 2026](https://lkml.iu.edu/2606.0/00167.html)
- The scheduler tooling repo sched-ext/scx: 2,245 stars, 316 forks, ~128 contributors, releases v1.1.2 (2026-07-03), v1.1.3 (2026-08-19), v1.1.4 (2026-10-15) [GitHub API, 2026-11-14]. — [github.com/sched-ext/scx](https://github.com/sched-ext/scx)

**Attitudes toward making subsystems replaceable via BPF (2025-2026)**
- Roman Gushchin's "mm: BPF OOM" series adds a BPF struct_ops for OOM handling plus kfuncs such as bpf_oom_kill_process(); RFC April 2025, v1 (14 patches) Aug 2025, v2 (23 patches) Oct 2025, bpf-next v3 (17 patches) Jan 2026; the in-kernel OOM killer remains the fallback if BPF frees nothing; v3 replaced a bpf_psi struct_ops with a tracepoint at Tejun Heo's suggestion. Merge status after v3 was unconfirmed in this pass. — [LKML v1](https://lkml.iu.edu/2508.2/02424.html); [LKML v2](https://lkml.iu.edu/2510.3/11378.html); [LKML v3](https://lkml.iu.edu/2601.3/02830.html); [LWN](https://lwn.net/Articles/1056177/)
- LSF/MM/BPF 2026 (Zagreb, May 4-6 2026) memory-management track held "Controlling memory management with BPF", "Custom page-cache policies with BPF", "Swap tables, flash-friendly swap, swap_ops, and more", and "Policy groups for the kernel". — [LWN LSFMM+BPF 2026 index](https://lwn.net/Articles/lsfmmbpf2026/)
- LSF/MM/BPF 2026 BPF track titles: "BPF support in GCC 16 and beyond", "Representing the true signatures of kernel functions", "BPF in the agentic era" (Alexei Starovoitov), "BPF loop verification with scalar evolution", "Suspending and resuming BPF programs", "KASAN for JIT-compiled BPF code", "A helper library for BPF arenas", "Shielding running kernels against exploits with BPF", "Sending packets directly from BPF", "Securing BPF LSMs against tampering", "Even more formal verification for BPF", "BPF, continuous testing, and stable kernels", among others. — [LWN LSFMM+BPF 2026 index](https://lwn.net/Articles/lsfmmbpf2026/); [bpfconf 2026](https://bpfconf.ebpf.io/); [Bootlin: eBPF at LSFMMBPF 2026](https://bootlin.com/blog/ebpf-at-lsfmmbpf-2026/)
- LSF/MM/BPF 2025 BPF track titles included "In search of a stable BPF verifier", "Taking BPF programs beyond one-million instructions", "Indirect calls in BPF", "Code signing for BPF programs", "Formally verifying the BPF verifier", "A look at what's possible with BPF arenas"; MM track included "Memory persistence over kexec". — [LWN LSFMM+BPF 2025 index](https://lwn.net/Articles/lsfmmbpf2025/)
- Signed BPF programs (KP Singh) merged for 6.18 via the bpf-next pull in late September 2025; Blaise Boscaccy posted competing patches that were opposed by Starovoitov and left unmerged; a May 2026 "Signed BPF + IPE Policies" series and a June 2026 "Verify BPF signed loader at load time" series continue revising the scheme. — [netdev pull, 2025-09-28](https://lists.openwall.net/netdev/2025/09/28/70); [LWN](https://lwn.net/SubscriberLink/1042625/1f1af3e850d0b33b); [LSM list, May 2026](https://kernsec.org/pipermail/linux-security-module-archive/2026-May/057556.html); [LSM list, June 2026](https://kernsec.org/pipermail/linux-security-module-archive/2026-June/058016.html)
- cache_ext (struct_ops hooks in the page cache, ~200 lines touched) was presented in the LPC 2025 eBPF track. — [LPC 2025 contribution](https://lpc.events/event/19/contributions/2165/)
- Rex (safe-Rust kernel extensions without the eBPF verifier) was presented at LPC 2025 in Tokyo; Phoronix reported no decision on upstreaming. — [Phoronix via scour](https://scour.ing/p/https://www.phoronix.com/news/Linux-Kernel-Rust-Rex)

**Kernel live patching / live update**
- klp-build (Josh Poimboeuf; generates livepatch modules from a source .patch, informed by a decade of out-of-tree kpatch) was the headline of the objtool pull for v6.19 (tag objtool-core-2025-12-01); series ran v3 (64 patches, June 2025) and v4 (63 patches, Sept 2025); follow-up fixes and Joe Lawrence's 2026 work continue. — [LKML: objtool changes for v6.19](https://lkml.iu.edu/hypermail/linux/kernel/2512.0/00371.html); [patchew v4](https://patchew.org/linux/cover.1758067942.git.jpoimboe@kernel.org); [Phoronix via linux.org](https://www.linux.org/threads/phoronix-linux-6-19-merges-klp-build-as-new-livepatch-module-generation-solution.59522/latest)
- LPC 2026 Live Patching MC CFP (July 2026) proposed topics: test framework and the new klp-build toolchain; livepatch compatibility with kprobe, ftrace and BPF trampolines. — [LKML CFP](https://lkml.iu.edu/2607.0/01734.html)
- LPC 2026 also runs a separate Live Update MC (CFP May 2026); LSF/MM/BPF 2026 held "HugeTLB preservation over live update". — [LKML Live Update MC CFP](https://lkml.iu.edu/2605.3/06135.html); [LWN LSFMM+BPF 2026 index](https://lwn.net/Articles/lsfmmbpf2026/)

**LPC 2025 / 2026 tracks**
- LPC 2025: Tokyo, Dec 11-13 2025; sched_ext MC conveners Changwoo Min, Daniel Hodges, Joel Fernandes, Andrea Righi; talks included Righi's project status, Hodges on interoperability of BPF schedulers with existing scheduler code and other subsystems, Min on LAVD status/future, and running a Steam Deck scheduler on large servers. — [LPC 2025 program](https://lpc.events/event/19/program); [sched_ext MC CFP 2025](https://lkml.indiana.edu/hypermail/linux/kernel/2507.2/07660.html); [session timetable](https://indico.lpc.events/event/19/sessions/229/session-timetable.pdf)
- LPC 2026: Prague, Oct 5-7 2026; sched_ext MC (Andrea Righi, NVIDIA; Changwoo Min, Igalia) on Oct 7 with suggested topics including hierarchical cgroup sub-schedulers and tickless scheduling/CPU isolation; also Live Patching, Live Update, System Monitoring and Observability, and Scheduler and Real-Time MCs. — [LPC 2026 sched_ext session](https://lpc.events/event/20/sessions/258/); [LPC 2026 observability MC CFP](https://lkml.iu.edu/2606.3/04657.html); [LPC blog](https://lpc.events/blog/current/?p=1246)

### Inferences
- The mainline pattern for "replaceable" subsystems is narrow, policy-level struct_ops interfaces with an in-kernel fallback (sched_ext falls back to the fair class; BPF OOM falls back to the in-kernel OOM killer). A whole-kernel live-replacement proposal like eBPFOS will be read against that pattern; framing pieces as policy struct_ops with fallback matches what maintainers have accepted.
- sched_ext took two merge cycles and needed Torvalds's direct support over scheduler-maintainer objections; the Rust DMA fight also needed Torvalds to overrule a maintainer. Both suggest subsystem maintainers, more than the BPF maintainers, are the gatekeepers for replaceability in their area.
- The most receptive rooms for eBPFOS in 2026-2027: LSF/MM/BPF BPF track and MM track (BPF policy for MM is an explicit agenda item), LPC sched_ext MC, LPC Live Patching / Live Update MCs (klp-build plus "BPF trampoline compatibility" topics overlap directly with live-replaceable components).
- BPF signing and "Securing BPF LSMs against tampering" show the security side is active; a design that replaces large kernel parts with BPF will be asked how it composes with signed loaders.

### Gaps
- Whether the BPF OOM series merged after v3 (Jan 2026) remains unconfirmed; lore.kernel.org / bpf-next history should be checked.
- Whether the DRM "Rust for new drivers" direction became a written rule in 2026 remains unconfirmed; only Airlie's December 2025 statement is sourced.
- Linux Security Summit 2024-2026 BPF-LSM topics were outside this pass.
- Exact LWN coverage text of the 2026 MM-track BPF sessions (who proposed, maintainer reactions) was read only at title level.

## 2. Project communities: activity, releases, funding (Asterinas, Unikraft, Redox, Genode/Sculpt, seL4/Microkit, Theseus, Tock, Hermit, ArceOS/rCore, DragonOS)

### Takeaway
As of 2026-11-14, the most active componentized/Rust OS communities by release cadence are seL4 (three major kernel releases in 2026), Asterinas (three releases June-Oct 2026), Tock (2.3.0 in Oct 2026), Microkit, Genode/Sculpt (quarterly), and Unikraft (now backed by a $6M-seed company with named 2026 cloud customers). Redox has the largest star count (GitHub mirror) and runs on NLnet grants plus donations. Theseus has had no push since September 2024.

### Cited Findings

**GitHub snapshot (all figures as of 2026-11-14, GitHub API)**

| Project | Stars | Forks | Contributors (approx.) | Recent releases | Last push |
|---|---|---|---|---|---|
| [asterinas/asterinas](https://github.com/asterinas/asterinas) | 5,093 | 416 | ~122 | v0.18.0 2026-06-03; v0.18.1 2026-08-18; v0.19.0 2026-10-12 | 2026-11-13 |
| [unikraft/unikraft](https://github.com/unikraft/unikraft) | 3,932 | 1,532 | ~132 | 0.19.1 2025-07-17; 0.20.0 2025-09-12; 0.21.0 2026-05-20 | 2026-11-05 |
| [redox-os/redox](https://github.com/redox-os/redox) | 16,718 | 1,035 | n/a | (see below) | 2026-11-14 |
| [genodelabs/genode](https://github.com/genodelabs/genode) | 1,250 | 272 | ~78 | 25.11 2025-11-27; 26.02 2026-02-26; sculpt-26.04 2026-04-30 | 2026-05-20 |
| [seL4/seL4](https://github.com/seL4/seL4) | 5,875 | 827 | ~197 | 15.0.0 2026-03-31; 16.0.0 2026-07-22; 17.0.0 2026-10-30 | 2026-11-13 |
| [seL4/microkit](https://github.com/seL4/microkit) | 214 | 89 | ~35 | 2.3.0 2026-07-23; 2.3.1 2026-09-18; 2.4.0 2026-10-30 | 2026-11-02 |
| [theseus-os/Theseus](https://github.com/theseus-os/Theseus) | 3,225 | 188 | ~42 | none published | 2024-09-22 |
| [tock/tock](https://github.com/tock/tock) | 6,494 | 869 | ~294 | 2.2-rc1 2024-12-18; 2.2 2025-01-06; 2.3.0 2026-10-08 | 2026-11-14 |
| [hermit-os/kernel](https://github.com/hermit-os/kernel) | 1,513 | 139 | ~67 | v0.13.0 2026-02-25; v0.13.1 2026-03-11; v0.13.2 2026-03-13 | 2026-11-13 |
| [arceos-org/arceos](https://github.com/arceos-org/arceos) | 788 | 436 | ~41 | v0.2.0 2025-07-13 | 2026-06-01 |
| [rcore-os/rCore-Tutorial-v3](https://github.com/rcore-os/rCore-Tutorial-v3) | 2,146 | 557 | n/a | n/a | 2026-07-03 |
| [DragonOS-Community/DragonOS](https://github.com/DragonOS-Community/DragonOS) | 1,225 | 201 | ~84 | V0.2.0 2025-08-22; V0.3.0 2025-11-20; V0.4.0 2025-12-22 | 2026-11-12 |
| [Rust-for-Linux/linux](https://github.com/Rust-for-Linux/linux) | 4,427 | 500 | n/a | n/a | 2026-11-12 |
| Reference: [torvalds/linux](https://github.com/torvalds/linux) | 255,619 | 67,338 | n/a | n/a | 2026-11-13 |

**Asterinas**
- Launched publicly on 2024-10-22 by Zhongguancun Laboratory, Ant Group, Peking University and Southern University of Science and Technology as the "星绽" open-source system software stack. — [China Daily (Chinese), 2024-10-23](https://cn.chinadaily.com.cn/a/202410/23/WS67189514a310b59111d9f6e6.html)
- LWN (2025-06-19): sponsors named as Intel and Ant Group; CertiK collaborating on formal verification with Verus; most commits from PhD students at SUSTech, Peking University and Fudan; GitHub then listed 45 individual committers; 206 syscalls on x86 (up from 180 in January 2025); x86 and RISC-V; MPL licence since early 2024; near-term target a container host OS for the Chinese cloud market (Aliyun) with Intel TDX; no Linux kernel-module loading planned; at that time "no releases, release announcements, changelogs". — [LWN](https://lwn.net/SubscriberLink/1022920/5cc7ce0d6aea9fb9)
- USENIX ATC 2025 paper "Asterinas: A Linux ABI-Compatible, Rust-Based Framekernel OS with a Small and Sound TCB": 210+ Linux syscalls, TCB about 14% of the codebase. — [USENIX ATC'25](https://www.usenix.org/conference/atc25/presentation/peng-yuke); [arXiv 2506.03876](https://arxiv.org/abs/2506.03876v1)
- Project blog: "kernel memory safety mission accomplished" (2025-06-04); 0.16.0 (2025-08-04) added initial LoongArch support, nine new syscalls (memfd_create, pidfd_open, ...), UNIX-socket fd passing and SOCK_SEQPACKET. — [Asterinas blog 2025-06-04](https://asterinas.github.io/2025/06/04/kernel-memory-safety-mission-accomplished.html); [Announcing 0.16.0](https://asterinas.github.io/2025/08/04/announcing-asterinas-0.16.0.html)
- Secondary (mirror-sourced) claim that the current README states 230+ syscalls. — [gitlink mirror](https://cdn09022024.gitlink.org.cn/co63oc/asterinas/src/commit/3752689a541454882886e948d561006368d56fe3)
- Ant Group's GitHub org lists Asterinas among its projects. — [github.com/antgroup](https://github.com/antgroup)

**Unikraft**
- Unikraft GmbH announced a $6M seed round (2025-10-09) led by Heavybit with Vercel Ventures, Mango Capital, Firestreak, Fly VC and First Momentum; Heavybit joins the board, Fly VC as observer. — [BusinessWire, 2025-10-09](https://www.businesswire.com/news/home/20251009046776/en/Unikraft-Launches-With-$6M-to-Drive-Dramatic-New-Efficiencies-in-Scale-and-Cost-for-Cloud-Computing-in-the-AI-Era); [Unikraft blog](https://unikraft.com/blog/we-raised-6m-to-build-the-future-of-ai-cloud-infra.md)
- Earlier pre-seed from Fly Ventures, First Momentum, Mango Capital and angels. — [unikraft.cloud/about](https://unikraft.cloud/about)
- Funding-total conflict: StartupIntros lists $12M total raised; most trackers list ~$6M. — [StartupIntros](https://startupintros.com/news/2025-10-13-unikraft-other-equity); [BusinessWire](https://www.businesswire.com/news/home/20251009046776/en)
- Open-source releases: v0.20.0 blog dated 2025-09-08 (new ukfs / full-stack VFS; vfscore to be deprecated in 0.22.0); v0.21.0 blog dated 2026-04-20 (GitHub release object dated 2026-05-20). — [v0.20.0 blog](https://unikraft.org/blog/2025-09-08-unikraft-releases-v0.20.0); [v0.21.0 blog](https://unikraft.org/blog/2026-04-20-unikraft-releases-v0.21.0); [GitHub releases](https://github.com/unikraft/unikraft/releases)
- Unikraft Cloud 2026 customer stories: Netlify (Edge Functions on Unikraft microVMs, 2026-09-29), Altrina, Cuemby (density from ~100 to 10,000 customers per server), Browser Use, Tinyfish, Kernel; cloud releases 12 "Thebe" (2026-08-04) and 13 "Adrastea" (2026-09-02). — [Unikraft customer stories](https://unikraft.com/customer-stories); [Unikraft releases](https://unikraft.com/docs/releases)

**Redox OS**
- 0.9.0 released 2024-09-09 (COSMIC Files/Editor/Terminal apps, memory-management and performance work); 1.0 awaits API stabilization. — [Notebookcheck](https://www.notebookcheck.net/linux-and-bsd-alternative-redox-os-reaches-version-0-9-0-with-cosmic-desktop-applications-and-multiple-optimizations.886844.0.html); [HostZealot](https://hostzealot.com/blog/news/redox-os-090-an-os-based-on-rust-and-microkernel-architecture-has-been-released)
- NLnet / NGI Zero funding: Unix-style signals work (Feb 2025 report); "Capability-based RedoxOS" and "RedoxOS ringbuffer" projects (NGI0 Commons, start 2025-06); "Redox virtualised microservices" (2026, co-funded by Swiss SERI; WebProNews puts it at €50,000). — [This Month in Redox, Feb 2025](https://redox-os.org/news/this-month-250228); [NLnet: Capability-based RedoxOS](https://nlnet.nl/project/Capability-based-RedoxOS/); [NLnet: RedoxOS ringbuffer](https://nlnet.nl/project/RedoxOS-ringbuffer/); [NLnet: Redox virtualised microservices](https://nlnet.nl/project/Redox-virtualised-microservices/); [WebProNews](https://www.webpronews.com/rust-powered-redox-os-advances-with-gtk-support-virtualization-grant-and-gamepad-compatibility/)
- December 2025 (10th anniversary) update: $17,000 in community donations and $20,000 from Jeremy Soller; os-test conformance work partly NLnet-funded. — [This Month in Redox, Dec 2025 (reader mirror)](https://hn.jakechampion.name/reader/https://www.redox-os.org/news/this-month-251231)
- June 2026: GTK3 backend for Orbital, fractional scaling, USB gamepads. — [Phoronix, June 2026](https://phoronix.com/news/Redox-OS-June-2026)

**Genode / Sculpt**
- GitHub release objects: Genode 25.11 (2025-11-27), 26.02 (2026-02-26), Sculpt 26.04 (2026-04-30); tags include sculpt-25.10 and sculpt-25.10.1. — [genodelabs/genode releases](https://github.com/genodelabs/genode/releases)

**seL4 Foundation, Microkit, LionsOS**
- seL4 Summit 2025: Prague, Sept 3-5 2025; keynotes John Hatcliff and Sebastian Jester; sponsors included Collins Aerospace, UNSW, Riverside Research. — [seL4 Summit 2025](https://sel4.systems/Summit/2025/); [program](https://www.sel4.systems/Summit/2025/program.html)
- 2025 foundation update: transition to an independent structure, new statutes by November 2025, existing members moved over end-2025/early-2026, new sign-ups from December 2025; new members in 2025 included the Trusted Computing Center of Excellence and Gapfruit. — [Foundation update slides 2025](https://sel4.systems/Summit/2025/slides/foundation-update.pdf); [seL4 news 2025](https://sel4.systems/news/2025)
- Microkit: jointly designed by Trustworthy Systems and Breakaway, now a seL4 Foundation project; LionsOS builds on Microkit; LionsOS firewall proof-of-concept announced November 2025. — [Trustworthy Systems: Microkit](https://trustworthy.systems/projects/microkit); [LionsOS](https://trustworthy.systems/projects/LionsOS/); [TS news](https://www.trustworthy.systems/news)
- seL4 kernel majors 15.0.0, 16.0.0, 17.0.0 all in 2026 (see table). — [seL4 releases](https://github.com/seL4/seL4/releases)

**Theseus**
- Last push 2024-09-22, no published releases [GitHub API 2026-11-14]. — [theseus-os/Theseus](https://github.com/theseus-os/Theseus)

**Tock**
- Releases 2.2 (2025-01-06) and 2.3.0 (2026-10-08) [GitHub API]. — [tock/tock releases](https://github.com/tock/tock/releases)
- SOSP 2025 "TickTock" formally verified process isolation in the Tock kernel. — [TickTock paper (UCSD)](https://cseweb.ucsd.edu/~dstefan/pubs/rindisbacher:2025:ticktock.pdf)
- TockWorld 7 (June 2024) OpenTitan working-group slides. — [TockWorld 7 slides](https://world.tockos.org/tockworld7/slides/wg-opentitan.pdf)

**Hermit**
- v0.13.0-0.13.2 released Feb-Mar 2026; pushes continue to Nov 2026 [GitHub API]. — [hermit-os/kernel](https://github.com/hermit-os/kernel)

**ArceOS / rCore / StarryOS / DragonOS (Chinese component-OS lineage)**
- ArceOS: experimental modular OS/unikernel in Rust, "inspired a lot by Unikraft"; StarryOS is a monolithic kernel built on ArceOS used to run OS-competition test cases; tgoskits bundles ArceOS, StarryOS, Axvisor and 60+ component repositories. — [gitlink: arceos-org/arceos](https://www.gitlink.org.cn/arceos-org/arceos); [gitlink: oscomp/starry-next](https://www.gitlink.org.cn/oscomp/starry-next); [cnb.cool: LearningOS/tgoskits](https://cnb.cool/LearningOS/tgoskits)
- arceos-org/arceos fork/star ratio 436/788 and rCore-Tutorial-v3 557/2,146 [GitHub API 2026-11-14]. — [arceos-org/arceos](https://github.com/arceos-org/arceos); [rCore-Tutorial-v3](https://github.com/rcore-os/rCore-Tutorial-v3)

### Inferences
- Asterinas is the fastest-growing Linux-ABI-compatible component kernel: committers rose from 45 (LWN, June 2025) to ~122 contributor identities (GitHub API, Nov 2026; methods differ, so the growth figure is approximate), and it moved from zero releases (June 2025) to a regular cadence (0.16 Aug 2025 → 0.19 Oct 2026). Its backers (Ant, Intel, PKU, SUSTech, Zhongguancun Lab) and its Aliyun container-host target make it the closest peer community for eBPFOS in China.
- seL4 and Microkit are in an unusually high-release phase in 2026 (three kernel majors), consistent with the Foundation's restructuring and growing member base.
- Unikraft is the only project here with a venture-funded company and public named production customers in 2026; its community is now company-led.
- High fork/star ratios for ArceOS and rCore reflect teaching/competition use (forks per student team) more than independent development.
- Theseus is effectively dormant as of Nov 2026.

### Gaps
- Redox's primary development host (GitLab) contributor counts were outside this pass; the GitHub star count is for the mirror/top-level repo.
- Genode Labs funding sources and Sculpt user numbers were outside this pass.
- Asterinas sponsor amounts and governance (foundation vs. company) are unpublished in the sources found.
- Official seL4 Foundation member roster (current count) was read only via news summaries.
- Tock production deployments (e.g., OpenTitan/Ti50) are unconfirmed in this pass.

## 3. Venues: research papers (2022-2026), workshops, and Chinese community efforts

### Takeaway
Extensible/componentized-kernel work is now a regular presence at top systems venues: OSDI'22 best paper XRP (eBPF in the NVMe path), ASPLOS'23 Plugsched (whole-scheduler live update), EuroSys'24 Enoki, SOSP'24 KFlex, ATC'25 Asterinas and Rex, SOSP'25 cache_ext, Atmosphere and TickTock, OSDI'26 PeeR (sched_ext integration). Dedicated workshops are the SIGCOMM eBPF and Kernel Extensions workshop (3rd edition 2025) and KISV at SOSP (2023, 2025). The eBPF Foundation funds academic work ($250K in 2024, $100K in 2025, $100K in 2026). Chinese efforts cluster around Asterinas (Ant/PKU/SUSTech/Zhongguancun Lab), OpenAnolis plugsched (Alibaba), openEuler sched_ext backports (Huawei-led distro), and Tsinghua's rCore/ArceOS/StarryOS teaching-and-competition lineage.

### Cited Findings

**Top-venue papers**
- OSDI'22: "XRP: In-Kernel Storage Functions with eBPF" (Columbia, Google, Utah), Jay Lepreau Best Paper; eBPF hook in the NVMe driver, B-tree lookup throughput up to 2.5x vs. syscalls. — [USENIX OSDI'22](https://www.usenix.org/conference/osdi22/presentation/zhong); [Columbia page](https://www.cs.columbia.edu/~junfeng/papers/xrp/)
- ASPLOS'23: "Efficient Scheduler Live Update for Linux Kernel with Modularization" (Plugsched; Teng Ma et al., Alibaba and SJTU): extracts the whole scheduler into a module via a boundary analyzer, live-replaces it with state rebuild, downtime under tens of ms; Alibaba says plugsched plug-ins are deployed at Ant Group, Alibaba Cloud and a large domestic internet company. — [AMiner](https://aminer.cn/pub/6425265690e50fcafdfecfb4/efficient-scheduler-live-update-for-linux-kernel-with-modularization); [aliyun/plugsched README](https://github.com/aliyun/plugsched/blob/master/README.md); [Alibaba Cloud blog](https://www.alibabacloud.com/blog/openanolis-white-paper-scheduler-hot-upgrade-sdk-in-agile-development-scenarios_600236)
- EuroSys'24: "Enoki: High Velocity Linux Kernel Scheduler Development" (UW/Duke): schedulers in safe Rust, live upgrade of policies, within 1% of CFS on average. — [Enoki PDF](https://foci.uw.edu/papers/eurosys24-enoki.pdf); [GitHub](https://github.com/smiller123/enoki)
- SOSP'24: "Fast, Flexible, and Practical Kernel Extensions" (KFlex; EPFL/Berkeley): splits kernel-interface compliance (static verification) from extension correctness (runtime checks); backward compatible with eBPF; several mechanisms upstreamed; presented at LPC 2024. — [KFlex PDF](https://rishabh246.github.io/files/kflex.pdf); [rs3lab KFlex](https://rs3lab.github.io/KFlex); [LPC 2024](https://lpc.events/event/18/contributions/1943/)
- USENIX ATC'25: Asterinas framekernel (above) and "Rex: Closing the language-verifier gap with safe and usable kernel extensions" (UIUC, Virginia Tech, IBM): safe-Rust extensions replacing verifier checks with a trusted kernel crate plus small runtime. — [USENIX ATC'25 Rex](https://www.usenix.org/conference/atc25/presentation/jia); [IBM Research](https://research.ibm.com/publications/rex-closing-the-language-verifier-gap-with-safe-and-usable-kernel-extensions)
- SOSP'25: "cache_ext: Customizing the Page Cache with eBPF" (Columbia, IBM Research), eight policies, up to 70% gains, per-cgroup policies via struct_ops; "Atmosphere: Practical Verified Kernels with Rust and Verus"; "TickTock" (verified Tock isolation). — [NSF PAR: cache_ext](https://par.nsf.gov/biblio/10647289-cache_ext-customizing-page-cache-ebpf); [Atmosphere PDF](https://mars-research.github.io/doc/2025-sosp-atmo.pdf); [TickTock PDF](https://cseweb.ucsd.edu/~dstefan/pubs/rindisbacher:2025:ticktock.pdf)
- OSDI'26: "PeeR: First-Class Scheduling for Latency-Critical eBPF Applications" — makes eBPF programs preemptable/schedulable with a two-level model integrating with sched_ext, on Linux 6.16. — [USENIX OSDI'26](https://www.usenix.org/conference/osdi26/presentation/carin)

**Workshops and community venues**
- eBPF and Kernel Extensions workshop at SIGCOMM: 1st 2023 (NYC), 2nd 2024, 3rd 2025 (Coimbra); 2025 papers included uXDP (XDP in userspace, up to 3.3x), ChainIO (io_uring + AF_XDP chaining), bpfCP (checkpointing via eBPF), automatic synthesis of verifier abstract operators; 6-page papers, double-blind, ACM DL. — [SIGCOMM 2025 eBPF workshop](https://conferences.sigcomm.org/sigcomm/2025/workshop/ebpf/); [2024 edition](https://conferences.sigcomm.org/sigcomm/2024/workshop/ebpf/); [2023 edition](https://conferences.sigcomm.org/sigcomm/2023/workshop-ebpf.html); [pchaigno blog, 2025-09-17](https://pchaigno.github.io/ebpf/2025/09/17/third-ebpf-workshop.html)
- KISV (Kernel Isolation, Safety and Verification): 1st edition 2023; 2025 edition 2025-10-13 alongside SOSP (Seoul), organizers Anton Burtsev and Pierre Olivier, keynote Gernot Heiser "Why change the kernel when you have seL4?". — [KISV archive](https://kisv-workshop.github.io/archive); [KISV 2025 program](https://kisv-workshop.github.io/program)
- bpfconf (the BPF track of LSF/MM/BPF), Linux Plumbers sched_ext/Live Patching/Live Update MCs: see section 1. — [bpfconf 2026](https://bpfconf.ebpf.io/); [bpfconf 2025](https://bpfconf.ebpf.io/bpfconf2025/bpfconf2025)
- eBPF Foundation academic grants: $250K to five projects (2024); $100K split between University of Michigan and UC Riverside (2025; verifier safety, datacenter power efficiency; 27 proposals); $100K to Virginia Tech and UBC (reported Sept 2026; 29 proposals from 23 universities); 2026 call ran June 15-July 15 2026, up to $50K each. — [SD Times (2024)](https://sdtimes.com/ebpf-foundation-announces-250000-in-grant-awards-for-five-ebpf-academic-research-projects); [TFiR (2025)](https://tfir.io/ebpf-foundation-grants-100k-to-boost-safety-and-energy-efficiency-research/); [IT Brief UK (2026)](https://itbrief.co.uk/story/ebpf-foundation-backs-us-academic-research-projects)
- Alpha-Omega (Linux Foundation) published "Driving eBPF performance and stability: updates from the LSFMMBPF 2026 eBPF track", indicating its involvement in eBPF upstream work. — [alpha-omega.dev](https://alpha-omega.dev/blog/driving-ebpf-performance-and-stability-updates-from-the-lsfmmbpf-2026-ebpf-track/)

**Chinese community efforts**
- Asterinas (星绽): see section 2. — [China Daily](https://cn.chinadaily.com.cn/a/202410/23/WS67189514a310b59111d9f6e6.html)
- OpenAnolis plugsched SDK maintained on Gitee as the scheduler hot-upgrade SDK. — [gitee.com/anolis/plugsched](https://gitee.com/anolis/plugsched)
- openEuler kernel OLK-6.6 branch carries sched_ext backports from mainline v6.12-rc1 (scx_simple, scx_qmap examples) and v6.15-rc1 compatibility helpers. — [openEuler kernel on GitCode](https://gitcode.com/openeuler/kernel/tree/OLK-6.6/tools/sched_ext/include); [openEuler kernel mailing list](https://mailweb.openeuler.org/archives/list/kernel@openeuler.org/message/BRW7KYQYIZ4GLMK273XH2NHG5VCIMCTD)
- Tsinghua lineage: rCore described as a Rust version of THU uCore OS Plus; ArceOS/StarryOS used for OS competition test cases. — [gitee rcore-os/rCore](https://gitee.com/rcore-os/rCore); [gitlink starry-next](https://www.gitlink.org.cn/oscomp/starry-next)

### Inferences
- The academic thread most aligned with eBPFOS (safe extension + live replacement of whole subsystems) runs Plugsched (ASPLOS'23) → Enoki (EuroSys'24) → KFlex (SOSP'24) → Rex (ATC'25) → cache_ext (SOSP'25) → PeeR (OSDI'26). Most of these teams also present at LPC, so the academic and kernel communities overlap more here than in most OS areas.
- For a paper, the strongest targets are OSDI/SOSP/ATC/EuroSys; for early community feedback, the SIGCOMM eBPF workshop and KISV; for upstream engagement, LSF/MM/BPF and LPC.
- In China, the natural partners are Ant/Alibaba (plugsched deployments, Asterinas sponsorship), openEuler kernel maintainers (who already carry sched_ext backports), and the Tsinghua/PKU teaching-OS communities.

### Gaps
- HotOS 2025 and HotOS 2023 programs were not retrieved directly; a HotOS'23 paper "Kernel extension verification is untenable" was seen only in a reference list.
- EuroSys 2025/2026 and ASPLOS 2024-2026 programs were not swept for componentized-kernel papers.
- PLOS workshop 2023-2025, eBPF Summit 2024-2025 and Linux Security Summit programs were outside this pass.
- openEuler/OpenAnolis SIG-level activity (meeting cadence, SIG names for BPF/scheduling) unverified.

## 4. Industry adoption signals (Meta, Google, Microsoft, Huawei, Alibaba/Ant, others)

### Takeaway
BPF-based kernel customization has real production deployments: Meta runs sched_ext schedulers (scx_layered across its Reality Labs GPU fleet with ~4% accelerator capacity saved; scx_lavd on servers), Valve/Igalia ship scx_lavd for Steam Deck, and sched_ext is packaged in CachyOS, Arch, Ubuntu, Fedora, Nix and openSUSE. Google ships Rust kernel code to millions of Android 16 devices. Microsoft's eBPF for Windows ships monthly releases in 2026 though production-signing status remains unclear. Alibaba/Ant deploy plugsched live scheduler replacement and back Asterinas; Huawei's openEuler carries sched_ext backports.

### Cited Findings
- Meta (LPC 2025, Patrick Lu and Valentin Andrei): scx_layered deployed to the entire Reality Labs GPU fleet of tens of thousands of GPUs, saving about 4% of accelerator capacity; NUMA placement issues fixed with new balancing strategies. — [LPC 2025 contribution](https://lpc.events/event/19/contributions/2039/); [slides](https://lpc.events/event/19/contributions/2039/attachments/1872/4016/%5BLPC%5D%20Accelerating_AI_Training_With_Sched_Ext.pdf)
- Meta engineers at SCALE 22x described scx_layered as widely deployed at Meta. — [SCALE 22x slides](https://socallinuxexpo.org/sites/default/files/presentations/SCALE%2022x%20-%20Writing%20Production%20Ready%20Schedulers%20using%20Sched%20Ext.pdf)
- Meta deploying scx_lavd (designed for Valve's Steam Deck) across parts of its production server fleet (Dec 2025 coverage). — [TechRadar](https://www.techradar.com/pro/thats-a-crossover-we-never-saw-coming-facebook-borrows-the-linux-scheduler-from-the-steam-deck-to-help-run-its-data-centers); [Slashdot, 2025-12-23](https://linux.slashdot.org/story/25/12/23/227227/meta-is-using-the-linux-scheduler-designed-for-valves-steam-deck-on-its-servers)
- sched_ext packaged in CachyOS, Arch, Ubuntu, Fedora, Nix and openSUSE; scx_lavd focuses on interactivity/frame rates; CachyOS adopted sched_ext in late 2023 and ships SCX Manager. — [LWN](https://lwn.net/SubscriberLink/991205/deed0c808397b420); [CachyOS LPC 2024](https://lpc.events/event/18/contributions/1873/); [CachyOS wiki](https://wiki.cachyos.org/ja/configuration/sched-ext/)
- Igalia developed scx_lavd under contract with Valve; also used by CachyOS Handheld Edition and Bazzite (secondary source). — [Habr](https://habr.com/ru/post/980028)
- NVIDIA: Andrea Righi (NVIDIA) co-runs the LPC 2026 sched_ext MC; NVIDIA's Nova Rust GPU driver continues landing through Linux 7.4. — [LPC 2026 sched_ext session](https://lpc.events/event/20/sessions/258/); [Phoronix](https://phoronix.com/news/NVIDIA-Nova-Linux-7.4-Changes)
- Google/Android: Rust binder merged for 6.18; Rust ashmem ships in Android 16 on 6.12 kernels, "millions" of devices. — [LWN](https://lwn.net/Articles/1050174/)
- Microsoft eBPF for Windows: monthly releases v1.5.0 (2026-08-20), v1.6.0 (2026-09-18), v1.7.0 (2026-10-16); 3,590 stars, ~71 contributors [GitHub API 2026-11-14]. Project docs say official releases will "eventually be production signed" and that neither JIT nor interpreter works on HVCI-enabled production systems; a 2026 blog claim of production GA lacks a primary source. — [microsoft/ebpf-for-windows](https://github.com/microsoft/ebpf-for-windows); [ITPro Today (Nov 2024)](https://itprotoday.com/microsoft-windows/exploring-ebpf-for-windows-opportunities-and-limitations); [GitHub discussion #3285](https://github-redirect.dependabot.com/microsoft/ebpf-for-windows/discussions/3285); contradicted by [Internet Pros blog (Apr 2026, unverified)](https://internet-pros.com/blog/ebpf-programmable-kernel-observability-2026/)
- Alibaba/Ant: plugsched live scheduler replacement deployed at Ant Group, Alibaba Cloud and a large domestic internet enterprise; OpenAnolis co-location work on Koordinator. — [Alibaba Cloud blog](https://www.alibabacloud.com/blog/openanolis-white-paper-scheduler-hot-upgrade-sdk-in-agile-development-scenarios_600236); [Alibaba Cloud blog 600068](https://www.alibabacloud.com/blog/openanolis-co-location-technology-powers-the-cpu-utilization-on-koordinator_600068)
- Ant Group and Intel sponsor Asterinas, which targets an Aliyun container host OS with Intel TDX. — [LWN](https://lwn.net/SubscriberLink/1022920/5cc7ce0d6aea9fb9)
- Huawei-led openEuler kernel (OLK-6.6) carries sched_ext backports. — [GitCode openeuler/kernel](https://gitcode.com/openeuler/kernel/tree/OLK-6.6/tools/sched_ext/include)
- IBM Research co-authored cache_ext (SOSP'25) and Rex (ATC'25). — [NSF PAR cache_ext](https://par.nsf.gov/biblio/10647289-cache_ext-customizing-page-cache-ebpf); [IBM Research Rex](https://research.ibm.com/publications/rex-closing-the-language-verifier-gap-with-safe-and-usable-kernel-extensions)
- Collabora (Tyr Rust Mali driver). — [Collabora news](https://test.www.collabora.com/news-and-blog/news-and-events/introducing-tyr-a-new-rust-drm-driver.html)
- Unikraft Cloud customers in 2026 include Netlify, Cuemby, Browser Use, Tinyfish, Kernel, Altrina; Vercel Ventures invested. — [Unikraft customer stories](https://unikraft.com/customer-stories); [BusinessWire](https://www.businesswire.com/news/home/20251009046776/en)
- Defense/aerospace backing for seL4: Collins Aerospace and Riverside Research sponsored the 2025 seL4 Summit. — [seL4 Summit 2025](https://sel4.systems/Summit/2025/)

### Inferences
- The strongest adoption evidence for "BPF replaces a kernel subsystem's policy" is sched_ext at Meta and Valve; it is the reference case eBPFOS can point to when arguing that BPF-defined kernel components are production-viable.
- Meta (sched_ext production use), Igalia/Valve (scx_lavd), NVIDIA (sched_ext MC organizer) and IBM Research (cache_ext, Rex) are the companies already investing in BPF-replaceable kernel policy; they are the most likely industrial collaborators or reviewers. (Roman Gushchin's employer for the BPF OOM series was not checked in this pass.)
- In China, Alibaba/Ant already run whole-scheduler live replacement (plugsched) in production, which is the closest industrial precedent to eBPFOS's live-replaceable components.

### Gaps
- Google's own use of sched_ext or BPF scheduling in its fleet (beyond the earlier ghOSt work) was unverified in this pass.
- Huawei BPF-based kernel customization beyond openEuler sched_ext backports was unverified.
- Microsoft production use of eBPF for Windows (e.g., inside Azure) has only unverified secondary claims.
- Quantitative adoption figures (number of hosts running sched_ext at Meta overall) were unavailable beyond the Reality Labs GPU-fleet figure.
