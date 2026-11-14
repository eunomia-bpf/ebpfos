# Reference papers for case-study design (downloaded 2026-11-14)

Operator: "这些论文都下载下来 commit 进去, 这方便参考". Read for how OSDI/SOSP papers build case studies on live evolution and kernel extensibility.
- theseus-osdi20.pdf: Theseus (OSDI'20); section 7.1, live evolution case studies with per-stage timing; section 7.2, fault recovery. https://www.usenix.org/system/files/osdi20-boos.pdf
- cache_ext-sosp25-arxiv2502.02750.pdf: cache_ext (SOSP'25), eBPF page-cache policies; section 5, Q1 custom policies on real applications, Q2 co-located cgroups with tailored policies, Q3 overhead. https://arxiv.org/abs/2502.02750
- enoki-ekiben-eurosys24-arxiv2306.15076.pdf: Enoki (EuroSys'24; arXiv title Ekiben), live-updatable Linux schedulers with a 10 us pause. https://arxiv.org/abs/2306.15076
- asterinas-framekernel-atc25-arxiv2506.03876.pdf: Asterinas framekernel (USENIX ATC'25). https://arxiv.org/abs/2506.03876
- bpf_fault-ebpf24-slides.pdf: early slides of bpf_fault, custom page-fault handling with eBPF (the SOSP'26 best paper, "It's the Kernel's Fault!"); the SOSP'26 paper itself had no open copy found on 2026-11-14. https://pchaigno.github.io/assets/ebpf24-slides/ebpf24_slides-zussman.pdf
Also checked, no open copy found: Flux (SOSP'26, Tsinghua), Plugsched (ASPLOS'23).

## Added 2026-11-14 for the story report

Operator: "这个 repot 里面也得对比和 cite 很多东西", "论文要 commit 进去.". Every paper cited by docs/tmp/story/project-story-report.md that has an open copy, grouped by the question it answers for eBPFOS.

Kernel extension with eBPF and verified extensions
- kflex-sosp24.pdf: KFlex, kernel extension flexibility through verification plus a runtime heap (SOSP'24). https://rishabh246.github.io/files/kflex.pdf
- rex-atc25.pdf: Rex, safe Rust kernel extensions closing the language-verifier gap (USENIX ATC'25). https://www.usenix.org/conference/atc25/presentation/jia
- bcf-sosp25.pdf: BCF, proof-guided abstraction refinement for the eBPF verifier (SOSP'25). https://haosun.info/assets/pdf/BCF.pdf
- xrp-osdi22.pdf: XRP, in-kernel storage functions with eBPF (OSDI'22). https://www.usenix.org/conference/osdi22/presentation/zhong
- pageflex-atc25.pdf: PageFlex, paging policies delegated with eBPF (USENIX ATC'25). https://www.usenix.org/conference/atc25/presentation/yelam
- peer-osdi26.pdf: PeeR, first-class scheduling for latency-critical eBPF applications (OSDI'26). https://www.usenix.org/conference/osdi26/presentation/carin
- schedcp-arxiv2509.01245.pdf: SchedCP, an LLM agent framework for Linux schedulers through sched_ext (arXiv 2509.01245). https://arxiv.org/abs/2509.01245
- morpheus-asplos22.pdf: Morpheus, run-time specialization of eBPF and DPDK data planes (ASPLOS'22). https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf
- ebpf-verifier-bugs-sp25.pdf: eBPF verifier bugs that let unsafe programs pass (IEEE S&P 2025). https://www.nebelwelt.net/files/25Oakland.pdf
- ebpf-verifier-safe-brown25.pdf: Brown, on making the eBPF verifier safe (2025). https://cs.brown.edu/~malte/pub/papers/2025-ebpf-verifier-safe.pdf
- pcc-osdi96.pdf: proof-carrying code, safe kernel extensions without run-time checking (OSDI'96). https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking
- sva-sosp07.pdf: Secure Virtual Architecture, a commodity kernel compiled to a typed virtual instruction set (SOSP'07). https://llvm.org/pubs/2007-SOSP-SVA.pdf
- lxfi-sosp11.pdf: LXFI, fault isolation for Linux kernel modules with API integrity (SOSP'11). https://pdos.csail.mit.edu/papers/lxfi:sosp11.pdf
- ksplit-osdi22.pdf: KSplit, automated driver isolation from field-level analysis (OSDI'22). https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf
- kernelgpt-asplos25.pdf: KernelGPT, LLM-generated kernel fuzzing specifications (ASPLOS'25). https://yangchenyuan.github.io/files/ASPLOS25-KernelGPT.pdf

Live update and multiple versions
- ksplice-eurosys09.pdf: Ksplice, rebootless kernel updates (EuroSys'09). https://pdos.csail.mit.edu/papers/ksplice:eurosys.pdf
- k42-dynamic-update-usenix05.pdf: K42, dynamic update of an object-oriented OS (USENIX'05). https://www.usenix.org/legacy/event/usenix05/tech/general/full_papers/baumann/baumann_html/
- kup-atc16.pdf: KUP, kernel update by checkpoint and restore of applications (USENIX ATC'16). https://www.usenix.org/conference/atc16/technical-sessions/presentation/kashyap
- wfpatch-osdi20.pdf: WfPatch, wait-free code patching with thread-local code generations (OSDI'20). https://www.usenix.org/system/files/osdi20-rommel.pdf
- luci-atc23.pdf: Luci, loader-based updates of shared objects (USENIX ATC'23). https://www.usenix.org/system/files/atc23-heinloth.pdf
- mvedsua-asplos19.pdf: Mvedsua, dynamic update made reliable by multi-version execution (ASPLOS'19). https://www.cs.umd.edu/~mwh/papers/mvedsua.pdf
- ginseng-pldi06.pdf: Ginseng, dynamic software updating for C (PLDI'06). https://www.cs.umd.edu/~mwh/papers/ginseng.pdf
- proteus-popl07.pdf: Proteus, safe and predictable dynamic updating (POPL'07). https://www.cs.umd.edu/~mwh/papers/proteus-popl.pdf
- version-consistency-popl08.pdf: contextual effects for version-consistent dynamic updates (POPL'08). https://www.cs.ucr.edu/~neamtiu/pubs/popl08neamtiu.pdf
- cordis-arxiv2608.25512.pdf: Cordis, spatiotemporal composability (arXiv 2608.25512). https://arxiv.org/abs/2608.25512

Per-application and specialized kernels
- multik-arxiv1903.06889.pdf: MultiK, per-application specialized kernels (arXiv 1903.06889). https://arxiv.org/abs/1903.06889
- face-change-dsn14.pdf: FACE-CHANGE, application-driven kernel view switching (DSN'14). https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf
- shard-usenixsec21.pdf: SHARD, per-application and per-syscall kernel specialization (USENIX Security'21). https://www.usenix.org/conference/usenixsecurity21/presentation/abubakar
- synthesis-cs88.pdf: the Synthesis kernel, run-time code synthesis (Computing Systems 1988). https://www.usenix.org/legacy/publications/compsystems/1988/win_pu.pdf
- synthetix-sosp95.pdf: Synthetix, optimistic incremental specialization (SOSP'95). https://faculty.cc.gatech.edu/~calton/publications/sosp95.pdf
- lupine-eurosys20.pdf: Lupine, Linux specialized into a unikernel (EuroSys'20). https://people.cs.vt.edu/djwillia/papers/eurosys20-lupine.pdf
- unikraft-eurosys21-arxiv2104.12721.pdf: Unikraft (EuroSys'21). https://arxiv.org/abs/2104.12721
- flexos-asplos22-arxiv2112.06566.pdf: FlexOS, isolation chosen at build time (ASPLOS'22). https://arxiv.org/abs/2112.06566

Component and safe-language operating systems
- redleaf-osdi20.pdf: RedLeaf, isolation and communication in a safe OS (OSDI'20). https://www.usenix.org/system/files/osdi20-narayanan_vikram.pdf
- atmosphere-sosp25.pdf: Atmosphere, a verified Rust microkernel (SOSP'25). https://mars-research.github.io/doc/2025-sosp-atmo.pdf
- tock-sosp17.pdf: Tock (SOSP'17). https://tockos.org/assets/papers/tock-sosp2017.pdf
- oskit-sosp97.pdf: the Flux OSKit, reusing unmodified legacy OS code (SOSP'97). https://bford.info/pub/os/oskit-sosp16.pdf
- bento-fast21.pdf: Bento, kernel file systems in safe Rust with live upgrade (FAST'21). https://www.usenix.org/conference/fast21/presentation/miller

Real-time and mixed criticality
- mixed-criticality-review-burns-davis.pdf: Burns and Davis, mixed criticality systems, a review. https://www-users.york.ac.uk/~ab38/review.pdf
- jailhouse-ospert17-arxiv1705.06932.pdf: the Jailhouse partitioning hypervisor (OSPERT'17). https://arxiv.org/abs/1705.06932
- bao-ngres20.pdf: Bao, a static partitioning hypervisor (NG-RES'20). https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.NG-RES.2020.3
- ros2-rt-communication-arxiv1809.02595.pdf: ROS 2 communication latency on PREEMPT_RT (arXiv 1809.02595). https://arxiv.org/abs/1809.02595
- ros2-rm-executor-arxiv2603.18238.pdf: a rate-monotonic ROS 2 executor, on what PREEMPT_RT leaves to the executor (arXiv 2603.18238). https://arxiv.org/abs/2603.18238
- ros2-anytime-teper26.pdf: anytime processing in the non-preemptive ROS 2 executor (TU Dortmund, 2026). https://daes.cs.tu-dortmund.de/storages/daes-cs/r/publications/teper2026anytime.pdf

Cited by link only, open copy unavailable on 2026-11-14: DynAMOS (EuroSys'07), Orthus (ASPLOS'19), Plugsched (ASPLOS'23), seL4 (TOCS'14), ghOSt and Syrup (SOSP'21), Skyloft (SOSP'24), Agni (CAV'23), Flux (SOSP'26), bpf_fault (SOSP'26), the PREEMPT_RT survey (ACM CSUR'19), the Xenomai and PREEMPT_RT comparison (RTLWS'10).
