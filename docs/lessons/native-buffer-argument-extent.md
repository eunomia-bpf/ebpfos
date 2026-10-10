# A const scalar pointer did not describe a native function's buffer extent

Constness prevents writes but does not bound how far a native callee reads. A registration accepting one scalar pointer can give the stock verifier a smaller argument span than strlen, strcmp or a bitmap scan actually uses.

## What happened

The 2026-10-04 U bounds audit removed six unsized imports from its generated set, requiring actual BTF __sz/__szk pairs or __str suffixes for scalar/void buffers. Deferred scalar calls filled the eighteen-ID capacity. Paired exact-source four-vCPU KVM runs remained 872 emitted/223 admitted with no meaningful verdict change; this was a contract correction, not coverage gain. RCU pointer tags retained their separate flags. Raw: results/u-register-audit-20261004/, with non-LTO diagnostic images excluded. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Root cause

The whole bounds report identifies const-pointer registration without a length contract. Inference: readonly access was treated as sufficient spatial authority. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Options and trade-offs

Using actual size/string contracts preserves the source callee's access extent at registration-analysis effort. Inventing a length or accepting const alone loses Linux memory semantics and can overstate stock safety. Compiling the actual callee exposes its traversal to the stock verifier but requires complete pointer/bounds work. The native registration route is retired today; the same distinction supports typed compiled arguments. No runtime speed or composed gain was measured. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Decision and rule location

Unsized buffers stayed deferred and the generator did not invent ownership/length facts. [Design memory and Verification](../design.md), [typed memory model](typed-memory-model.md) and [AGENTS.md](../../AGENTS.md) require real bounds and unchanged stock semantics. Complete compiled string/buffer closure remains **open**. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Notice it early

Test a const scalar pointer whose callee reads multiple elements, an explicit size pair and a string contract. Inspect the actual callee access pattern and emitted registration, not only pointer mutability. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).
