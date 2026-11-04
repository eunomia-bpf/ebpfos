# px3-inc-dec-carry-consumer-20261010-01

Recorded from `results/px3-inc-dec-carry-consumer-20261010-01`. Storage, date and raw status are in the [index](INDEX.md).

A native KVM module compares INC/DEC against ADD/SUB by one at 8, 16, 32 and 64 bits, then executes a full-width ADC receiver that consumes carry. The guest is GCC 13.3.0 Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`; independent sequences use incoming carry seeds and wrapping, sign and nibble boundaries in a pinned task and actual hard timer.

The [case extract](px3-inc-dec-carry-consumer-20261010-01.cases.csv) preserves full counter and receiver values, armed/returned flags, independently expected values, context, timers and timings. Both paths compute the same counter and the same other arithmetic flags, but INC/DEC preserve incoming CF; ordinary arithmetic can replace it. The following ADC then produces a different receiver when that CF differs. Partial-register writeback agrees, including clearing the high half on 32-bit updates. Workload errors and timeouts are zero; the retained clocksource watchdog notice has no diagnosed cause.

This remains a bounded native counterexample to substituting equal counter values when carry is live. Timings include dispatch, flag handling and clocks, and establish no instruction-cycle or native/BPF comparison. Memory, LOCK, aliases, other CPUs and compiled replacements are unmeasured. No BPF load or execution ran. The owner [analysis](../../../experiments/proto/archive/native-abi/inc-dec-carry-consumer/README.md) and [lesson](../../lessons/inc-dec-preserved-carry-reaches-next-instruction.md) explain the compiler obligation.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-inc-dec-carry-consumer-20261010-01.001.csv](px3-inc-dec-carry-consumer-20261010-01.001.csv), [px3-inc-dec-carry-consumer-20261010-01.002.csv](px3-inc-dec-carry-consumer-20261010-01.002.csv).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/native-abi/inc-dec-carry-consumer/measurements.csv).
