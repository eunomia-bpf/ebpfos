# BZHI index width versus a shifted mask

Recorded from `results/px3-bzhi-index-domain-20261010-01/`. A native GCC 13.3.0 module executes BMI2 BZHI and an actual SHLX/NOT/AND sequence in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. The saved CPU setup checks BMI2 and SAHF support; native task cases are pinned/preemption-disabled and paired hard-timer cases record actual hard-IRQ context.

The [case extract](px3-bzhi-index-domain-20261010-01.cases.csv) preserves 32/64-bit widths, source patterns, high count bits, operand-width boundaries and low-byte wraparound, plus returned registers and flag masks. BZHI uses the low byte of the index: an index outside operand width preserves the source and sets carry. The folded sequence masks its shift count to the operand width, then constructs a different mask; final AND also clears carry. Saved cases show different results and cases where results agree while defined flags differ. BZHI parity/auxiliary flags are excluded from its oracle; undefined flags cannot repair a mismatch in defined state. Source/count registers and returned execution context agree with their controls.

The [terminal verdict](px3-bzhi-index-domain-20261010-01.verdict.csv) reports the intended discriminating cases without workload errors or timeout. The [original extracts](INDEX.md) preserve setup and build observations. Elapsed values include instrumentation and instruction-sequence dispatch; hard-timer waiting is a separate interval, not instruction latency.

Current assessment: that unconditional shifted-mask substitution is not equivalent across the measured index domain or when defined flags are observed. A compiler needs the correct index semantics and flag lowering or justified source preconditions. This is native instruction evidence, with no compiler repair, BPF admission or WK gain. The [lesson](../../lessons/bzhi-index-does-not-wrap-at-register-width.md) records the lowering trap.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
