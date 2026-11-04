# CMPXCHG register aliases expose a failed destination-write expectation

Recorded from `results/px3-cmpxchg-register-aliases-20261010-01/`. A GCC 13.3.0 native module runs register CMPXCHG controls at 8/16/32/64 bits on four-vCPU KVM Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. Task and hard-timer controls retain accumulator/source/destination aliases and full register/flag snapshots. The same guest retains two module invocations, each failing its value expectation; its terminal exit is one.

The [case extract](px3-cmpxchg-register-aliases-20261010-01.cases.csv) preserves actual registers beside the probe's expected registers, without replacing a failed expectation. Failed 32-bit comparisons retain the destination's upper bits while accumulator writes clear its upper half. The source oracle instead applies a narrow write to the destination on mismatch. The [verdicts](px3-cmpxchg-register-aliases-20261010-01.verdicts.csv) and [independent audit](px3-cmpxchg-register-aliases-20261010-01.audit.csv) retain both failing invocations and rejected-hypothesis observations; they are not passing instruction or migration controls.

Current assessment: native evidence against the probe's unconditional destination-write hypothesis. Operand width must be combined with actual conditional write and alias semantics, as recorded in the [lesson](../../lessons/cmpxchg-register-failure-retains-destination-upper-bits.md). Corrected expectation and a subsequent passing run remain unmeasured in this snapshot. No compiler replacement, BPF load, stock admission or WK gain follows; measured elapsed values do not establish instruction cycles.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
