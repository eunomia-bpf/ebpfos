# Repeated call sites were counted as one imported target

Distinct callees, emitted call sites and executed calls are different quantities. Counting each callee once undercounts repeated sites, while calling a static site count runtime dependence overstates what a load-only experiment observed.

## What happened

On 2026-10-04 [0679b774](https://github.com/eunomia-bpf/ebpfos/commit/0679b774) recorded the native-cut experiment and corrected coverage that collapsed repeated sites for one target. The [complete cut record](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/archive/experiments/u-imports/CLOSURE-CUT.md) says 257 rows were recounted from `arena_abi.log`, preserving the original coverage. The 855 compiled objects included 733 with native-dispatch sites, 3,428 sites total; 64 of the 140 stock-admitted objects contained 266 sites. The cut had 3,230 distinct import candidates, a separate inventory. Raw: `results/u-closure-20261004/canonical-cut/{native-call-sites.tsv,coverage-before-site-recount.tsv}` and the per-root lowering logs. Nine real four-vCPU KVM batches loaded the cut, but no composed workload or dynamic native-call count was measured.

## Root cause

The report directly identifies deduplication by target in a counter intended to describe sites. Inference: an import-set representation was reused for a call-occurrence metric without preserving multiplicity.

## Options and trade-offs

A unique-target set is compact and useful for symbol resolution, but does not measure call-site multiplicity. Counting emitted sites costs report work and shows static dependencies; it still cannot reveal how frequently or whether a branch executes. Reading actual invocation counters during a matched workload costs instrumentation and requires reporting its overhead and window. Neither static counts nor admitted-name projections establish Linux equivalence or executed closure. Today's design compiles the runtime and all kernel code except instruction KOperations; the historical native cut is retired. Reducing a static inventory alone establishes no verifier or performance improvement.

## Decision and rule location

The report separated `native_imports` (distinct targets), `native_calls` (emitted sites), and workload observations. [Design Measurement](../../docs/design.md) owns actual compiled execution and native comparisons; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest raw evidence. No product counter or admission gate is added by this reporting correction.

## Notice it early

Use one function with two calls to the same callee and one branch that never executes. Check that target count, site count and observed invocation count report their different meanings.
