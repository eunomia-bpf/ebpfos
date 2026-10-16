# The ordinary memory policy continues working after rejection

The existing agent proposal changes `is_mergeable_anon_vma` in ordinary
`mm/vma.c`, which has no existing extension hook. Its complete-source original
and revised bodies run through Linux's own callers. The conservative revised
condition defers selected shared-anon_vma merges for a single-mm-user snapshot,
map_count below 128 and more than 16 slots of headroom. This repeats that
proposal rather than introducing a new edit or using scheduler hooks.

One process and arena per guest survive a 1,048,576-transaction stream,
controlled publications, two refusals with application work before healthy
publication, native code restoration and cleanup. Three native controls run
the same operations. Each guest finishes 1,196,041 transactions and 153 fork/COW
snapshots; checksums match across native and compiled worlds.
[All events](refusal-events.csv), [post-refusal operations](refusal-survivor-records.csv),
[batch costs](refusal-batches.csv), [benefit](refusal-benefit.csv).

Stable ordinary batch cost falls 62.0–65.8% from original to revised.
These batches include updates, validation and fork snapshots, excluding
protocol waits, initial allocation and teardown. Post-refusal batches are
reported separately and do not supply this stable-batch benefit. The earlier
complete-lifetime protected-record result and native changed-policy oracle
remain separate; the updated protocol changes run history and is not a causal
compiler optimization comparison with earlier experiments.

The new safety evidence is narrower and stronger than outcome-only survival:
while faulty candidates are rejected, active memory bodies keep receiving
real calls and record updates succeed before any healthy publication. This
synthetic record application is not a broad application benchmark. Extra
VMAs, the mm_users snapshot's limited meaning, and earlier late-limit ENOMEM
after code rollback remain. Restoring code is not a general inverse for state.

Raw: `results/ev-eval-20261016-19/`. Six serial KVM guests use the same
retained Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs/2 GiB and actual
TSC readbacks. The controller is rebuilt from frozen EV16 runtime sources,
changing only the evaluation protocol; all 272 compiled bodies, manager,
counters and the C record worker are retained executed inputs. The original
and revised memory bodies are the complete-source EV16 outputs. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged.
No verifier semantics, JIT, budget or authority change. This remains partial
native Linux, not a whole compiled subsystem or eBPF kernel.
