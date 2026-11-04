# Native divide-error control

Raw: `results/px3-divide-error-results-20261010-01/`. A native module runs literal register `DIVQ` and `IDIVQ` in preemption-disabled task scopes and actual pinned hard-timer callbacks. Inputs include ordinary division, a nonzero high dividend word, zero divisor, quotient overflow and successful zero results. The guest is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built with GCC 13.3.0 / GNU ld 2.42; frozen module headers and commands are saved. The worker binds to CPU 1 before waking.

The [per-case CSV](px3-divide-error-results-20261010-01.cases.csv) preserves both dividend registers, divisor, outputs, fault status, exception-frame words, notifier observations, context and timings. The saved result/exit reports success with no recorded context errors or timeouts. An independent integer check of captured successful divisions agrees with quotient/remainder, including signed truncation toward zero. Captured recovered faults retain the original register pair in both exception frame and continuation output, with one divide-error observer entry. Nonzero divisors also fault when the quotient does not fit; zero handler argument does not distinguish those from divide-by-zero. A native exception-table continuation sets status without writing the dividend registers. These observations apply to this bounded native recovery protocol, not C division of invalid operands or architectural guarantees for every handler.

The initial serial transport fails base64 decoding after an interleaved shutdown notice. Saved recovery metadata identifies that error and a separate recovered guest archive; a full read of the recovered gzip stream passes its checksum. Original console and error remain recorded. This review parses the recovered workload records and checks their aggregate against the saved result, without a guest rerun. Timing includes the observer, recovery and guest-clock overhead, rather than isolated instruction or compiled exception-entry cost.

No BPF program, compiler lowering, verifier/JIT or compiled component ran in this experiment. There is no WK admission gain, eBPF-kernel execution or general arithmetic-lowering proof. Raw is young and retained. The current [inventory](INDEX.md) records storage and availability.

CSV extracts: [px3-divide-error-results-20261010-01.001.csv](px3-divide-error-results-20261010-01.001.csv), [px3-divide-error-results-20261010-01.002.csv](px3-divide-error-results-20261010-01.002.csv), [px3-divide-error-results-20261010-01.003.csv](px3-divide-error-results-20261010-01.003.csv), [px3-divide-error-results-20261010-01.004.csv](px3-divide-error-results-20261010-01.004.csv), [px3-divide-error-results-20261010-01.cases.csv](px3-divide-error-results-20261010-01.cases.csv). They retain transport diagnostics, guest identity and the individual observed outcomes. This data review copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
