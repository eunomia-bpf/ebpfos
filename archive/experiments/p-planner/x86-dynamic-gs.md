# Dynamic per-CPU MOV operands (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ instruction lifter now accepts dynamic pointer operands for GS memory
MOV stores. Constraint binding and LLVM's X86 MC parser still determine the
instruction, width, source and destination. The existing GS address lowering
uses stock helper 154 (`bpf_this_cpu_ptr`) and reapplies field offsets. Its
input must pass the verifier's per-CPU BTF pointer check. No pointer cast,
new kernel service, template rule or verifier change is introduced. Writes
retain their existing volatile semantics and memory-clobber barriers.

This targets the `ignore_task_cpu` helper visible in 18 import-cut source
units, rather than ranking its two templates by whole-tree site frequency.
The LLVM API census finds 18 `MOV32mi` and 18 `MOV32mr` sites. This census
covers the completed R cohort; it is not a whole-tree inventory.

Six fixtures compile the original x86 template and the lifted LLVM IR to
native objects and compare random inputs: 32/64-bit register and immediate
stores, a field offset, and a tied register return. Each invocation passes
**600,000 comparisons**, including surrounding bytes, with four different
GS bases. Both current source and the frozen R compiler pass. A C++ LLVM
fixture checks the actual helper inputs and volatile stores before adapting
the helper for userspace execution. LLVM verification and BPF emission pass.
These host tests are diagnostics, not guest admission evidence.

The existing nine memory-MOV fixtures pass **900,000 comparisons**. Their
negative segment fixture now uses FS, which remains unsupported; dynamic GS
is covered by the new positive fixtures. LOCK MOV, section-bearing calls,
distinct memory bindings and incompatible tied-output widths remain excluded.
The new test is wired into the aggregate differential runner.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/r-unified-6dff-20261005`, [results/p-instruction-20261005.tar.gz](../../results/p-instruction-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#x86-dynamic-gs).
