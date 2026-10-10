# A newer LLVM reader rejected legacy textual constant expressions

Separating the Linux frontend from the BPF backend also separates their IR dialects. Valid older textual IR may be rejected by a newer reader even when the underlying computation has an upstream-supported upgrade path.

## What happened

The September 8 [backend integration record](https://github.com/eunomia-bpf/ebpfos/blob/f9d6b52c/results/successor-bpf-backend-20260908/review.md) records LLVM 19 rejecting legacy textual constant-expression comparisons, including PHI incoming values from LLVM 18. Serializing with source-side opt let the upstream bitcode reader upgrade them. The earlier text-IR failure remains /tmp/opencode/v65-image.log. All 65 focused tests and the complete successor image build passed after repair; the actual four-vCPU compiler run still rejected a scalar current_task dereference after 471 instructions. Raw results/upstream-jit-busybox-compiler-20260908-clang19-v66/. No BusyBox result followed.

## Root cause

The source and target readers accepted different textual forms. The report identifies upstream bitcode upgrading as the repair, rather than a custom rewrite of the comparison.

## Options and trade-offs

Keeping one LLVM version avoids this interface boundary but may lack required BPF features. Using upstream bitcode upgrade costs serialization/tool integration and retains the compiler’s own semantics. Ad hoc text edits or comparison substitution are easier to start but can change PHI operands and source meaning. Independent frontend/backend selection fits automatic C++ compilation when identities and semantics remain explicit; successful parsing is separate from stock admission and throughput.

## Decision and rule location

The historical build used the upstream reader upgrade. [Design Compilation/P2/P4](../design.md) owns faithful generic lowering; [AGENTS.md Safety invariant](../../AGENTS.md) excludes semantic substitution. Loaded Linux-pointer admission remained open.

## Notice it early

Compile an actual cross-version comparison/PHI fixture through both readers. Distinguish IR parsing, target emission and stock load failures before changing source operations.
