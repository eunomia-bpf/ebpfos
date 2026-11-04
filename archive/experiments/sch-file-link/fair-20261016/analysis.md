# fair.c through the existing compiler and linker

**fair.c15/87 linked in place (+2), scheduler153/827;194 active together.**
The new original entries are `migrate_task_rq_fair` and `task_dead_fair`.
[Every file](files.csv), [all827 originals and actual loader verdicts](functions.csv).
Core remains74/331, rt3/42, deadline11/76. No file is complete.

Raw: `results/sch-fair-20261016-01/`. The current WK checkpoint has85/87
compiled fair.c originals. All72 compiled, unlinked bodies are prepared with
the existing typed storage, native binding, late NULL-use checks, closure/ABI
audits and on-demand linker. Fifteen emit candidates;13 refuse loading and
two link. [Preparation causes](preparation-causes.csv). Source units, image,
compiler plugins and verifier budgets are unchanged; no whole-image batch,
new native interface or kernel rebuild is run.

Three owned four-vCPU/2GB KVM guests use separate native Linux, positive
activation and forced workload failure. Both compiled arms retain192 old
links, install the two new entries and restore194, with zero controller and
cold-link errors. [Arm counts](arms.csv), [every entry-byte observation](entry-bytes.csv).
All25 positive and23 forced-failure complete workload blocks match the
separate native arm's2 blocks. Positive includes2 final-cohort blocks;
forced failure has25 partial bytes without complete-block credit.
[Workload](workload.csv). Source-specific execution hits, return/state
differentials and per-call timing remain unmeasured. The existing single
entry JMP and historical2,048-subprogram image configuration stay unchanged.

Three pointer-return selectors retain L1's actual result-ABI refusal. Other
verifier failures retain object lifetime, list/container bounds, callback
types, cpumask offsets and writable pointer obligations. In particular,
`init_entity_runnable_average` writes8 bytes over a4-byte field plus padding;
the verifier rejects it, and dropping padding writes would change the
source memset. `fair_server_init` has loader rc-2 and no verifier text; no
cause or verifier verdict is inferred for it. P/SC retain25 source/native
prototype relocation failures; these are not admissions. Exact tails remain
in the function extract and raw logs for U/V/P/SC.

`current-functions.json.gz` retains the194-entry handoff; the two new
ELF/field-table/final-IR triples are under `artifacts/`, and `inputs.zip`
retains all72 replay inputs and15 emitted products. `../retain.py` performs
this packaging without changing code or executing programs.
