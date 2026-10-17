# XSETBV requires dependent state bits and a writable index

Recorded from `results/px3-xsetbv-feature-dependencies-20261010-01/`. A native GCC 13.3.0 module, frozen headers `b809cfaaf37b`, runs in four-vCPU/512-MiB KVM with QEMU 8.2.2 and AMD EPYC 7R12 host CPU. Existing Linux 7.1.8-b809cfaaf37b-dirty #63, built with GNU ld 2.42, is used in place. Worker and hard timer bind to CPU 1. Closed IRQ-disabled assembly windows attempt XSETBV, capture full registers/flags, read XCR0, restore it before C resumes, then check it independently. Linux `EX_TYPE_FAULT=2` reports the actual trap vector in RAX. Timers and worker are joined; CR4 and GS stay unchanged, without SIMD or FPU ownership changes.

The [case measurements](px3-xsetbv-feature-dependencies-20261010-01.cases.csv) preserve setup, attempted full mask/index, clean/dirty upper register patterns, observed/restored XCR0 and final status. Original/supported XCR0 is 7: masks 1, 3 and 7 succeed; clearing mandatory x87 or enabling AVX without SSE fails, although the bits fit the supported mask. A high unsupported bit and index-1 writes also fault. Optional XGETBV(1) reading succeeded at setup, so readable and writable indices differ. Failed writes retain original XCR0; recovery changes RAX to vector 13 and retains full RDX/RCX. Successful writes preserve all input registers. Dirty upper parent bits do not change low EDX:EAX/ECX behavior.

The [audit groups](px3-xsetbv-feature-dependencies-20261010-01.audit-groups.csv) retain task/hard context and duration distributions; one hard callback includes a soft-IRQ bit whose overlapping work was untraced. Context, flags, full CR4 and restoration checks pass; guest exits successfully. Windows include restoring writes, observer reads, snapshots and clocks, not isolated instruction cycles. Exception error codes and FPU data contents were unmeasured.

Current assessment: the [completed native producer](../../../experiments/proto/archive/native-abi/xsetbv-feature-dependencies/README.md) and [dependency/index lesson](../../lessons/xsetbv-masks-have-dependencies-and-read-write-asymmetry.md) require source initialization dependencies and failure effects. This adds no BPF admission/JIT, compiled boot handoff, FPU-data restoration, ownership transfer, NMI protocol or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
