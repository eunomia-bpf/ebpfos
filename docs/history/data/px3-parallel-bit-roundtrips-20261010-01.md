# Bit extract/deposit round trips retain selected projections

Recorded from `results/px3-parallel-bit-roundtrips-20261010-01/`. A GCC 13.3.0 native module executes PEXT, PDEP and both round-trip orders at 32/64 bits in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, QEMU 8.2.2. CPU-1 pinned task cases and hard-timer counterparts use boundary/source/mask patterns and fresh arithmetic flag seeds; separate CASE/STATE/TAIL messages avoid the observed printk record limit.

The [case extract](px3-parallel-bit-roundtrips-20261010-01.cases.csv) joins matching repeated coordinates and preserves all four full results, inputs, flag snapshots, contexts and timings. A direct ordered-mask-position audit reproduces them: PEXT then PDEP yields `source & mask`, while PDEP then PEXT yields only the low `popcount(mask)` source bits. Arbitrary round trips therefore lose different input bits; full masks preserve the low-width source and zero masks return zero. Six arithmetic flags retain their seeds, so ZF need not describe the result. Narrow destination writes zero-extend while original source/mask registers remain intact.

The [terminal verdict](px3-parallel-bit-roundtrips-20261010-01.verdict.csv) reports passing designed comparisons and context controls. The producer [report](../../../experiments/proto/archive/native-abi/parallel-bit-roundtrips/README.md) and [projection lesson](../../lessons/parallel-bit-roundtrips-are-projections.md) retain the lowering requirement: cancelling either round trip needs the corresponding source-bit restriction and preserved flags. Instrumented elapsed/timer waits include clocks, dispatch and flag capture; unexplained outliers remain observations, not instruction-cycle rankings.

Current assessment: the measured operations are projections, with no general inverse identity. Memory operands, input/output overlaps, other processors and compiled replacements remain unmeasured. This native fixture supplies no eBPF compilation, verifier admission or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
