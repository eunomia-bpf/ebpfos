# XGETBV depends on live OS enable state and index-specific semantics

Recorded from `results/px3-xgetbv-control-state-20261010-01/`. GCC 13.3.0/GNU ld 2.42 builds against frozen `b809cfaaf37b`; QEMU 8.2.2 runs four-vCPU native KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, AMD EPYC 7R12. A CPU-1 worker and pinned hard timer compare original CR4 with OSXSAVE cleared, clean/dirty RCX parent halves and valid/invalid XGETBV indices. This guest supports XSAVE and optional index one.

A closed IRQ-disabled assembly window changes CR4, reads the installed value, executes XGETBV and captures complete registers/flags. Linux's unchanged `EX_TYPE_FAULT` recovery records the actual exception vector in RAX. The window restores exact original CR4 before C resumes; independent CR4 and XGETBV(0) reads check restoration. GS remains untouched and worker/timers join; no XSETBV or SIMD instruction executes.

The [calls, state and verdicts](px3-xgetbv-control-state-20261010-01.cases.csv) show index zero returning the enabled-state mask and index one the different runtime in-use subset. With OSXSAVE enabled, invalid indices recover general-protection vector 13. Clearing it makes every selected index recover invalid-opcode vector 6, changing even an otherwise invalid index's exception class. Dirty upper RCX bits leave low-ECX indexing unchanged. Successful reads clear RAX/RDX upper halves; fault recovery writes its vector to RAX while the full RDX sentinel survives. That value is a recovery result, not an XCR mask. Full restored CR4/XCR0, flags and context checks agree; exception error codes remain unrecorded.

The [grouped audit](px3-xgetbv-control-state-20261010-01.grouped-audit.csv) retains native timing distributions. Windows include CR4 writes/reads, snapshots, recovery and clocks, with untraced virtualization/outlier costs. There is no isolated instruction-cycle or native/BPF cost claim.

Current assessment: the [producer report](../../../experiments/proto/archive/native-abi/xgetbv-control-state/README.md) and [control/index lesson](../../lessons/xgetbv-needs-control-state-and-index-specific-semantics.md) distinguish CPUID capability, OS initialization and dynamic indexed reads. Source control order and exception effects must remain faithful. No BPF admission, boot handoff, FPU ownership change, NMI guarantee, product rule or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
