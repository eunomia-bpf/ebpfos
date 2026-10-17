# px3-carry-folded-operand-20261010-01

Recorded from `results/px3-carry-folded-operand-20261010-01`. Storage, age and raw availability are in the [inventory](INDEX.md).

This native CL-independent arithmetic control compares ADC/SBB against ADD/SUB whose source operand has first incorporated the incoming carry at the operand width. Each instruction starts from the same destination and freshly armed arithmetic flags. Widths are 8, 16, 32 and 64, with carry/borrow, signed-boundary and low-nibble patterns in task and hard-timer contexts. GCC 13.3.0 builds the module against `b809cfaaf37b`; the AMD EPYC/KVM four-vCPU guest is diagnostic Linux #63. No BPF lowering or verifier test ran.

The [case CSV](px3-carry-folded-operand-20261010-01.cases.csv) shows equal final destination values but differing arithmetic flags for some folded operands. It retains original/folded sources, full destination registers, armed and returned flags, expected calculations, context checks and measured intervals. Carry, auxiliary carry and overflow differences remain distinct; equal modulo-width arithmetic does not preserve their dependence on the original operands and carry-in. Source and context checks pass, the complete workload reports no failures and the guest reports zero exit.

Current assessment: a compiler may use folded operands for a value only when it separately preserves all source-observed flags. These bounded native observations establish neither a compiled replacement nor a portable timing improvement. Measurement includes clocks and flag handling. Immediate, memory and register-alias forms and other processors remain outside this run; elapsed intervals are not instruction cycles.

Published related evidence: [README.md](../../../experiments/proto/archive/native-abi/carry-folded-operand/README.md).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/native-abi/carry-folded-operand/measurements.csv).

Earlier observation extracts: [px3-carry-folded-operand-20261010-01.001.csv](px3-carry-folded-operand-20261010-01.001.csv), [px3-carry-folded-operand-20261010-01.002.csv](px3-carry-folded-operand-20261010-01.002.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
