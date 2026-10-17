# Equal visible FS selectors do not preserve the hidden base

Recorded from `results/px3-fs-selector-base-restore-20261010-01/`. GCC 13.3.0/GNU ld 2.42 build against frozen `b809cfaaf37b` headers/source. QEMU 8.2.2 runs four-vCPU KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, AMD EPYC 7R12. A CPU-1-bound native worker and pinned hard timer compare selector/base sequences for zero, narrow/wide values and a private mapped kernel address. There is no memory access through FS; GS remains untouched. No LLVM/BPF/verifier/JIT replacement executes.

IRQ-disabled assembly saves actual selector/base, installs the selected full base with selector zero, then loads the same null selector, loads kernel-data then null selectors, restores the test base after those loads, or reverses that order. Direct selector/full-base reads bracket each stage; RDMSR independently checks actual original/restored bases. Cleanup restores the actual selector before its base, and workers/timers join before removal.

The [calls, complete state and verdicts](px3-fs-selector-base-restore-20261010-01.cases.csv) show selector loads clearing the test base even when visible selectors before/after agree. Restoring full base after selector loads preserves it; reversed order loses nonzero bases. All cleanup, flags, selector and context checks pass. This guest reports no null-segment bug; its observed clearing is not generalized to other processors. The watchdog notice remains retained.

Current assessment: the [producer report](../../../experiments/proto/archive/native-abi/fs-selector-base-restore/README.md) and [hidden-base lesson](../../lessons/fs-selector-equality-does-not-preserve-hidden-base.md) distinguish full segment state from visible selector equality. Source ordering matters, and scalar base reads grant no pointer authority. This does not execute a scheduler switch, user entry or NMI protocol. Timings include save/install/dispatch/reads/cleanup/clocks and untraced wait outliers, with no isolated instruction cost, native/BPF overhead, compiled replacement or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
