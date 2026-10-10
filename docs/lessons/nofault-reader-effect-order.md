# A successful nofault read still issued its fallback read

A fallback is conditional work. Running both user and kernel nofault readers even when the first succeeds changes the executed effect sequence; keeping the final branch outcome alone does not preserve the source operation's ordering.

## What happened

On 2026-10-04 [e35a684a](https://github.com/eunomia-bpf/ebpfos/commit/e35a684a) made the section pass call the kernel reader only after user-reader failure. It merged the loaded value in LLVM SSA, took the exception fixup only after both failed, and preserved the normal/fixup PHI predecessors. The [whole record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md) retains host mock cases for user success, kernel fallback success and both-fail fixup, plus LLVM verification of four lowered loads in real `copy_from_kernel_nofault` IR. The paired 999-root round remained 261 compiled/94 stock-admitted before and after in real four-vCPU KVM. Raw: `results/u-sections-20261003/{conditional-real-verify.log,canonical-conditional/}`. Those synthetic-entry loads did not execute the copied Linux paths; the native mock was not a KVM equivalence result.

## Root cause

The record directly identifies an unconditional second effectful helper call in the earlier lowering. Inference: the translation preserved a success/fault decision while overlooking which reads were actually performed on its successful path. The exception type denotes a handler, rather than the pointer's user/kernel address domain, as the [scalar-load record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/u-imports/SECTION-CONVENTIONS-EXCEPTION.md) explains.

## Options and trade-offs

Calling both readers simplifies control flow and issues unnecessary effects. Conditional fallback adds branches and SSA joins but preserves the intended tested sequence. Choosing one reader from an established source address domain can be more direct, but an exception-table type alone does not establish that domain. Faithful faulting instruction and fixup lowering must retain destination/error behavior, partial effects and context; helpers cannot silently substitute different Linux semantics. Today's design allows only instruction KOperations, with runtime behavior compiled and stock admitted. This host sequence repair and unchanged load totals establish no execution gain or speedup.

## Decision and rule location

The historical section pass made fallback conditional. [Design P4 and KOperations](../design.md) owns faithful source instruction/effect behavior; [AGENTS.md Safety invariant](../../AGENTS.md) preserves stock semantics. General source exception paths and fault recovery remain open.

## Notice it early

Instrument helper calls in each success/failure case, inspect both values and effect multiplicity, and verify the final CFG's PHIs. Admission without execution cannot check whether an extra fallback read occurred.
