# The MC-index extract expected the wrong function-name key

A result extractor can fail despite a completed compiler query when it reads a field name from a different report shape. Such a failure must stay separate from the measured compiler outcome.

## What happened

The 2026-10-10 [MC-index publication](https://github.com/eunomia-bpf/ebpfos/commit/9649df012af40acf54b0f7026697393e87e33db3) retains `reproduction.txt`: the first CSV extraction used `name` instead of `function` and failed before writing any file. The corrected extraction validates the observed report keys; the [published CSV](../../experiments/p-asm-files/mc-index-20261010.csv) retains unchanged overlays and zero new bodies/variants. Raw `results/p-mc-index-20261010.tar.gz` and [archive analysis](../history/data/p-mc-index-20261010.tar.gz.md). The reproduction note is the evidence for this extraction failure; no independent traceback or guest failure is claimed here.

## Root cause

The extractor expected a key the actual report did not use. This is a reporting-schema mismatch, distinct from the earlier absent linker-map input and from unresolved entry registers.

## Options and trade-offs

Reading the actual writer/report shape and using its field is a small orchestration correction, with no Linux or verifier effect. Silently accepting alternative keys can hide a different report or lose rows; regenerating compiler output is unnecessary when its saved report is available. Preserve the failed extraction and committed small CSV rather than turning extraction success into execution credit. This fits [Design Measurement](../../docs/design.md); no runtime performance improvement follows.

## Decision and rule location

The corrected extract is published beside its analysis. [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns the small-data requirement; this records the observed bug without adding a product schema gate.

## Notice it early

Inspect the report's actual row keys before extracting them, then compare the selected output rows with the report. Keep zero emitted CSV files on failure distinct from a valid zero-result table.

## Related lessons

[Headerless tables](headerless-result-tables.md), [wrong linker-map input](probe-used-nonexistent-linker-map.md), [incomplete caller index](incomplete-native-caller-index.md).
