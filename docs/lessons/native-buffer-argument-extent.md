# A const scalar pointer did not describe a native function's buffer extent

Constness prevents writes but does not bound how far a native callee reads. A registration accepting one scalar pointer can give the stock verifier a smaller argument span than strlen, strcmp or a bitmap scan actually uses.

## What happened

The 2026-10-04 U bounds audit removed six unsized imports from its generated set, requiring actual BTF __sz/__szk pairs or __str suffixes for scalar/void buffers. Deferred scalar calls filled the eighteen-ID capacity. Paired exact-source four-vCPU KVM runs remained 872 emitted/223 admitted with no meaningful verdict change; this was a contract correction, not coverage gain. RCU pointer tags retained their separate flags. Raw: results/u-register-audit-20261004/, with non-LTO diagnostic images excluded. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

The [recovered registration audit](https://github.com/eunomia-bpf/ebpfos/blob/0877c930da87c4022c922d35638e038f947951f3/docs/history/data/u-register-audit-20261004.tar.gz.md) now retains all four saved image arms. The two canonical-LTO tables each contain 872 objects and the same 223 successful legacy-load IDs; the separate non-LTO diagnostics each contain 872/222. The [coverage CSV](../history/data/u-register-audit-20261004.tar.gz.coverage.csv) keeps those arms distinct. Both LTO [operation-ID tables](../history/data/u-register-audit-20261004.tar.gz.operation-ids.csv) have fourteen identical image-local pairs, but an operation ID supplies no native-buffer extent. The complete [diagnostic delta](../history/data/u-register-audit-20261004.tar.gz.diagnostic-delta.csv) contains only two message changes: watchdog output interrupts `finish_fault`'s tracepoint relocation and `proc_pid_instantiate`'s missing-extern text; their failure classes do not change. These recovered observations strengthen the same-result contract correction, without claiming a new load, native-call execution or composed workload.

## Root cause

The whole bounds report identifies const-pointer registration without a length contract. Inference: readonly access was treated as sufficient spatial authority. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Options and trade-offs

Using actual size/string contracts preserves the source callee's access extent at registration-analysis effort. Inventing a length or accepting const alone loses Linux memory semantics and can overstate stock safety. Compiling the actual callee exposes its traversal to the stock verifier but requires complete pointer/bounds work. The native registration route is retired today; the same distinction supports typed compiled arguments. No runtime speed or composed gain was measured. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Decision and rule location

Unsized buffers stayed deferred and the generator did not invent ownership/length facts. [Design memory and Verification](../design.md), [typed memory model](typed-memory-model.md) and [AGENTS.md](../../AGENTS.md) require real bounds and unchanged stock semantics. Complete compiled string/buffer closure remains **open**. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

## Notice it early

Test a const scalar pointer whose callee reads multiple elements, an explicit size pair and a string contract. Inspect the actual callee access pattern and emitted registration, not only pointer mutability. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/u-imports/CUT-BOUNDS.md).

The October 12 [shared copy-hub readback/CSV](../../experiments/v-verifier/NOFAULT-HUB-20261011.md) distinguishes a kfunc size contract from a compiled global's argument contract. The actual `_copy_from_user` and `copy_from_kernel_nofault` both have two pointer registers and a separate 64-bit byte count. Global `btf_prepare_func_args` resolves a fixed `mem_size`; `check_kfunc_mem_size_reg` handles kfunc `__sz` pairs separately, checking reads and writes. Renaming a global parameter or adding a length annotation does not establish the caller/body relation. A user-address word supplies no kernel dereference authority. That readback preceded the operator’s October 12 approval. [Sized-buffer controls/CSV](../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) now checks global callers with the shared kfunc size machinery. Independent bodies receive opaque pointers and can forward only the unchanged base/count to a size consumer; direct dereferences stay rejected. The final 29 controls cover extent, readonly, nonempty NULL and untrusted-provenance refusal, with 8,192 separate-native REP matches. Copy-hub and containing full-image admissions remain pending. Raw: the cited compressed buffer-contract follow-up.
