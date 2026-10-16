# Concurrent clients pass finite data, COW and protection checks

Six KVM guests pass 60 fixed jobs. Fixed, concurrent and fresh restored-code
commands perform 6,881,280 updates across 420 worker executions. There are
588 COW child processes checking 840 buffers, 1,260 access-fault probes and
420 allocation frees. Data matches the shadow; child writes leave parent data
unchanged. NOACCESS read, READONLY write and trailing-guard probes all receive
SIGSEGV. Selected user pages have no mappings and VmLck is zero after free.
These observations do not prove physical reclamation or whole-kernel state
recovery. [Completions](concurrency-completions.csv), [all checks](concurrency-checks.csv),
[every fault probe](concurrency-access.csv),
[worker data/resources](../usefulness/concurrency-workers.csv).

Each compiled guest rejects the retained actual faulty memory replacement
with EACCES for `R1 invalid mem access 'scalar'` after 9 processed instructions,
while native binding state remains zero. Healthy bodies then admit successfully.
A small constant-address probe is also rejected. These are three cold actual
faulty-body refusals, not new active-body refusal tests; no faulty body executes.
The previous [24 active refusals](balanced-analysis.md) remain separate evidence.
[Healthy admissions](concurrency-admissions.csv),
[publication/rollback outcomes](../switching/concurrency-requests.csv).

All six entry-byte checks match; stale updates fail with ESTALE. Terminating a
sleeping workload restores code, and fresh buffers pass 983,040 updates after
restoration. Fresh work is not an inverse for state created by earlier code.
The earlier [ENOMEM after code rollback](../usefulness/single-user-analysis.md)
remains a counterexample. A single-mm-user snapshot is not an ownership/lifetime
proof; matching finite native outputs is not full functional/security equivalence.
No verifier/JIT, authority or budget change.

Raw: `results/ev-eval-20261016-30/`.
[Setup and partial-native limits](../overhead/concurrency-analysis.md).
