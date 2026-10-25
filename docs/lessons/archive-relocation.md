# Archiving runners can break repository lookup

The recorded failure or scope limit shows why archiving runners can break repository lookup.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Fixed-depth parent lookups point into `docs/history/` after relocation; aliases do not help when a runner resolves its path or changes to its physical directory.
Retained runners now locate the repository by `AGENTS.md` / git; canonical inputs and original commands remain at their existing paths.
Evidence: `results/docs-archive-root-20261010.tar.gz` (six old/new-path controls; no census or KVM run); relocation rule: `AGENTS.md`, Git workflow.

## Root cause

Relocation changed the meaning of fixed-depth repository lookup.

## Options and trade-offs

Keeping physical-path assumptions is cheap but breaks archived launchers. Searching for the repository marker costs a small startup lookup and preserves original input locations without copies or altered compiler semantics. Historical scripts are diagnostics, not restored product paths.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Compressed evidence links

On 2026-10-10, raw-directory compression also broke front-page evidence links.
The completed WK summary and both core-size controls remained in their
`.tar.gz` archives. The WK member `wk-20261009T212020Z/summary.json.gz`
still records 13,893 compiled, 2,829 admitted and 2,602 closure-complete;
no result changed. The [core report](../../experiments/proto/archive/native-abi/core-verifier-size/README.md)
now links its retained archives, including the explicitly invalid earlier
selection. [Repair audit](../../results/docs-cleanup-core-evidence-links-20261010.tar.gz)
retains the old/new page and archive member checks.

The [M2 reader](../../experiments/m2-busybox-set/join_wk.py) already resolves
missing directory names to retained archives and streams members. Original
commands continue to work without expanding raw outputs or copying canonical
inputs. This follow-up repaired navigation; no compiler or KVM run occurred.

On 2026-10-10 the H1 consolidation check found a newly published [data report](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.md) copied links from an archived lessons index verbatim. Those relative targets now resolved below the data-report directory, and one target named a deleted detailed DMTCP lesson. The report had been published by [b1302b2c](https://github.com/eunomia-bpf/ebpfos/commit/b1302b2c6146ee87fbb6046edec60542fac96bd3). Current lesson links now use the report's actual relative base; the consolidated item links its [immutable original](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/dmtcp-shared-result-mapping.md). The [existing CSV](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.001.csv) retains the original extracted strings unchanged. No raw output was created, deleted or rerun for this navigation repair.

Relocated source excerpts can contain meaningful historical text and unusable live navigation at once. Updating rendered targets costs a small documentation change; retaining immutable originals preserves the old evidence without recreating retired files. Treating every copied relative URL as current breaks navigation, while changing the extracted source records would alter the archival observation. This repair affects report readability, not source semantics, verifier admission or performance; [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns preservation of the actual observations.

The same presentation defect recurred in the [reader refresh c5904522](https://github.com/eunomia-bpf/ebpfos/commit/c59045221), after [a69ec0f1](https://github.com/eunomia-bpf/ebpfos/commit/a69ec0f19) had repaired it. The regenerated report again copied the four relative lesson targets, including the consolidated DMTCP item. The H1 committed-link check caught the recurrence; the rendered links were repaired again, and the adjacent CSV's bytes were checked unchanged. Inference: regenerating a report from historical extracted strings can undo a presentation-only repair, so refreshed rendered links need resolving from their actual directory. This remains a navigation fix, with no new execution, data collection or compiler policy. [Affected report](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.md).

## Notice it early

Run both original and archived paths; check resolved working directory before touching outputs.

## Related lessons

[transitional removal](transitional-removal.md), [canonical inputs tmp](canonical-inputs-tmp.md).

Check copied index links from the report's actual directory, including targets consolidated after the source snapshot. Keep the source extract intact while fixing presentation links. [Observed report](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.md), [consolidation mapping](../history/before-2026-10-consolidation.csv).

## Themed prototype archive, 2026-10-17

The [repository organization record](../repo-layout.md) relocates 711 reviewed
S/N prototypes. Checking directory existence and Python syntax alone misses
cross-theme sibling references, relative C++ includes and copied-source
snapshots. The retained sources now discover the repository marker, keep
snapshot directories aligned with repository-relative includes, and refer to
neighboring fixtures in their actual theme. Historical evidence strings retain
the old source coordinates. The same record reports host navigation, include,
root and snapshot checks; no prototype execution or KVM result follows.

## Runtime source organization, 2026-10-25

The [runtime move](../../experiments/org-20261025/runtime/analysis.md) caught a path collision: `runtime/compiled` names both source and a guest-output directory, and `runtime/compiled-entry-drain` occurs inside an archived prototype path. A broad directory replacement changed receipt lookup; the source-handoff control caught it before commit. Source paths now follow the move while recorded result paths and explicit historical Git lookups retain their original coordinates. Relative includes and repository-root lookups are checked with the moved controls. This is the same relocation problem, without a new compiler or admission rule.
