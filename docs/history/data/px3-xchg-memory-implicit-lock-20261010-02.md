# Unprefixed memory XCHG retains indivisible exchange semantics

Recorded from `results/px3-xchg-memory-implicit-lock-20261010-02/`. GCC 13.3.0 builds a native module against frozen `b809cfaaf37b` headers. Four-vCPU KVM with QEMU 8.2.2 runs the existing Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC image, built with GCC 13.3.0/GNU ld 2.42. The guest reports AMD EPYC 7R12. No BPF compiler, verifier or JIT executes; the [producer report](../../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/README.md) retains setup and code disassembly.

Four pinned workers exchange distinct tokens with an aligned shared word, at narrow and wide widths, while neighboring guards and context are checked. Controls use unprefixed memory XCHG, explicit LOCK XCHG, or separate MOV accesses with MFENCE. The split control deliberately rendezvous after all reads and before writes, constructing a conflicting schedule rather than measuring spontaneous race frequency. Workers publish observations before the coordinator resets shared storage and are joined before removal.

The [semantic records](px3-xchg-memory-implicit-lock-20261010-02.records.csv) preserve complete returned values, final memory, context, guards, elapsed values and verdicts. The [independent audit](px3-xchg-memory-implicit-lock-20261010-02.audit.csv) checks every possible serial worker order. Both XCHG forms fit complete exchange chains. The fenced split returns the initial value to every worker and cannot fit any serial exchange order, despite ending with a valid token. Narrow exchange returns clear the register's upper half while retaining memory's upper half. Flags were not captured and cannot be claimed as tested.

Current assessment: memory operand form carries implicit atomicity even without an explicit LOCK prefix; ordering separate accesses does not combine them into an exchange. The [atomicity lesson](../../lessons/memory-xchg-is-atomic-without-lock-prefix.md) applies. This bounded aligned ordinary-RAM observation establishes no general concurrency proof, fault/MMIO/unaligned behavior, hard-IRQ entry or compiled replacement. Timings include clocks, contention and the split control's extra rendezvous; they establish no instruction-cycle or prefix performance advantage, native/BPF overhead or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
