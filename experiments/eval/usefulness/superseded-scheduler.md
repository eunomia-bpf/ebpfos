# Superseded scheduler experiment

The maintainer directed usefulness to ordinary code without an existing
extension hook, explicitly excluding the scheduler. The current target is
`is_mergeable_anon_vma`, an already linked memory-management function. The
scheduler experiment below is historical diagnostic evidence, not an answer
to the revised usefulness question.

Raw output is retained in `results/ev-eval-20261016-03/`. Six focused KVM
controller arms completed: separate native/compiled pairs for a pilot, a
deadline-store observation, and one repetition. Each selected 200 functions;
compiled arms installed them at their original entries. All six controller
summaries report zero errors and exit zero. The requested three-repetition
cohort has only one complete pair; no result is inferred for the remaining
repetitions. [Small completion extract](superseded-scheduler.csv).

The proposed change reduced the initial virtual-deadline increment in
`place_entity` from half a slice to an eighth. A removable return observer
recorded the expected old/new increments. The workload measured 256 forks
with three background CPU workers. These data do not establish a benefit
for ordinary kernel code without hooks, and no scheduler experiment is
continued after the maintainer's instruction. Existing accounting and
compiler results remain separately reported in their original analyses.

The initial source-location transformation attempt found no matching
instruction and stopped; the corrected attempt used the conditional
operation's actual debug location. Both diagnostics are retained. Executed
prototype source is in `superseded-source.tar.gz` and each completed group's
`executed-source.tar.gz`; the uncommitted scheduler-specific evaluator code
has been removed from the active experiment. Kernel/verifier identities and
the inherited 2,048-subprogram-cap limitation are unchanged from the earlier
evaluation cohorts. This is partially replaced native Linux, not a complete
compiled kernel.

After analysis commit `4f687258e` was pushed, the owned build tree was
removed. [Cleanup extract](superseded-cleanup.csv). Executed tools, source IR,
variant and manifests remain in raw `executed-tools.tar.gz`; all archived
members were byte-checked. Completed guest logs and source archives remain.
No borrowed input or other workstream’s build was removed.
