# A missing source-object archive silently changed preparation mode

Normal assembly preparation returned success when its required source-object
archive was absent. It silently substituted linked-image recovery, so a batch
that looked comparable lost relocation and recovery-label context before the
compiler evaluated the same selected functions.

## What happened

On 2026-10-10 [e10f447c1](https://github.com/eunomia-bpf/ebpfos/commit/e10f447c1ae55c8f532f202984d063b2cba4e2e8)
made normal preparation require source objects. The [required-object CSV](../../experiments/p-asm-files/required-objects-20261010.csv)
and [completed assessment](../history/data/p-required-objects-20261010.tar.gz.md)
retain the old control: missing objects returned success and matched explicit
linked-only preparation. The all-120 MC inventory lifted 19 bodies against
29 with restored source objects; both retain 47 aliases. Normal old/new
catalogs are identical when the input is supplied. Later ABI, frame,
relocation, fault and instruction barriers remain. Raw:
`results/p-required-objects-20261010.tar.gz`.

Three host controls pass, including missing/empty archives, preservation of
the prior catalog and original-image comparisons. Both prepared overlays pass
LLVM verification. LLVM 18.1.3 and canonical `20261006-2d3e88d9f` inputs are
used in place. No stock load, KVM comparison, executed body, whole-image gain
or speed measurement follows. [Producer report](../../experiments/p-asm-files/BATCH.md),
[source and control patch](https://github.com/eunomia-bpf/ebpfos/commit/e10f447c1ae55c8f532f202984d063b2cba4e2e8).

## Root cause

The [October 11 input recovery/CSV](../history/wk-runs/wk-20261011T114649Z-source-input-recovery.md)
records a later missing archive at the first fresh L1 preparation. All 29
assembled objects survived in their content-addressed store. Recovering that
exact 496,016-byte set into a 41,290-byte durable canonical archive, outside
historical `results/`, restores all 66 source matches and a byte-identical
catalog. No IR, BTF or image was copied and no linked-only fallback used.
The preparer's empty-archive control also exposed an uncaught ValueError
returning 1 instead of the expected argument error 2; reporting that error
through argparse retains the prior catalog. Three host controls and the
196-test WK suite pass. Raw
`results/wk-20261011T114649Z/source-input-recovery/` retains the initial failed
control, final logs, object hashes and catalog comparison. New-image admission
remains unmeasured; the separate watcher-key trap explains the repeated attempts.

P's [current integration/CSVs](../../experiments/p-asm-files/wk-integration-115921-20261011.md)
checks the resulting actual WK `115921` MC run: all 66 source matches and 120
selected extents survive, with the preceding 35 definitions/47 aliases/38
unavailable statuses unchanged. Two extracted REP helpers now have scalar
returns and compile through that run's saved pipeline at 160/169 instructions.
The full batch, admission and fault/REP-loop execution remain pending;
preserving input context is not itself an admission gain. Raw
`results/p-wk-integration-115921-20261011.tar.gz` retains the actual preparation
logs, selected inputs/outputs and frozen-plugin host controls.

An archive-existence condition controlled whether to restore source objects;
absence skipped restoration without failing or declaring a mode change.
Preparation wrote its catalog before discovering an empty object archive.
The repair checks the required input first, rejects archives with no matching
objects and writes the catalog after restoration/tool preparation succeeds.
[Actual preparer patch](https://github.com/eunomia-bpf/ebpfos/commit/e10f447c1ae55c8f532f202984d063b2cba4e2e8).
This fallback is distinct from the cleanup that removed the objects; its
success status obscured that loss.

## Options and trade-offs

Silent fallback keeps an experiment running cheaply but changes its subject
and can misattribute missing metadata to an unsupported Linux instruction.
Keeping the full build preserves context at substantial shared-disk cost.
Retaining needed compressed objects, or choosing an explicit object build
with the C++ rebind reader, preserves source context at preparation and
input-retention effort. Explicit `--linked-only` remains useful for diagnostics
with independently justified linked extents; it does not promise the same
source metadata. Failing normal preparation costs availability but catches
this observed comparison error without adding a generic identity gate.
No option changes stock verifier acceptance or budgets; supplied context still
leaves real type, ABI and frame failures. These are trade-offs inferred from
the controls, consistent with P2/P4/P9's source-faithful compiler and shared
input policy. Runtime performance is unmeasured.

## Decision and rule location

[prepare-batch.py](../../experiments/p-asm-files/prepare-batch.py) requires its
archive unless an explicit object build or linked-only diagnostic is chosen.
[Host controls](../../experiments/p-asm-files/test_prepare_batch.py) retain
the prior catalog on the two observed preparation errors. [Design Compilation
and Measurement](../design.md) own real inputs and comparable batches;
[AGENTS.md](../../AGENTS.md) owns disk and execution evidence. This orchestration
repair supplies inputs to the C++ lifter, not generated product semantics.

## Notice it early

Make the selected preparation mode explicit and inspect actual object matches
before interpreting compiler totals. Compare missing and empty archives with
the supplied-input control, including whether failure replaced the previous
catalog. Keep definitions, emitted objects, named admissions and executions
separate. [Control data](../../experiments/p-asm-files/required-objects-20261010.csv).

## Related lessons

[Linked bytes lost relocation context](linked-instructions-lost-relocation-context.md),
[cleanup removed a live input](cleanup-external-document-consumers.md),
[live generated input changed a frozen replay](frozen-replay-used-live-assembly-catalog.md),
[partial source inventory](partial-source-inventory-compilation.md).
