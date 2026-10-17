# LAHF/SAHF preserves five flags but loses intervening overflow history

Recorded from `results/px3-lahf-sahf-overflow-roundtrip-20261010-01/`. A GCC 13.3.0 native module runs partial LAHF/SAHF and full PUSHFQ/POPFQ controls around XOR AL,AL, followed by SETO. A four-vCPU KVM guest uses Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GNU ld 2.42 and QEMU 8.2.2 on LAHF/SAHF-capable AMD hardware. CPU-1 task and hard-timer cases enumerate arithmetic flag seeds and full accumulator inputs.

The [case extract](px3-lahf-sahf-overflow-roundtrip-20261010-01.cases.csv) joins matching CASE/STATE/TAIL coordinates and preserves full saved/returned flags, accumulator values, SETO consumers, contexts and timings. An independent named-bit audit reproduces the saved AH encoding and both outputs. LAHF saves CF/PF/AF/ZF/SF into AH, retaining other accumulator bits; XOR clears OF and AL. SAHF restores only those saved status bits, leaving the intervening OF value clear. The full control restores the captured flags, so following SETO differs when original OF was set. SAHF itself is not claimed to clear OF.

The [setup and verdict](px3-lahf-sahf-overflow-roundtrip-20261010-01.verdict.csv) records passing expected comparisons. Equal saved AH encodings can originate from opposite OF states or task/interrupt contexts with different IF. Both controls preserve their original IF here; restoring a changed IF is untested. LAHF's AH write is also a real register effect that a lowering must preserve.

Current assessment: a partial flag save cannot replace full save/restore when overflow is live across flag-changing code. The producer [analysis](../../../experiments/proto/archive/native-abi/lahf-sahf-overflow-roundtrip/README.md) and [flag/register lesson](../../lessons/lahf-sahf-saves-five-flags-and-clobbers-ah.md) retain these boundaries. Timings include clocks, dispatch, flag preparation/capture and stores, without instruction-cycle ranking. Other processors, privileged flag changes, CPUID-off execution and compiled replacements remain unmeasured; no BPF compilation, stock admission or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
