# A byte counter counted one machine operation twice

Searching JIT bytes independently for overlapping instruction patterns can report an extra operation that was never emitted. A fixture can pass stock admission and still stop before execution because its measurement code miscounts the admitted image.

## What happened

On October 5 the cache-intrinsic fixture first admitted but stopped before execution: CLFLUSHOPT contains the byte suffix recognized as CLFLUSH, and the old counter counted both. Longest complete matches repaired the counter. The corrected four-CPU guest ran 64 positive cases with native-equal observations; the scalar-pointer negative was rejected before execution. Failed and successful attempts remain in `results/q-kop-cache-intrinsics-20261005/`. The later CR3 reload fixture similarly consumed the read inside the complete reload recipe rather than counting it again as a separate read; `results/q-kop-reload-cr3-catalog-20261005/` retained 64 bounded executions. Neither affected canonical root eligibility. [whole opcode record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [5e43287d](https://github.com/eunomia-bpf/ebpfos/commit/5e43287d).

## Root cause

Independent substring searches ignored overlap and instruction/recipe boundaries. The wrong count was in the fixture’s JIT audit, not in the emitted instruction or stock checker. [whole opcode record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [5e43287d](https://github.com/eunomia-bpf/ebpfos/commit/5e43287d).

## Options and trade-offs

Counting every substring is simple but wrong for prefixed instructions and multi-instruction recipes. Consuming complete longest matches is small diagnostic work for the known fixture. Decoding instruction boundaries is more general but requires target-aware analysis; recipe overlap still needs explicit accounting. Skipping the audit would conceal an observed measurement bug. None of these changes grants source pointer authority, alters verifier semantics or measures workload speed. [whole opcode record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [5e43287d](https://github.com/eunomia-bpf/ebpfos/commit/5e43287d).

## Decision and rule location

The fixture counter consumes complete sequences. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful execution claims and [design machine operations](../../docs/design.md) requires actual instruction semantics. The counting defect is fixed in its fixture; general machine lifting/admission remains open. [whole opcode record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [5e43287d](https://github.com/eunomia-bpf/ebpfos/commit/5e43287d).

## Notice it early

Include patterns that contain another pattern, and compare decoded boundaries with reported counts. Distinguish admission from a fixture that stopped before executing. [whole opcode record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [5e43287d](https://github.com/eunomia-bpf/ebpfos/commit/5e43287d).
