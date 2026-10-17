# Complete BEXTR control-domain capture

Recorded from `results/px3-bextr-start-length-domain-20261010-02/`. A GCC 13.3.0 module runs actual BMI1 BEXTR beside BMI2 SHRX/BZHI in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. Pinned preemption-disabled task cases pair with hard-timer cases; saved setup identifies the required BMI/SAHF features. Inputs cover operand widths, source patterns, start/length boundaries, ignored high control bits and arithmetic flag seeds.

The [case extract](px3-bextr-start-length-domain-20261010-02.cases.csv) joins complete CASE and TAIL messages only after matching all repeated input coordinates. Unlike the [first capture](px3-bextr-start-length-domain-20261010-01.md), this run retains trailing error fields and timings. A direct arithmetic check of the captured results confirms byte-selected BEXTR control, invalid-start zero and clipping at the operand end. SHRX masks its shift count; BZHI reports out-of-width length in carry. Their unconditional combination can differ in result, and equal results can still differ in defined carry. Undefined BEXTR SF/PF/AF remain excluded; written narrow outputs zero-extend and unwritten inputs remain intact.

The [terminal verdict](px3-bextr-start-length-domain-20261010-02.verdict.csv) and complete per-case fields report passing designed comparisons, including intended result/flag disagreement. Instrumented elapsed and timer waits retain actual observations but supply no instruction-cycle ranking. The owner [report](../../../experiments/proto/archive/native-abi/bextr-start-length-domain/README.md), [control lesson](../../lessons/bextr-start-clipping-and-cleared-carry.md) and [record-limit lesson](../../lessons/printk-record-limit-truncates-case-fields.md) retain semantics and capture limits.

Current assessment: this completes the native evidence for a faithful extraction lowering. It does not fill missing fields in the first run, implement a compiler repair, establish stock BPF admission, prove all hardware behavior or claim WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
