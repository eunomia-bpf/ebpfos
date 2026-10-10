# Equal physical arguments did not supply a typed source import

A compiler control can produce the same packed machine arguments for two functions while retaining a source prototype for only one. That is insufficient to establish that separately compiled units implement the same Linux call contract.

## What happened

On 2026-10-10 [6cd1e811](https://github.com/eunomia-bpf/ebpfos/commit/6cd1e8114bf1445984f7ce5587becfd514930ed4) repaired variadic register pressure. Its first host import used a C extern without a declaration DISubprogram, while the definition retained its logical source prototype. Both lowered to five pointer arguments, but linking failed with `component unit source type mismatch: shared`. The corrected control supplies the declaration's actual debug prototype; matching units link, while a different fixed scalar width still rejects. [Analysis and CSV](../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md), raw `results/v-varargs-fixed-20261010.tar.gz: host-untyped-import-attempt/` and `host-fixed/`, [authored control](../../tools/componentizer/idioms/test_varargs_fixed_scalars.py). This failure and repair are host diagnostics, distinct from the separately executed 4,096-pair KVM fixture.

## Root cause

The control omitted the source declaration description supplied by real image extraction. Packing erased the distinguishing integer parameter from the physical signature, so physical equality could not replace logical type compatibility. The report identifies the missing description; no verifier failure or product source-type defect is inferred from it.

## Options and trade-offs

Ignoring logical descriptions would make the test link cheaply but permit different source contracts behind equal pointer arguments. Supplying the exact declaration metadata costs fixture work and preserves the actual source comparison; inventing types from names would not do so. The existing ABI marker additionally distinguishes packed field positions, widths and extensions. These compiler checks catch actual unit incompatibility without runtime overhead or weakened stock verification, fitting [Design P2/P3/P4 and Loading](../design.md). No measured performance gain follows from repairing the control.

## Decision and rule location

The corrected test above retains both matching and mismatched imports. Source descriptions and physical ABI checks remain in the compiler/linker; [Design Compilation and Loading](../design.md) own the contract. This did not relax linking to make the fixture pass.

## Notice it early

Inspect the declaration and definition before packing, then compare their retained logical descriptions and actual physical arguments. Include a different-width negative that still has the same physical pointer count. A bare extern with no source description is a different input from a typed image import.

## Related lessons

[Debug type recovery](debug-type-recovery.md), [variadic register pressure](variadic-state-register-pressure.md), [generated call declarations](generated-call-btf-declarations.md).
