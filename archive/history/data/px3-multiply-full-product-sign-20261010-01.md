# px3-multiply-full-product-sign-20261010-01

Recorded from `results/px3-multiply-full-product-sign-20261010-01/`. Storage, date and raw status are in the [index](INDEX.md).

A native KVM module compares one-operand unsigned MUL and signed IMUL at 8, 16, 32 and 64 bits. Linux `b809cfaaf37b-dirty` #63/GCC 13.3.0 runs task and actual hard-timer contexts with boundary inputs and independently armed flags. This is a separate native instruction control, with no compiler replacement or BPF load.

The [case extract](px3-multiply-full-product-sign-20261010-01.cases.csv) preserves full accumulator/high-register/source values, both product halves, masked flags, expected arithmetic and context/timing checks. The same low modular product can have a different high half and overflow. Unsigned carry/overflow depends on nonzero high product; signed overflow depends on whether the full product equals the sign extension of its low half. Signed products can fit with a nonzero high half, or overflow with a zero high half. Only defined CF/OF are compared; other arithmetic flags are outside the assertion. Source preservation and register-width effects pass, including width-32 high-half clearing. Byte forms store the full product in AX and preserve RDX; word forms preserve higher accumulator and high-register bits.

Workload errors, context errors and timeouts remain zero. The native instruction conclusion still applies to these bounded inputs, but memory/alias forms, other CPUs, compiler fidelity and current WK admission remain unmeasured. Timings include measurement overhead and task/timer dispatch, and supply no isolated instruction-cycle or native/BPF performance claim. No compiler or guest was run during this data review.

Earlier observation extracts: [px3-multiply-full-product-sign-20261010-01.001.csv](px3-multiply-full-product-sign-20261010-01.001.csv), [px3-multiply-full-product-sign-20261010-01.002.csv](px3-multiply-full-product-sign-20261010-01.002.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [README.md](../../../experiments/proto/archive/native-abi/multiply-full-product-sign/README.md).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/native-abi/multiply-full-product-sign/measurements.csv).

Published related evidence: [multiply-high-half-and-signed-overflow.md](../../lessons/multiply-high-half-and-signed-overflow.md).
