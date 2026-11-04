# Concurrent distinct-bit updates can lose changes in one shared word

Recorded from `results/px3-bit-update-shared-word-20261010-01/`. GCC 13.3.0 builds a native module against frozen `b809cfaaf37b` headers. QEMU 8.2.2 runs four-vCPU/512-MiB KVM on existing Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, built with GNU ld 2.42; the guest reports AMD EPYC 7R12. This is native instruction execution, with no LLVM lowering, BPF verifier or JIT result.

Workers pinned to CPUs 0–3 begin together, execute one 64-bit register-indexed BTS/BTR/BTC with or without LOCK, then immediately capture CF. They select either the same bit or distinct low bits in the same aligned ordinary-RAM word. Guards, unrelated bits and context are checked; completion and joins precede removal. Native and independent saved analysis enumerate every worker order and compare the complete final word together with every returned old-bit carry.

The [trial observations](px3-bit-update-shared-word-20261010-01.cases.csv) and [grouped audit](px3-bit-update-shared-word-20261010-01.grouped-audit.csv) retain memory, carries, worker assignments, guards, timings and verdicts. All LOCK observations fit a complete serial order. An unprefixed distinct-bit BTR case returns each correct old bit but loses some clears; unprefixed shared-bit BTC cases also fit no serial order. Other unprefixed samples fitting an order do not grant atomicity. Correct carry values alone cannot establish that all memory changes survived. The [producer report](../../../experiments/proto/archive/native-abi/bit-update-shared-word/README.md) and [shared-word lesson](../../lessons/distinct-bit-updates-share-a-memory-word.md) retain that distinction.

Current assessment: distinct logical bits share a read/modify/write footprint. The compiler must preserve opcode, prefix, selected bit, carry and memory effects together; adding LOCK changes an unlocked source contract. This bounded sample establishes no universal frequency, software expansion equivalence, other widths, faults, MMIO, interrupt entry or compiled replacement. Operation windows include dispatch, SETC, clocks and contention, with zero-resolution readings and untraced outliers; they establish no cycle cost, speed ranking, native/BPF overhead or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
