# Component-Based and Modular Research Operating Systems, 2018-2026

Scope note for the report writer: facts below were gathered 2026-11-14. GitHub numbers come from the GitHub REST API on that date. Background systems before 2018 (K42 hot-swapping, OSKit, Fluke, PROTEOS/ASPLOS'13 live update) are listed only as background and were left unresearched (see Gaps in Q4).

## Q1. Theseus (OSDI'20) and follow-ups: cells, live evolution, state spill, current status

### Takeaway
Theseus is the closest prior art for "OS as many tiny runtime-linkable components that can be swapped live": cells are Rust crates compiled to relocatable ELF objects, linked at runtime into namespaces, with live evolution and fault recovery as headline goals; isolation rests entirely on Rust type/memory safety in one address space at one privilege level. The project's main repository has had no pushes since 2024-09-22; the last follow-up paper found is KISV'23.

### Cited Findings
- Paper: "Theseus: an Experiment in Operating System Structure and State Management", OSDI 2020, Kevin Boos (Rice), Namitha Liyanage (Yale), Ramla Ijaz (Rice), Lin Zhong (Yale). Abstract: OS built from "many tiny components with clearly-defined, runtime-persistent bounds" that interact without holding state for each other, plus "intralingual design" so the compiler enforces OS invariants; this structure enables live evolution and fault recovery for core OS components "in ways beyond that of existing works". — [USENIX OSDI'20 page](https://www.usenix.org/conference/osdi20/presentation/boos)
- The OSDI paper makes no claims about efficiency or security (per a summary of the paper). — [search summary of OSDI'20 paper / par.nsf.gov copy](https://par.nsf.gov//servlets/purl/10250904)
- State spill is defined as a lasting change to one entity's state caused by handling an interaction with another; the authors call it the root cause of entanglement, overlooked by prior decoupling strategies. — [Theseus PLOS 2017 paper](https://www.theseus-os.com/kevinaboos/docs/theseus_plos2017.pdf); [Brown SysRead talk page](https://systems.cs.brown.edu/sysread/2020-12-04%20Kevin%20Boos/index.html)
- Cell definition: a cell maps one-to-one to a Rust crate, compiled to a single relocatable ELF `.o`; at runtime a cell is a `LoadedCrate` owning memory regions of its sections (`LoadedSection` for `.text`, `.rodata`, `.data/.bss`), each tracking incoming and outgoing dependencies. — [Theseus book: design](https://theseus-os.com/Theseus/book/design/design.html)
- Linking: cells are dynamically loaded and linked into a `CrateNamespace` holding public symbols; dependencies are tracked per section from ELF `.rela.*` relocation entries (finer than Cargo.toml crate-level dependencies), which is what enables live evolution. — [Theseus book: design](https://theseus-os.com/Theseus/book/design/design.html)
- Namespaces can "efficiently realize multiple distinct OS personalities to serve different applications with disparate needs"; executables load into an `_executable` namespace folder by default. — [Theseus book (print)](https://www.theseus-os.com/Theseus/book/print.html)
- Fault recovery: "cell motility" — cells "can be replaced independently after failing or dying"; tasks can catch stack unwinding after a panic or exception. — [Theseus book (print)](https://www.theseus-os.com/Theseus/book/print.html)
- Safety model: all code (kernel, services, drivers, applications) runs in one address space at one privilege level with no syscalls/IPC/mode switches; protection comes from compiler-enforced type and memory safety, so "everything must be written in a safe language like Rust". Kernel crates may use `unsafe` when necessary, applications may not. — [Theseus book: design](https://theseus-os.com/Theseus/book/design/design.html); [Theseus book (print)](https://www.theseus-os.com/Theseus/book/print.html)
- Compatibility: Theseus "does not follow the classic POSIX/Unix-like 'process' abstraction"; C support is "experimental"; applications may currently depend on any kernel crate ("a temporary design choice"). — [Theseus book (print)](https://www.theseus-os.com/Theseus/book/print.html)
- A stated trade-off: supporting legacy file-system standards means accepting state spill there. — [Brown SysRead talk page](https://systems.cs.brown.edu/sysread/2020-12-04%20Kevin%20Boos/index.html)
- Follow-up: "Leveraging Rust for Lightweight OS Correctness", Ramla Ijaz, Kevin Boos, Lin Zhong, KISV'23 (Koblenz, Oct 2023): hybrid of compiler-enforced checks plus some formal verification on Theseus (memory subsystem), low effort, negligible overhead. — [search result pointing to par.nsf.gov](https://par.nsf.gov/servlets/purl/10553560)
- Status (GitHub API, 2026-11-14): theseus-os/Theseus not archived; `pushed_at` 2024-09-22; 3,225 stars; 188 forks; 69 open issues; created 2017-07-21. — [GitHub API](https://api.github.com/repos/theseus-os/Theseus)

### Inferences
- `pushed_at` reflects the last push to any branch, so two years without pushes indicates the public project is dormant, even though it is formally unarchived and still well-starred.
- Theseus's component unit (relocatable object + relocation-derived dependency graph + runtime linker into namespaces) is structurally the nearest match to eBPFOS's link-time component model; the differences are that Theseus requires a from-scratch Rust OS, trusts the Rust compiler (and kernel `unsafe`) as the safety basis, and publishes no Linux ABI.
- The "multiple OS personalities per application" namespace feature is the closest published analog to per-scope component versions; the book documents no per-process version selection mechanism with shared memory.

### Gaps
- Exact live-swap procedure (`swap_crates`), state-transfer rules, and quantitative evaluation (swap latency, fault-recovery success rates) were left unextracted from the OSDI PDF; the book pages fetched do not describe them.
- Whether any 2024-2026 Theseus paper exists: none found.

## Q2. Asterinas and the framekernel: Linux ABI compatibility, community, 2025-2026 milestones

### Takeaway
Asterinas (USENIX ATC'25) is the most active componentized-Rust OS in 2026: a "framekernel" where all `unsafe` lives in one privileged framework crate (OSTD) and the rest of the kernel is safe Rust in the same address space, with a Linux ABI (210+ syscalls at publication), four architectures, a NixOS-based distro, self-hosting, and >100 contributors. It provides language-based intra-kernel privilege separation; its published material describes no live component replacement.

### Cited Findings
- Paper: "Asterinas: A Linux ABI-Compatible, Rust-Based Framekernel OS with a Small and Sound TCB", USENIX ATC'25, pp. 307-323; authors from SUSTech, Ant Group, Peking University/Zhongguancun Lab (Yuke Peng, Hongliang Tian, ..., Yinqian Zhang). — [USENIX ATC'25 page](https://www.usenix.org/conference/atc25/presentation/peng-yuke); [arXiv 2506.03876](https://arxiv.org/abs/2506.03876v1)
- Framekernel: uses Rust to achieve intra-kernel privilege separation with a minimal, sound TCB; OSTD is a framework for safe-Rust OS development; Asterinas is implemented entirely in safe Rust on top of OSTD; memory-safety TCB about 14.0% of the codebase; >210 Linux syscalls; performance on par with Linux. — [USENIX ATC'25 page](https://www.usenix.org/conference/atc25/presentation/peng-yuke)
- Benchmark scores reported in the paper (normalized to Linux, higher is better): overall 1.08; Nginx 1.17, Redis 1.31, SQLite 0.85. — [Asterinas ATC'25 PDF](https://zhou-diyu.github.io/files/asterinas-atc25.pdf)
- All `unsafe` Rust in Asterinas is confined to `ostd`; OSDK (`cargo-osdk`) builds/runs/tests kernels; `#[ktest]` runs unit tests in kernel mode; MPL-2.0. — [Asterinas homepage](https://asterinas.github.io/)
- GitHub (2026-11-14): 5,093 stars, 416 forks, 425 open issues, last push 2026-11-13, created 2022-05-17, MPL-2.0; description "aims to be a production-grade Linux alternative—memory safe, high-performance, and more." — [GitHub API](https://api.github.com/repos/asterinas/asterinas)
- Releases: v0.17.0 (2025-12-17), v0.17.1 (2026-03-12), v0.17.2 (2026-05-09), v0.18.0 (2026-06-03), v0.18.1 (2026-08-18), v0.19.0 (2026-10-12). — [GitHub releases API](https://api.github.com/repos/asterinas/asterinas/releases?per_page=8)
- Blog timeline: "Asterinas in 2024" (2025-01-20); "Towards Practical Formal Verification for a General-Purpose OS in Rust" with CertiK (2025-02-13); "Kernel Memory Safety: Mission Accomplished" (2025-06-04); 0.16.0 (2025-08-04); 0.17.0 (2025-12-19); 0.18.0 (2026-06-04); 0.19.0 (2026-10-13). — [Asterinas blog index](https://asterinas.github.io/blog.html)
- 0.17.0 (Dec 2025): first distribution, Asterinas NixOS (Asterinas kernel + NixOS userspace, XFCE, Podman, systemd, ISO installer); input subsystem, initial namespaces and cgroups, inotify, ConfigFS, `sctrace` syscall-compatibility tracer; RISC-V SMP and SiFive HiFive Unleashed boot; TDX attestation; formal RFC process; 27 contributors in that release. Notes CortenMM (SOSP'25 Best Paper), RusyFuzz (ICSE'26), MlsDisk (FAST'26). — [0.17.0 announcement](https://asterinas.github.io/2025/12/19/announcing-asterinas-0.17.0.html)
- 0.19.0 (Oct 2026): DRM subsystem (Xorg modesetting, 3D games), AArch64 as fourth architecture (Tier 2; others x86-64, RISC-V, LoongArch), VM-container guest-kernel work (overlayfs rewrite, mount propagation, new mount API, virtio-fs in CI with xfstests, PVH boot, faster TDX boot), Intel VMX hypervisor foundations in OSTD (minimal hypervisor in ~100 lines of safe Rust), `aster-device` device model, self-hosting (Asterinas builds and boots Asterinas), >100 contributors overall, 55 in this release (31 first-time), >250,000 lines (~200,000 Rust); virtualization `unsafe` confined to one ~2,000-line module; target use cases Kata Containers and Confidential Containers; KVM-compatible `/dev/kvm` is a future goal. — [0.19.0 announcement](https://asterinas.github.io/2026/10/13/announcing-asterinas-0.19.0.html)
- Verification: Asterinas OSTD has a Verus-verified version (`vostd`); CortenMM ("Efficient Memory Management with Strong Correctness Guarantees") won SOSP'25 Best Paper and is listed as Verus-based. — [Verus publications and projects](https://verus-lang.github.io/verus/publications-and-projects); [0.17.0 announcement](https://asterinas.github.io/2025/12/19/announcing-asterinas-0.17.0.html)
- The project blog states it is not yet production-ready and that multi-core scalability is being improved (2025). — [Kernel memory safety: mission accomplished](https://asterinas.github.io/2025/06/04/kernel-memory-safety-mission-accomplished.html)

### Inferences
- Framekernel = monolithic-kernel performance (single address space, direct calls, shared memory) with a language-enforced boundary between a small `unsafe` core and safe services. That is the same "no runtime mediation" stance eBPFOS takes, with the safety basis being the Rust compiler plus a (partially Verus-verified) OSTD, versus eBPFOS's eBPF verifier at link time.
- Asterinas reimplements Linux; eBPFOS compiles Linux. Asterinas's syscall coverage and xfstests progress are the comparable compatibility metric; eBPFOS inherits Linux semantics by construction.
- Community size (>100 contributors, ~5k stars, roughly two releases a year plus point releases) puts Asterinas well ahead of Theseus, RedLeaf, Twizzler in 2026 activity.

### Gaps
- Exact syscall count in 0.17-0.19 releases (the announcements give no total).
- Any Asterinas support for runtime replacement of kernel services or per-process service versions: none documented in the sources read.

## Q3. Other componentized/modular OS prototypes 2018-2026: what each guarantees, how components are defined/linked, status, key papers

### Takeaway
The 2018-2026 field splits into (a) Rust language-isolated single-address-space kernels (RedLeaf, Theseus, Asterinas, Hermit, Tock capsules), (b) hardware-isolated component systems on microkernels (seL4 Microkit/LionsOS, Genode/Sculpt, L4Re, Redox, HongMeng) or intra-address-space hardware compartments (CubicleOS, FlexOS, CHERIoT RTOS), and (c) verification-based kernels (Atmosphere, TickTock, Verus-based OS work, seL4). Most active in 2026: Asterinas, Genode/Sculpt, seL4 Microkit/LionsOS, Unikraft, Redox, Tock, Twizzler (small team). Dormant code: RedLeaf (2022), Theseus (2024).

### Cited Findings

RedLeaf (OSDI'20) and the Utah/UCI line (KSplit, Atmosphere)
- RedLeaf: OS from scratch in Rust with no hardware address spaces; lightweight language-based isolation domains (unit of information hiding and fault isolation) that can be loaded dynamically and terminated cleanly; end-to-end zero-copy I/O, fault isolation, transparent recovery of device drivers; Rv6 POSIX-subset OS built from domains; ixgbe 10 Gbps and NVMe drivers match DPDK and SPDK. Authors Narayanan, Huang, Detweiler, Appel, Li (UC Irvine), Zellweger (VMware), Burtsev (UC Irvine). — [USENIX OSDI'20 page](https://www.usenix.org/conference/osdi20/presentation/narayanan-vikram)
- RedLeaf repo: last push 2022-05-09, 146 stars, not archived. — [GitHub API](https://api.github.com/repos/mars-research/redleaf)
- KSplit (OSDI'22): static analysis of unmodified Linux kernel and driver source to isolate drivers; identifies shared state, generates synchronization code; applied to 354 drivers in 9 subsystems, isolation validated for 10; one complex driver needed 53 of 2,476 generated IDL lines changed plus 19 driver changes; driver bugs are 16-50% of Linux kernel CVEs. — [USENIX OSDI'22 page](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe); [KSplit slides](https://www.usenix.net/system/files/osdi22_slides_huang-yongzhe.pdf)
- Atmosphere (SOSP'25, Chen, Li, Zhang (Utah), Narayanan (Palo Alto Networks), Burtsev (Utah)): L4-like microkernel in Rust, functional correctness (refinement of a high-level spec) proved with Verus; per-process page tables, threads, endpoints; drivers, network stack, file systems in user space; big-lock synchronization to ease verification; average proof-to-code ratio 7.5:1. Earlier version at KISV'23. — [Atmosphere project page](https://mars-research.github.io/projects/atmo); [SOSP'25 accepted list](https://sigops.org/s/conferences/sosp/2025/accepted.html); [SOSP'25 PDF](https://mars-research.github.io/doc/2025-sosp-atmo.pdf). Conflict: a third-party summary reports 3.32:1 — [awesome-system-papers](https://awesome-system-papers.pages.dev/papers/Atmosphere-SOSP25).
- Atmosphere does not rely on the Rust borrow checker for lifetime reasoning (abandons Rust's automated memory management). — [Atmosphere SOSP'25 PDF](https://mars-research.github.io/doc/2025-sosp-atmo.pdf)

Twizzler (ATC'20 and later)
- "Twizzler: a Data-Centric OS for Non-Volatile Memory", USENIX ATC'20 (pp. 65-80, Best Presentation Award), Bittman, Alvaro, Mehra, Long, Miller: clean-slate OS for byte-addressable NVM; 64-bit object-relative cross-object pointers; kernel removed from the I/O path; persistent-pointer ops add <0.5 ns; up to 13x faster than Unix equivalents; SQLite up to 4.2x faster than PMDK; YCSB 1.1-2.9x. — [USENIX ATC'20 page](https://www.usenix.org/conference/atc20/presentation/bittman)
- Other Twizzler papers: HotNets'21, HotStorage'19, PLOS'19; no later conference paper listed. — [Twizzler publications](https://twizzler.io/pubs)
- Status: Rust kernel, data-centric model, developed at UC Santa Cruz CRSS; repo last push 2026-11-12, 118 stars, 34 forks. — [twizzler.io](https://twizzler.io/); [GitHub API](https://api.github.com/repos/twizzler-operating-system/twizzler)
- A 2023 RFC lets users run "bare-metal" against twizzler-abi, a fuller runtime, or swap out the runtime system. — [Twizzler book](https://twizzler-operating-system.github.io/nightly/book/print.html)

Tock and TickTock (embedded)
- Architecture: small trusted Rust kernel; capsules are Rust structs compiled with the kernel, safe by Rust's type/module system, initialized and granted resources by trusted board configuration code; processes isolated by the MPU, any language, "safely loaded at runtime"; capsules share a cooperative event loop and "must be trusted for system liveness"; if a capsule panics "the system can only recover by restarting"; sensitive kernel APIs guarded by capabilities. — [Tock book: design](https://book.tockos.org/doc/design)
- SOSP'25 "Tock: From Research to Securing 10 Million Computers" (Schuermann, Campbell, Ghena, Levis, Levy, Pannuto): deployed on root-of-trust hardware in data-center servers, millions of laptops, automotive, space, wearables, security tokens. — [arXiv 2603.22585](https://arxiv.org/abs/2603.22585); [SOSP'25 accepted list](https://sigops.org/s/conferences/sosp/2025/accepted.html). Conflict on scale: title says 10 million; introduction says "tens of millions" per [search summary of the PDF](https://www.cs.virginia.edu/~bjc8c/papers/schuermann25tock.pdf).
- TickTock (SOSP'25, Rindisbacher et al., UCSD): fork of Tock verified with Flux (SMT-based Rust verifier) for process isolation on all ARMv7-M platforms Tock supports and three RISC-V 32 platforms; verification found multiple subtle isolation bugs, many letting a malicious app compromise the OS; new granular process abstraction verified in about half a minute; context switch within 0.3% of Tock. — [TickTock PDF](https://cseweb.ucsd.edu/~dstefan/pubs/rindisbacher:2025:ticktock.pdf); [PLSysSec/tock repo](https://github.com/PLSysSec/tock)

Redox OS
- Rust microkernel OS; 0.9.0 released 2024-09-09 after two years (COSMIC apps, performance/stability). — [hostzealot report](https://hostzealot.com/blog/news/redox-os-090-an-os-based-on-rust-and-microkernel-architecture-has-been-released); [opensourcefeed](https://opensourcefeed.org/redox-os-090-release)
- 2025: IPC latency kernel optimizations (Aug 2025); multithreading on by default for x86 (Oct 2025); 10th anniversary, >1,000 Matrix members (Dec 2025). — [webpronews Aug 2025](https://www.webpronews.com/redox-os-august-2025-update-kernel-optimizations-arm-risc-v-support); [Red Hot Cyber](https://www.redhotcyber.com/en/post/redox-os-introduces-multithreading-by-default-and-improves-performance); [feedbagel Dec 2025](https://feedbagel.com/post/redox-os-december-2025-update-10th-anniversary-and-technical-progress)
- 2026 monthly reports (no new numbered release found): rustc/Cargo self-hosted (Jan), Vulkan via Lavapipe and Node.js (Feb), AI policy forbidding LLM-generated contributions (Mar), real-hardware improvements (Apr), io_uring-like API and NUMA (Aug/Sep). — [Phoronix Jan 2026](https://phoronix.com/news/redox-os-january-2026); [Phoronix Feb 2026](https://phoronix.com/news/redox-os-february); [Phoronix Mar 2026](https://phoronix.com/news/redox-os-march-2026); [Phoronix Apr 2026](https://phoronix.com/news/redox-os-april-2026); [Phoronix Aug 2026](https://phoronix.com/news/Redox-OS-August-2026)

Genode OS Framework / Sculpt OS
- Releases 2025-2026: 25.02, 25.05, 25.08 (new fairness/latency kernel scheduler, PC drivers on Linux 6.12, seL4 13.0 support "for more dynamic scenarios"), 25.11; 26.02 (XML replaced by custom HID config format, move GitHub to Codeberg begun, DDE-Linux stacks on Linux 6.18), 26.05, 26.08 ("transparent reconfiguration of virtual file systems", Linux 6.18.19 driver environment for ARM, VirtualBox 7). Sculpt OS 25.04, 25.10, 26.04 ("greater transparency and interactive control over the OS components"), 26.10 (Genode's custom microkernel by default, XML dropped, pluggable USB host-controller driver). — [Genode news](https://genode.org/news/)
- Sculpt 25.10: all PC driver components using Linux kernel code based on Linux 6.12; experimental live image offering five kernels; unofficial experimental seL4 variant. — [Sculpt OS 25.10 announcement](https://genode.org/news/sculpt-os-release-25.10); [OSNews](https://www.osnews.com/story/143701/sculpt-os-25-10-released/)

seL4: CAmkES, Microkit, LionsOS
- Microkit abstractions: protection domain (VSpace, CSpace, thread, scheduling context, notification, code, priority), communication channels, memory regions, notifications, protected procedure calls; entry points `init`, `notified`, `protected`. Currently static architecture (fixed PD set); work in progress: starting/stopping PDs, re-initialising PDs, "live-upgrading PD implementations", late-loading PDs; goal "static architecture with dynamic implementation". Verification of Microkit implementation and initialisation is ongoing ("push-button"). Seed: seL4 Core Platform adopted by seL4 Foundation and renamed Microkit 2023-09-08. Releases: 1.3.0 (2024-07-02) ... 2.0.0 (2025-03-06), 2.1.0 (2025-11-26), 2.2.0 (2026-03-31), 2.3.0 (2026-07-23), 2.3.1 (2026-09-18), 2.4.0 (2026-10-30). A 2023 CAmkES-to-Microkit migration guide exists. — [Microkit project page](https://trustworthy.systems/projects/microkit)
- LionsOS: seL4-based OS for security/safety-critical embedded systems, "static architecture", highly modular, separation of concerns; arXiv 2501.06234 v2 (2025-05-27), Heiser, Velickovic, Chubb, et al. — [arXiv 2501.06234](https://arxiv.org/abs/2501.06234)
- LionsOS 0.3.0 and sDDF 0.6.0 (2025-03-25); firewall PoC on LionsOS (2025-11-13 news). Heiser keynote at ASPLOS+EuroSys 2025 (1 Apr 2025). — [Trustworthy Systems news](https://www.trustworthy.systems/news/?start=10); [LionsOS project](https://trustworthy.systems/projects/LionsOS/); [GitHub au-ts/lionsos](https://github.com/au-ts/lionsos)

Fiasco.OC / L4Re
- L4Re Microkernel (Fiasco), third-generation microkernel, developed since 1997. — [l4re.org Fiasco](https://l4re.org/fiasco)
- L4Re licence switched GPLv2 to MIT in September 2025 (source is a mirror of the Kernkonzept site); L4Re Secure Separation Kernel received Common Criteria EAL4+ in 2025; L4Re underlies Elektrobit's EB corbos Hypervisor; ASIL-B/SIL-2 certification for an L4Re-based product. — [Kernkonzept site mirror](https://scriptagc.wasmer.app/https_www_kernkonzept_com); [FOSDEM 2025 slides](https://fosdem.org/2025/events/attachments/fosdem-2025-6039-obtaining-safety-security-certifications-for-l4re/slides/237078/L4Re_Safe_0RomQoH.pdf)
- L4Linux (paravirtualized Linux on L4Re) latest 7.0 (May 2026); 6.14-6.17 in 2025. — [l4linux status](https://l4linux.inf.tu-dresden.de/status.shtml)

Unikraft and successors (CubicleOS, FlexOS, μFork, CHERIoT)
- Unikraft (EuroSys'21, Best Paper, all three reproducibility badges): "micro-library OS" fully modularizing OS primitives so only needed components are included; Nginx, SQLite, Redis 1.7x-2.7x faster than Linux guests; ~1 MB images, <10 MB RAM, ~1 ms boot (3-40 ms with VMM). — [arXiv 2104.12721](https://arxiv.org/abs/2104.12721); [Unikraft best-paper post](https://unikraft.com/blog/best-paper-award)
- Unikraft releases: 0.18.0 (2024-12-20), 0.19.0 (2025-05-23, POSIX processes: signals, vfork/execve, ELF loader), 0.19.1 (2025-07-17), 0.20.0 (2025-09-12, VFS redesign), 0.21.0 (2026-05-20, Platform Abstraction Layer, VirtioFS, brk/sbrk). — [GitHub releases API](https://api.github.com/repos/unikraft/unikraft/releases?per_page=5)
- CubicleOS (ASPLOS'21, Sartakov, Vilanova, Pietzuch, Imperial): runs on Unikraft; cubicles, windows, cross-cubicle calls give per-component memory isolation (MPK); 3-5x faster than Genode with equivalent isolation, 1.7-8x slower than non-isolated Unikraft. — [CubicleOS PDF](https://lsds.doc.ic.ac.uk/sites/default/files/sartakov%4021cubicleos.pdf)
- FlexOS (ASPLOS'22, pp. 467-482, Lefeuvre, Bădoiu, Jung, Teodorescu, Rauch, Huici, Raiciu, Olivier): isolation strategy chosen at build/deploy time instead of design time; criticizes CubicleOS's MPK-specific "trap and map" and linuxu dependency. — [FlexOS arXiv](https://arxiv.org/pdf/2112.06566); [Lancaster eprint](https://eprints.lancs.ac.uk/id/eprint/167530); [artifact repo](https://github.com/project-flexos/asplos22-ae)
- SOSP'25: "μFork: Supporting POSIX fork Within a Single-Address-Space OS" (Kressel, Lefeuvre, Olivier) and "CHERIoT RTOS: An OS for Fine-Grained Memory-Safe Compartments on Low-Cost Embedded Devices" (Amar, Chen, Chisnall, Filardo, Laurie, Lefeuvre, ..., Watson, Xia). — [SOSP'25 accepted list](https://sigops.org/s/conferences/sosp/2025/accepted.html); [CHERIoT at SOSP post](https://cheriot.org/rtos/publication/2025/10/18/cheriot-at-sosp.html)

Hermit (formerly RustyHermit)
- Rust unikernel, rewrite of HermitCore, RWTH Aachen; kernel and runtime entirely Rust; unmodified Rust apps that use only the Rust runtime run as-is; C/C++/Go/Fortran via hermit-playground; publications 2016-2025 include 2020 intra-unikernel isolation with Intel MPK and a 2025 paper on sandboxed unikernel extensions. — [hermit-os.org](https://hermit-os.org/)
- Kernel releases: 0.10.0 (crate page Mar 21, 2025; CITATION.cff says 2025-01-18, conflicting), v0.13.0 on Zenodo 2026-02-25; crate no longer distributed via crates.io (use Git tags). — [lib.rs hermit-kernel](https://lib.rs/crates/hermit-kernel); [docs.rs CITATION.cff](https://docs.rs/crate/hermit-kernel/0.11.0/source/CITATION.cff); [Zenodo v0.13.0](https://zenodo.org/records/17953247)

HongMeng (OSDI'24, Huawei + SJTU)
- "Microkernel Goes General: Performance and Compatibility in the HongMeng Production Microkernel": minimal core kernel plus least-privileged OS services; Linux API/ABI compatible via a shim redirecting syscalls to IPC; reuses unmodified Linux drivers in a driver container; reworked IPC, capability, paging; runs AOSP and OpenHarmony; deployed on tens of millions of devices (routers, vehicles, phones). — [USENIX OSDI'24 page](https://www.usenix.org/conference/osdi24/presentation/chen-haibo); [IPADS PDF](https://ipads.se.sjtu.edu.cn/zh/publications/ChenOSDI24.pdf)
- HongMeng source appears proprietary (forum observation). — [feddit thread](https://feddit.it/post/15519662/12138601)

Verus-based OS work
- Verus: "A Practical Foundation for Systems Verification", SOSP'24, Distinguished Artifact Award; verifies 3-61x faster than prior state of the art. — [UBC news](https://www.cs.ubc.ca/news/2024/11/dr-achermann-and-co-authors-win-distinguished-artifact-award-top-systems-conference); [Verus publications](https://verus-lang.github.io/verus/publications-and-projects)
- VeriSMo (OSDI'24, Jay Lepreau Best Paper): first verified security module for confidential VMs on AMD SEV-SNP. — [USENIX OSDI'24 VeriSMo](https://www.usenix.org/conference/osdi24/presentation/zhou)
- Other Verus OS artifacts: verified page-table management + OS model (verified-nrkernel), Asterinas `vostd`, mimalloc-based concurrent allocator, TLSF allocator, Node Replication library, persistent-memory storage (PoWER, OSDI'25 Distinguished Artifact), CortenMM (SOSP'25 Best Paper), Atmosphere (SOSP'25), HotOS'23 "Beyond Isolation: OS Verification as a Foundation for Correct Applications". — [Verus publications and projects](https://verus-lang.github.io/verus/publications-and-projects)

Linux-subsystem live-upgrade frameworks (componentizing parts of Linux)
- Bento (FAST'21, Miller et al., UW): Linux kernel file systems in safe Rust hooked into VFS, dynamically loaded and replaced without unmounting; ~15 ms upgrade downtime; new code must stay compatible with previous on-disk layout. — [USENIX FAST'21 page](https://www.usenix.org/conference/fast21/presentation/miller); [arXiv 2005.09723](https://arxiv.org/abs/2005.09723v1)
- Enoki (EuroSys'24, UW/Michigan/Duke): Linux schedulers in safe Rust with live upgrade, ~10 µs pause, within 1% of CFS on average; runs Shinjuku, locality-aware scheduler, Arachne arbiter. — [EuroSys'24 PDF](https://foci.uw.edu/papers/eurosys24-enoki.pdf); [DOI landing](https://unpaywall.org/10.1145%2F3627703.3629569)
- Plugsched (ASPLOS'23, Alibaba + SJTU, "Efficient Scheduler Live Update for Linux Kernel with Modularization"): extracts the scheduler subsystem from Linux source into a module via a boundary analyzer and migrates state; downtime under tens of ms (<12 ms over 40,000 threads in a deployment report); tested on 4.19 and 5.10, x86-64 and AArch64. — [plugsched README](https://github.com/aliyun/plugsched/blob/master/README.md); [Alibaba Cloud blog](https://www.alibabacloud.com/blog/plugsched-live-update-linux-kernel-scheduler_598916); [OpenAnolis white paper](https://www.alibabacloud.com/blog/openanolis-white-paper-scheduler-hot-upgrade-sdk-in-agile-development-scenarios_600236)

Linux-as-unikernel (unmodified/lightly modified Linux source)
- Lupine Linux (EuroSys'20): standard Linux with kernel-configuration specialization and syscall-overhead elimination, unikernel-like performance, runs any Linux app. — [Lupine PDF](https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf)
- UKL (EuroSys'23, Raza et al., BU/Red Hat): config option linking one process with Linux at supervisor privilege, ~1,250 LoC kernel change, bare metal and VMs, multicore. — [arXiv 2206.00789](https://arxiv.org/pdf/2206.00789.pdf); [Red Hat Research](https://research.redhat.com/blog/article/unikernel-linux-ukl-moves-forward/)

Other 2024-2026 SOSP/OSDI context
- SOSP'25 also includes eBPF papers "Prove It to the Kernel: Precise Extension Analysis via Proof-Guided Abstraction Refinement" (Hao Sun, Zhendong Su), "eBPF Misbehavior Detection" (Lyu et al.), "cache_ext" (Zussman et al.), and "Proto: A Guided Journey through Modern OS Construction" (Choe et al., UVA). — [SOSP'25 accepted list](https://sigops.org/s/conferences/sosp/2025/accepted.html)
- SOSP'24 proceedings include "Fast, Flexible, and Practical Kernel Extensions" (KFlex). — [SOSP'24 proceedings](https://dl.acm.org/doi/proceedings/10.1145/3694715)

### Inferences
- Activity ranking in 2026 by public signals: Asterinas (two releases in 2026, 55 contributors per release), Genode (four framework releases a year + two Sculpt), seL4 Microkit (four releases Mar-Oct 2026) and LionsOS, Unikraft (0.21 in 2026), Redox (monthly reports), Tock (production plus SOSP'25 papers), Hermit (v0.13 2026). Research-only, low or no activity: RedLeaf (code frozen 2022, ideas continue in Atmosphere), Theseus (frozen 2024), Twizzler (active code, small community, no new conference paper since 2020).
- The Utah/UCI group's arc (LXDs/LVDs -> RedLeaf -> KSplit -> Atmosphere) moved from language isolation for fresh Rust kernels, through isolating unmodified Linux drivers, to full functional verification of a small kernel.

### Gaps
- Tock release versions/dates for 2025-2026 (e.g., Tock 2.2) were left unchecked.
- CAmkES maintenance status in 2026 beyond the existence of a migration guide.
- A primary source for the L4Re licence change (only a mirror was seen) and for the OSDI'25 "containers on microkernels" paper mentioned in a search summary.
- Atmosphere proof-to-code ratio conflict (7.5:1 project page vs 3.32:1 third-party).
- Hermit's 2025 "sandboxed unikernel extensions" paper title and venue.

## Q4. Which support live component replacement, per-process or per-scope versions, or unmodified Linux source?

### Takeaway
Live replacement at component granularity exists in Theseus (cells), RedLeaf (transparent driver-domain recovery), and Linux subsystem frameworks (Bento file systems, Enoki and Plugsched schedulers); Microkit lists live-upgrade of PD implementations as work in progress. Per-scope versions with shared memory are essentially unexplored: Theseus namespaces/"OS personalities" are the nearest analog. Unmodified Linux source is reused only as whole kernels (Lupine, UKL, L4Linux) or as drivers in containers/VMs/DDE (HongMeng, Genode DDE-Linux, KSplit); no surveyed system turns the whole unmodified Linux kernel into isolated, verified, individually replaceable components.

### Cited Findings
- Theseus: cells "can be replaced independently after failing or dying"; goal of replacing OS components "at runtime without rebooting" (live evolution); namespaces realize "multiple distinct OS personalities to serve different applications". — [Theseus book (print)](https://www.theseus-os.com/Theseus/book/print.html); [OSDI'20 page](https://www.usenix.org/conference/osdi20/presentation/boos)
- RedLeaf: domains loaded dynamically and terminated cleanly; transparent recovery of device drivers. — [OSDI'20 page](https://www.usenix.org/conference/osdi20/presentation/narayanan-vikram)
- seL4 Microkit: static PD set today; work in progress on starting/stopping, re-initialising, "live-upgrading PD implementations", late-loading. LionsOS "uses a static architecture". — [Microkit project page](https://trustworthy.systems/projects/microkit); [LionsOS arXiv](https://arxiv.org/abs/2501.06234)
- Genode 26.08: "transparent reconfiguration of virtual file systems"; Sculpt 26.04: interactive control over OS components; Sculpt 26.10 makes the USB host-controller driver pluggable. — [Genode news](https://genode.org/news/)
- Tock: processes "safely loaded at runtime"; capsules are compiled with the kernel and a failing capsule requires restart. — [Tock book: design](https://book.tockos.org/doc/design)
- Twizzler: runtime system can be swapped by the user (2023 RFC). — [Twizzler book](https://twizzler-operating-system.github.io/nightly/book/print.html)
- Bento: Linux file systems dynamically loaded and replaced without unmounting, ~15 ms downtime. — [FAST'21 page](https://www.usenix.org/conference/fast21/presentation/miller)
- Enoki: live upgrade of Rust Linux schedulers, ~10 µs pause. — [EuroSys'24 PDF](https://foci.uw.edu/papers/eurosys24-enoki.pdf)
- Plugsched: whole Linux scheduler subsystem replaced live as a module extracted from kernel source, ms-level downtime; argues kpatch/livepatch's function granularity "cannot implement complex code changes". — [plugsched README](https://github.com/aliyun/plugsched/blob/master/README.md); [Alibaba Cloud blog](https://www.alibabacloud.com/blog/plugsched-live-update-linux-kernel-scheduler_598916)
- Linux live patching (kpatch/livepatch): function-granularity; foundations merged in Linux 4.0. — [Wikipedia: Kpatch](https://en.wikipedia.org/wiki/Kpatch)
- Unmodified Linux source reuse: HongMeng reuses unmodified Linux drivers via a driver container ([OSDI'24](https://www.usenix.org/conference/osdi24/presentation/chen-haibo)); KSplit isolates unmodified Linux drivers via static analysis ([OSDI'22](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe)); Genode driver components use Linux kernel code (6.12 in Sculpt 25.10, 6.18 DDE in 26.02) ([Sculpt 25.10](https://genode.org/news/sculpt-os-release-25.10); [Genode news](https://genode.org/news/)); L4Linux runs Linux on L4Re ([l4linux status](https://l4linux.inf.tu-dresden.de/status.shtml)); Lupine and UKL build unikernels from Linux source ([Lupine](https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf); [UKL](https://arxiv.org/pdf/2206.00789.pdf)); Plugsched extracts the scheduler from production Linux source "without modifying kernel code" ([Alibaba Cloud blog](https://www.alibabacloud.com/blog/plugsched-live-update-linux-kernel-scheduler_598916)).
- Linux ABI reimplementation instead of Linux source: Asterinas (210+ syscalls) and HongMeng (syscall shim). — [ATC'25 page](https://www.usenix.org/conference/atc25/presentation/peng-yuke); [OSDI'24 page](https://www.usenix.org/conference/osdi24/presentation/chen-haibo)

### Inferences
- Synthesized matrix (from the findings above; "doc." = documented in sources read):

| System | Live component replacement | Per-scope versions | Unmodified Linux source |
|---|---|---|---|
| Theseus | yes, cells (doc.) | namespaces / OS personalities per app (closest analog) | no (Rust from scratch) |
| RedLeaf | driver-domain recovery/restart (doc.) | none doc. | no (Rust from scratch; Rv6) |
| Asterinas | none doc. | none doc. | Linux ABI reimplemented |
| Atmosphere | none doc. | none doc. | no |
| Tock / TickTock | processes loaded at runtime; capsules static | none doc. | no |
| seL4 Microkit / LionsOS | WIP (live-upgrade of PD implementations) | none doc. | no (static architecture) |
| Genode / Sculpt | component restart/reconfiguration (VFS reconfig, pluggable USB driver) | none doc. | Linux driver code in DDE |
| L4Re | none doc. | none doc. | whole Linux as L4Linux |
| Unikraft / FlexOS / CubicleOS | build-time composition | build-time isolation choice | no |
| HongMeng | none doc. | none doc. | unmodified Linux drivers in container |
| KSplit | none doc. | none doc. | unmodified Linux drivers isolated |
| Bento / Enoki / Plugsched | yes, one subsystem each (FS / scheduler) | none doc. | Plugsched: extracted from Linux source |
| Lupine / UKL | none | none | yes, whole kernel |

- eBPFOS's combination (whole unmodified Linux -> components; verifier-checked at link time; live replacement of any component; versions per global/process/cgroup/object scope; shared memory without runtime mediation) has no direct counterpart in this set. Closest prior points on each axis: Theseus (fine-grained runtime-linked components + live swap), Plugsched (subsystem extracted from unmodified Linux source and swapped live), HongMeng/KSplit (unmodified Linux code inside a componentized boundary), and Theseus namespaces (per-application personalities).
- Per-scope versions as a first-class mechanism appear absent in research OSes; the nearest live mechanism in Linux is per-cgroup/per-task policy selection, which is outside this note's scope (eBPF/sched_ext research is covered elsewhere).

### Gaps
- Background systems with live replacement (K42 hot-swapping, PROTEOS ASPLOS'13, MCR, Ksplice) were left unresearched per the 2018-2026 focus.
- Genode's per-client component instantiation (running different implementations for different subsystems) is plausible from its architecture but no 2025-2026 source read here states it; the writer should cite a Genode Foundations book page before claiming it.
- Twizzler's swappable runtime is per-program at load time per the RFC; whether swapping happens live was left unconfirmed.

## Q5. Which rely on language safety (Rust), hardware isolation, or verification?

### Takeaway
Language safety (Rust, single address space): Theseus, RedLeaf, Asterinas (framekernel), Hermit, Tock capsules, and the Bento/Enoki Linux frameworks. Hardware isolation: seL4 Microkit/LionsOS, Genode, L4Re, Redox, HongMeng, Tock processes (MPU), CubicleOS/FlexOS (MPK, configurable), CHERIoT (CHERI capabilities), Unikraft (VM boundary). Verification: seL4, Atmosphere (Verus, functional correctness), TickTock (Flux, isolation), VeriSMo, CortenMM and Asterinas vostd (Verus). The 2023-2026 trend is to stack verification on top of Rust (Verus, Flux) instead of choosing one.

### Cited Findings
- Theseus: isolation "provided by the compiler and language" in one address space and privilege level. — [Theseus book: design](https://theseus-os.com/Theseus/book/design/design.html)
- RedLeaf: no hardware address spaces; isolation from Rust type and memory safety only. — [OSDI'20 page](https://www.usenix.org/conference/osdi20/presentation/narayanan-vikram)
- Asterinas: intra-kernel privilege separation via Rust; all `unsafe` confined to OSTD (14% TCB); partial Verus verification (`vostd`, CortenMM). — [ATC'25 page](https://www.usenix.org/conference/atc25/presentation/peng-yuke); [Asterinas homepage](https://asterinas.github.io/); [Verus projects](https://verus-lang.github.io/verus/publications-and-projects)
- Tock: capsules rely on Rust's type/module system; processes on the MPU; kernel APIs guarded by capabilities. — [Tock book: design](https://book.tockos.org/doc/design)
- TickTock: Flux verification of process isolation. — [TickTock PDF](https://cseweb.ucsd.edu/~dstefan/pubs/rindisbacher:2025:ticktock.pdf)
- Atmosphere: Verus functional-correctness proofs; drivers in user space with per-process page tables. — [Atmosphere project](https://mars-research.github.io/projects/atmo)
- Hermit: Rust ownership for memory and thread safety; 2020 work on intra-unikernel isolation with Intel MPK. — [hermit-os.org](https://hermit-os.org/)
- seL4 Microkit: PDs are seL4 address spaces/capability spaces; push-button verification of Microkit in progress. — [Microkit project page](https://trustworthy.systems/projects/microkit)
- CubicleOS (MPK), FlexOS (isolation mechanism chosen at build/deploy time). — [CubicleOS PDF](https://lsds.doc.ic.ac.uk/sites/default/files/sartakov%4021cubicleos.pdf); [FlexOS arXiv](https://arxiv.org/pdf/2112.06566)
- CHERIoT RTOS: fine-grained memory-safe compartments (SOSP'25). — [SOSP'25 accepted list](https://sigops.org/s/conferences/sosp/2025/accepted.html)
- HongMeng: least-privileged OS services in separate protection domains with IPC (reworked for performance). — [OSDI'24 page](https://www.usenix.org/conference/osdi24/presentation/chen-haibo)
- KSplit: generates the code to run unmodified drivers in an isolated domain; its slides cite the group's earlier virtualization-based lightweight kernel isolation (Narayanan, Huang, Tan, Jaeger, Burtsev, March 2020) as the isolation substrate; the stated focus is reliability, with hardening against malicious drivers as future work. — [OSDI'22 page](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe); [KSplit slides](https://www.usenix.net/system/files/osdi22_slides_huang-yongzhe.pdf)
- Redox: Rust plus microkernel architecture. — [hostzealot](https://hostzealot.com/blog/news/redox-os-090-an-os-based-on-rust-and-microkernel-architecture-has-been-released)
- Unikraft: VM-level isolation of each unikernel; FlexOS/CubicleOS add intra-image compartments. — [arXiv 2104.12721](https://arxiv.org/abs/2104.12721); [FlexOS arXiv](https://arxiv.org/pdf/2112.06566)

### Inferences
- Positioning axis for eBPFOS: its safety basis is a fourth kind, bytecode verification by the eBPF verifier at link time (a decision procedure over each component's code), giving language-like zero-cost sharing like Theseus/RedLeaf/Asterinas while the input is C (unmodified Linux) instead of Rust. Verification-based peers (Atmosphere, TickTock, seL4) prove properties of a hand-written kernel with large proof effort (e.g., 7.5:1 proof-to-code in Atmosphere); eBPFOS's per-component automatic check trades proof strength (safety properties the eBPF verifier checks) for zero manual proof and whole-Linux coverage.
- Rust-safe kernels still keep a trusted `unsafe` core (Theseus kernel crates, Asterinas OSTD ~14%); a fair comparison counts eBPFOS's trusted base as verifier + loader/linker + runtime helpers.
- Hardware-isolated systems pay IPC/mode-switch cost on component crossings (HongMeng's paper explicitly reworks IPC to offset this; CubicleOS is 1.7-8x slower than unisolated Unikraft), which is the cost eBPFOS avoids by having no runtime mediation.

### Gaps
- Quantitative overhead numbers for RedLeaf domain crossings and Theseus cell calls were left unextracted from the PDFs.
- Redox's exact driver/userspace-scheme isolation model was left uncited from a primary Redox source.
