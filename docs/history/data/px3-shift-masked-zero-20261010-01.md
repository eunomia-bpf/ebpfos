# px3-shift-masked-zero-20261010-01

Raw: `results/px3-shift-masked-zero-20261010-01`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed native experiment](../../../experiments/proto/archive/native-abi/shift-masked-zero/README.md) runs fixed CL-count SHL, SHR and SAR encodings at 32/64 bits with raw counts spanning both count masks. It seeds arithmetic flags and the upper half of 32-bit destinations, then checks full outputs, defined flags and task/pinned-hard-timer context. GCC 13.3.0 builds against frozen `b809cfaaf37b` headers; real four-vCPU AMD/KVM uses the existing Linux `7.1.8-00269-gb809cfaaf37b-dirty #63` diagnostic image.

The [measurement CSV](../../../experiments/proto/archive/native-abi/shift-masked-zero/measurements.csv) preserves raw/effective counts, low/full-register results, initial/final flags, contexts and times. Effective-zero counts preserve low values and seeded flags, while the tested 32-bit forms clear the upper half and 64-bit forms preserve the full destination. Skipping the instruction would lose the measured 32-bit writeback. Nonzero defined values/flags match the oracle; undefined AF and multi-bit OF remain excluded from comparison. The audit reports a successful guest exit and complete archive checksums.

This is bounded native behavior on the stated AMD guest, with no BPF compiler, verifier/JIT, immediate/memory/other-width shift, older processor or compiler-replacement test. Timing includes surrounding seed/capture and clock operations. The [existing lesson](../../lessons/shift-zero-flags-versus-full-register.md) preserves the compiler obligations separately. This review ran no compiler or guest.

CSV extracts: [px3-shift-masked-zero-20261010-01.001.csv](px3-shift-masked-zero-20261010-01.001.csv), [px3-shift-masked-zero-20261010-01.002.csv](px3-shift-masked-zero-20261010-01.002.csv), [px3-shift-masked-zero-20261010-01.003.csv](px3-shift-masked-zero-20261010-01.003.csv), [px3-shift-masked-zero-20261010-01.004.csv](px3-shift-masked-zero-20261010-01.004.csv), [px3-shift-masked-zero-20261010-01.005.csv](px3-shift-masked-zero-20261010-01.005.csv), [px3-shift-masked-zero-20261010-01.006.csv](px3-shift-masked-zero-20261010-01.006.csv), [px3-shift-masked-zero-20261010-01.007.csv](px3-shift-masked-zero-20261010-01.007.csv), [px3-shift-masked-zero-20261010-01.008.csv](px3-shift-masked-zero-20261010-01.008.csv), [measurements.csv](../../../experiments/proto/archive/native-abi/shift-masked-zero/measurements.csv).

Reader inspection version: 9.
Table format revision: 2.
