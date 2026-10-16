# The same allocation continues after refused updates and restoration

The balanced protocol retains one process and libsodium allocation through
every trial, rather than allocating a fresh buffer for each source version.
All 16 KVM guests pass 128 fixed jobs, 33,816,576 guarded updates,
16,640 COW snapshots, 96 expected access faults and 60 entry-byte checks.
Data/shadow checks and child-write COW tests continue across selected versions.
Ready/cleanup child probes test NOACCESS reads, READONLY writes and the trailing
guard; parent data stays intact. Default allocations retain 4 KiB locked until
free; the explicit-unlock control retains 0. After free the selected user page
is unmapped and VmLck is 0. These checks do not establish every allocation
resource's reclamation or security equivalence to locked memory.

Each compiled guest rejects the retained actual faulty memory-function body
once before activation and once while each slot is active. The verifier refuses
its constant-address scalar read with EACCES; no faulty body executes. Two
warm/measured batches finish after each active refusal and before the next
healthy publication. The control writes the refusal receipt before sending
those batch commands; timestamped batch windows exclude any intervening
publication. Exact admission begin/end timestamps are not separately recorded
here. All 24 active refusals are EACCES; their following work totals 786,432
updates and 768 COW snapshots before another publication. Twelve cold actual
faulty-body refusals are separate. [Refusals](balanced-refusals.csv),
[work before next publication](../switching/balanced-refusal-work-order.csv),
[actual active/inactive calls](../coverage/balanced-calls.csv).

Stale requests preserve version 2. Native restoration occurs before the same
allocation performs another 16,384 updates and 16 COW checks, then frees.
Across the 12 compiled guests, this is 196,608 restored-code updates and 192
COW checks on the same allocations.
Later deliberate termination of a sleeping workload repeats code restoration
and fresh BusyBox work passes. The terminated workload is not an executing
replacement fault. [Completions](balanced-completions.csv),
[checks](balanced-checks.csv), [healthy admissions](balanced-admissions.csv),
[permission/guard probes](balanced-access.csv).

This is a finite application and binding differential, not functional
correctness for all inputs, an ownership/lifetime proof or a general inverse
for memory effects. Earlier fragmentation/ENOMEM after memory-code rollback
remains a counterexample. Layout migration, whole-call epochs and physical old
graph retirement remain open. Source bodies, write authority and verifier/JIT
semantics/budgets are unchanged. No scheduler policy is used.

Raw: `results/ev-eval-20261016-29/`.
[Setup and exact scope](../overhead/balanced-analysis.md),
[same-process events](../usefulness/balanced-events.csv).
