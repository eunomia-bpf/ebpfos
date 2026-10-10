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
no result changed. The [core report](../../experiments/proto/core-verifier-size/README.md)
now links its retained archives, including the explicitly invalid earlier
selection. [Repair audit](../../results/docs-cleanup-core-evidence-links-20261010.tar.gz)
retains the old/new page and archive member checks.

The [M2 reader](../../experiments/m2-busybox-set/join_wk.py) already resolves
missing directory names to retained archives and streams members. Original
commands continue to work without expanding raw outputs or copying canonical
inputs. This follow-up repaired navigation; no compiler or KVM run occurred.

## Notice it early

Run both original and archived paths; check resolved working directory before touching outputs.

## Related lessons

[transitional removal](transitional-removal.md), [canonical inputs tmp](canonical-inputs-tmp.md).
