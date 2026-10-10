# px3-bit-count-cpuid-mask-20261010-01

Raw: `results/px3-bit-count-cpuid-mask-20261010-01`. Date, storage and availability: [inventory](INDEX.md).

This real native KVM control executes fixed encodings for prefixed bit counts and legacy scans, with 32/64-bit operands, zero/nonzero input modes and task/pinned-hard-timer contexts. The guest identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, GCC 13.3.0 / GNU ld 2.42. This first run reports both BMI1 and ABM present in CPUID and the kernel capability vector; it is the feature-present control, not evidence for masked CPUID behavior.

The CSV preserves instruction forms, inputs, seeded destination, outputs, carry/zero flags, count-versus-scan comparisons, context and times. The workload result reports no failures or unknown prefixed outcomes and the guest exits successfully. On these inputs the prefixed forms match count behavior, with some inputs also matching scan results; legacy zero scans are preserved as a separate observed category. Register/flag outputs are needed together to distinguish the semantics.

This establishes bounded native instruction behavior in this feature-present guest. It supplies no BPF compiler/verifier/JIT result, masked-feature conclusion, universal processor claim or whole-kernel gain. Elapsed times include guest observation costs. The planned masked-feature controls require their own saved runs.

CSV extracts: [px3-bit-count-cpuid-mask-20261010-01.001.csv](px3-bit-count-cpuid-mask-20261010-01.001.csv), [px3-bit-count-cpuid-mask-20261010-01.002.csv](px3-bit-count-cpuid-mask-20261010-01.002.csv), [px3-bit-count-cpuid-mask-20261010-01.003.csv](px3-bit-count-cpuid-mask-20261010-01.003.csv).

Reader inspection version: 9.
Table format revision: 2.
