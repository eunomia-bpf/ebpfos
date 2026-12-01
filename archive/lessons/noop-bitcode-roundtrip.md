# An unchanged pass still changed the compilation input

Running a pass that makes no semantic change can still rewrite bitcode filenames or metadata when its output is serialized and relinked. A compiler driver must not attribute resulting code-generation or admission differences to the pass’s source transformation.

## What happened

On October 3 M2 compared caller context plus O2 with normal context-output linking (250 compiled/88 admitted) against linking the original input when the context pass reported no change (252/89), on the same 993 roots and matching image. `___task_rq_lock` and `uprobe_munmap` newly emitted but stopped at external BTF; `name_to_int` newly admitted. All three had empty context logs. The record identifies original module filename and metadata preservation; it does not establish a separate function-order cause. Raw: `results/m2-context-final-20261003/full/` and `results/m2-context-link-20261003/full/`, with all guest batches completed. [caller-context comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md).

On 2026-10-10 [a028b3bf](https://github.com/eunomia-bpf/ebpfos/commit/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b) records a host repeat check failing because it compared serialized bitcode rather than identical IR, apart from the disassembler filename. The corrected repeat check passes. This is a test-comparison failure, not evidence that the varargs pass changed source behavior, emitted objects or admission on its second application. Raw `results/v-varargs-results-20261010.tar.gz`, `host.log`; [analysis/CSV](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

The [October20 callback ABI follow-up/CSV](../experiments/p-asm-files/source-callable-20261020/analysis.md) repeats the whole-module byte assertion with a final rebuilt marker. It reports zero new source facts but serializes a different bitcode container. Extracting all 25 selected providers again with the final tools reproduces their tested source units byte-for-byte; the paired KVM objects and verdicts remain the measured artifacts. Preserve the roundtrip mismatch as a diagnostic instead of attributing a semantic change or dropping source/debug metadata. Raw: `results/p-import-joins-20261020/{mark-final.log,source-final-comparison.json}`.

## Root cause

The driver substituted a reserialized module even on the no-change path. The observed dependence is documented; which individual metadata difference caused each result is not proved. [caller-context comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md).

## Options and trade-offs

Always using pass output is simple but obscures no-op input changes. Reusing the original input when unchanged preserves the baseline at little driver cost. Canonicalizing all metadata would require evidence that source/debug identity remains correct. Rerunning exact paired loads costs more than a host check but was needed for the reported admission delta. No source semantics or verifier budget was changed, and workload performance/composition was not measured. [caller-context comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md).

## Decision and rule location

The historical driver retained original `u.bc` on a no-change context pass. [Design compilation and measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) require faithful transformation and honest attribution. This input-preservation defect is fixed in the recorded recipe; full admission remains open. [caller-context comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md).

## Notice it early

Compare no-op pass logs, serialized inputs and final objects before crediting a semantic rule. Separate the O2 change from caller-context and no-op-link changes in paired experiments. [caller-context comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md).

Distinguish a semantic repeat assertion from exact artifact-byte equality; inspect the actual difference rather than dropping all metadata from the comparison. This is an inferred review step from the retained varargs test failure, not permission to normalize away source type or linkage changes. [Corrected host control](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

## Related lessons

[Variadic result eligibility](variadic-argument-lowering-pointer-results.md), [IR order reporting](ir-function-order-reporting.md), [debug scope cloning](cloned-retained-debug-scopes.md), [exact cached objects](offline-cache-validity.md).
