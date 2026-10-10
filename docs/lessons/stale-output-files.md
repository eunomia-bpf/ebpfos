# Reused output directories retained an obsolete optional report

A runner using an existing output directory can leave a previous optional file behind when the new invocation has no corresponding input.

## What happened

The 2026-10-05 [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) records removal of stale `candidate-opcodes.tsv` when optional input is absent. Raw `results/q-kop-stale-report-20261005/` contains twenty host controls. The original lesson identifies this as reporting behavior, not a compiler or KVM admission gain.

## Root cause

Inference: output validity was tied to file existence rather than the current invocation’s actual inputs. Directory reuse preserved an old measurement artifact.

## Options and trade-offs

Always creating new directories reduces stale risk but adds disk/output overhead. Reusing directories is efficient if optional outputs are explicitly removed when not produced. Broad deletion risks unrelated or other-lane files. Removing only owned stale outputs is low effort, preserves current source/stock results and fits honest measurement without a new admission gate.

## Decision and rule location

[AGENTS.md evidence and shared-checkout rules](../../AGENTS.md) require honest output and protect others’ files; the C++ report emitter owns this specific deletion behavior.

## Notice it early

Run once with optional input and again without it in the same directory. Assert the old optional report is absent rather than silently selecting it.

## Related lessons

[report field quoting](report-field-quoting.md), [disk pressure](disk-pressure.md), [offline cache validity](offline-cache-validity.md).
