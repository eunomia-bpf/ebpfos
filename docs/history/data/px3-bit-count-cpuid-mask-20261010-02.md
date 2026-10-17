# px3-bit-count-cpuid-mask-20261010-02

Raw: `results/px3-bit-count-cpuid-mask-20261010-02/`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed experiment report](../../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/README.md) analyzes this masked-feature native KVM boot alongside its feature-present control. GCC 13.3.0 builds against frozen `b809cfaaf37b` headers; the retained image is Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, built October 3, on AMD EPYC 7R12. Saved commands request `host,-bmi1,-abm`; raw CPUID and Linux boot bits are cleared on the executing CPU.

The [published measurement CSV](../../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/measurements.csv) preserves setup, count/scan classification, results, flags, legacy zero observations and task/hard-timer context for both boots. Despite masked advertised features, fixed TZCNT/LZCNT encodings retain count behavior, matching the feature-present boot. Ambiguous count/scan observations do not establish legacy execution. Legacy zero destination and carry behavior remain observations of architecturally undefined outputs. Timing includes surrounding clock and flag operations.

The audit summary and complete nested guest logs retain a zero exit and recomputed case results. The [existing lesson](../../lessons/cpuid-mask-is-not-bit-count-emulation.md) records why this setup does not emulate older instruction semantics. No BPF compilation, stock admission, feature-dispatch implementation or old processor was tested; the conclusion is scoped to this AMD/KVM setup. This review ran no compiler or guest.

CSV extracts: [px3-bit-count-cpuid-mask-20261010-02.001.csv](px3-bit-count-cpuid-mask-20261010-02.001.csv), [px3-bit-count-cpuid-mask-20261010-02.002.csv](px3-bit-count-cpuid-mask-20261010-02.002.csv), [px3-bit-count-cpuid-mask-20261010-02.003.csv](px3-bit-count-cpuid-mask-20261010-02.003.csv), [measurements.csv](../../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/measurements.csv).

Reader inspection version: 9.
Table format revision: 2.
