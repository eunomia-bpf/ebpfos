# Count the selected body in each balanced batch

Only the already-linked ordinary memory entry `is_mergeable_anon_vma` is
selected. The policy comparison uses the existing complete-source original
and agent-revised bodies. The unchanged-body control uses the original ELF
and field table for both independently loaded copies. This adds no new function,
admission or whole-subsystem coverage; other kernel code stays native.

Counted guests observe the exact named parent `ev-sodium` with retained
removable fentry programs. COW writers and fault children have separate names;
controller/background work is excluded. Every warm, measured and restored-native
batch has a before/after count snapshot. Counts cover the batch command and
its reporting boundaries, including snapshots and protection-state sampling,
not just the timed update loop. [Every snapshot](balanced-calls.csv),
[all phases](balanced-hits.csv), [recursion misses](balanced-misses.csv).

Default locked batches receive zero selected-entry calls. Explicit-unlock
batches before restoration receive 32,802 calls to the active compiled slot
and zero to its inactive copy, for both the policy and unchanged-body controls.
This includes both batches immediately following each active faulty-body
refusal. The source function is actually exercised in the unlocked comparison;
zero-hit locked work establishes application continuation, not predicate use.

The compiled-only probes do not follow native execution after restoration;
zero counts in those final batches must not be read as an unused native path.
Native prefix checks and the same application's work are separate observations.
No source arguments, Boolean returns or per-call time are measured here.
The earlier input/return-regime and per-call studies retain their own scopes.

Raw: `results/ev-eval-20261016-29/`.
[Image and methods](../overhead/balanced-analysis.md),
[conditional usefulness](../usefulness/balanced-analysis.md).
