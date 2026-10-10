# Experiment caches had to retain the actual stock evidence

An offline compiler/admission cache can save substantial repeated work, but must not reuse a verdict after the loaded code, real callees, verifier image or measurement protocol changed.

## What happened

[6243b3af](https://github.com/eunomia-bpf/ebpfos/commit/6243b3af), 2026-10-09, adds content-based stage and stock-load reuse. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records keys over actual inputs/binaries, real loaded ELF, image/BTF, loader and protocol; failed transient preparations are not reused. It preserves complete cached raw triplets and audits named successes and closure fixed points. Earlier shared-input changes in [canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) invalidated 71 retry cases before codegen.

On 2026-10-10, a bounded control replayed 12 already prepared entries from the active `001808` snapshot: four closed leaves, four closed groups with real callees, and four open dependency graphs. The existing `assemble_all` workflow took 1.584 seconds with two workers, made zero compiler or KVM calls, and reproduced all 12 loaded ELF objects byte for byte. The control made any compiler cache miss fail immediately. [Measured objects/operations](../../results/wk-cache-preparation-controls-20261010/result.json.gz) and [compressed reproduction script](../../results/wk-cache-preparation-controls-20261010/control.py.gz) retain the evidence. This establishes reuse for those preparations; whole-image timing after a pass change still requires the queued replay. Generated control objects and intermediate units were removed.

A subsequent 512-entry stock checkpoint ran during full load preparation, using the same frozen load objects, image/BTF and loader. Its 494 cacheable raw triplets have independently checked parent-compatible object keys; 18 `ENOSPC` records remain uncached. [Checkpoint/audit](../../results/wk-early-stock-20261010T0144/summary.json.gz). Scoped blocker reporting now selects caller roots while retaining the full compilation inventory, so a compiled callee outside the cohort is not mislabeled missing. The regression test verifies that distinction; the full-report path is unchanged.

## Root cause

The compiler-change watcher had a separate omission: `build_all` compiled `tools/ownership/btf_model.cpp` into the real linker, and Clang's dependency output included its header, but `source_key` scanned only componentizer C++/headers and WK Python. Changing either ownership file alone therefore never reached the correctly keyed build/preparation cache. The watcher now hashes both used files. A regression changes each independently and verifies unrelated prose leaves the key unchanged; all 72 WK tests pass. [Actual Clang dependency output and omitted input paths](../../results/wk-watcher-input-control-20261010/result.json.gz) retain the host-only evidence. This repair does not change the active frozen batch, stock semantics or measured admission counts; it takes effect on watcher reload.

Inference: recipe labels or previous idiom matches would miss changed applicability or real dependency bodies. This is a reuse design risk addressed by the recorded cache, not a claim that every wrong-key scenario occurred.

## Options and trade-offs

No cache is simple but repeats parsing, codegen and guests at high resource cost. Label-based reuse is cheap and can misattribute stale results. Actual-input reuse with retained raw evidence costs hashing/storage and invalidation work, fits P9, and does not change stock verification. This is an offline experiment cache; a private runtime code cache remains prohibited. Benchmark speedups need actual operations/times, not cache-hit counts alone.

## Decision and rule location

[Design Measurement](../design.md) reuses unchanged content; [AGENTS.md](../../AGENTS.md) excludes a project-specific runtime code cache and redundant provenance gates.

## Notice it early

Change a pass, callee, image or log protocol independently and confirm only valid unchanged evidence is reused. Missing/killed outputs stay missing until measured.

## Related lessons

[python main module state](python-main-module-state.md), [report timing page budget](report-timing-page-budget.md), [guest output attribution](guest-output-attribution.md), [stale output files](stale-output-files.md), [duplicate image batches](duplicate-image-batches.md).
