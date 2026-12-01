# Compiler progress reached a missing state-map setup

A generic compiler rule can clear one source barrier yet expose a loader setup failure before verifier analysis or execution. Missing component-state storage is a concrete dependency, not evidence that the lowered source operation is wrong or admitted.

## What happened

The 2026-10-03 [jiffies effect record](../history/retired-archive/history/retired-experiments/p-planner/jiffies-effect/STATUS.md), archived on 2026-10-10 by [3c7ae718](https://github.com/eunomia-bpf/ebpfos/commit/3c7ae718), measured a matching-image paired BusyBox set: both arms remained 136/1,015 compiled and 21/1,015 admitted. Two functions advanced past missing jiffies BTF. `calc_global_load` then failed because the guest skipped auto-creation of its component .bss map; `calc_global_load_tick` separately reached the stock verifier with a null synthetic rq argument. Raw paired coverage and guest logs are `results/p-jiffies-20261003/`.

These retired helper-route experiments establish neither current source-function execution nor closure completeness. This workstream did not repeat them.

## Root cause

The guest loader recipe omitted the required state map for the newly reachable object. The separate null-entry failure had another cause and must not be merged with it.

## Options and trade-offs

Skipping unsupported state maps simplifies a diagnostic but prevents loading real stateful code. Supplying correct storage in the loader requires actual initializer, sharing and layout semantics; silently privatizing or zeroing shared Linux state is not a repair. A fixture can isolate an operation, but cannot count as the real body/closure. P4/P8 require the compiled runtime to establish its data dependencies; stock admission and execution remain separate, and setup costs were not measured here.

## Decision and rule location

[Design data/loading and Bootstrap](../../docs/design.md) own correct state availability; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns raw failure attribution. The old native helper route is retired and must not be restored to solve a loader failure.

## Notice it early

Inspect the actual ELF’s state dependencies and map-creation logs before interpreting a post-codegen load failure as a verifier or semantic rejection.

## Shared initializer loss, October 14

The [RT load-average group/28 CSVs](../archive/experiments/rt-component-runtime/loadavg-group-analysis.md)
reaches real execution of both originals but exposes a second storage trap.
Function-only LLVM extraction discarded global definitions; weak fixture
definitions masked their absence with zeroes. Separate native and eBPF KVM
controllers both returned zero and agreed, yet an independent initial-state
model rejected `jiffies_64`: zero instead of Linux's 4294892296. Raw failing
pair: `results/rt-loadavg-group-20261014-03/`.

The existing C++ group selector followed by standard global pruning preserves
the strong original definitions and their shared identity. Generated BTF
declarations provide no fallback definitions. A host control now rejects all
four missing source globals at native linkage; the final KVM pair reconstructs
every owned byte and all six global values, including initial state. Raw final:
`results/rt-loadavg-group-20261014-05/`. Native agreement cannot catch a bad
preparation step shared by both arms; retain and check original initializers.

## Related lessons

[shared state extraction](shared-state-extraction.md), [map section relocations](map-section-relocations.md), [source less admissions](source-less-admissions.md), [zero gain probes](zero-gain-probes.md).
