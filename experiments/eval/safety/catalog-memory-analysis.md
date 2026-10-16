# Current-image faulty-body refusal and retained application state

Nine primary KVM boots pass 72 fixed jobs, 11,628,288 stream updates,
147,456 warm-up updates, 11,519 COW checks and
216 protection probes. All 36 persistent allocations are freed.
Data/shadow checks pass each block, COW preserves parent data, and page
protections/guards refuse access. All 222 entry-byte checks match.
[Completions](catalog-memory-completions.csv), [checks](catalog-memory-checks.csv),
[access probes](catalog-memory-access.csv).

Twelve primary loads of the actual faulty is_mergeable_anon_vma replacement
refuse with EACCES while healthy compiled code stays selected. Each reaches
its invalid scalar load at BPF instruction10 after nine processed instructions.
The load-helper durations span 12.961–997.437 ms, including preparation,
admission and logging, not isolated verifier time. Healthy workers complete
at least 405,760 updates
wholly in post-refusal windows before the next retarget; minimum per-worker
window lower bound is 512. Counted inactive-copy deltas are zero.
[Refusals](catalog-memory-refusals.csv), [continued work](catalog-memory-refusal-work.csv),
[healthy admissions](catalog-memory-admissions.csv).

An earlier diagnostic compiled boot reused a stale faulty ELF and correctly
failed two expected-EACCES checks: actual ENOENT, KOperation ID39085 absent,
zero processed instructions. It supplies zero scalar-memory rejection credit.
Its eight fixed jobs, 445,696 stream updates and healthy switch/restoration
checks pass; all output remains. The existing C++ tools relocate its retained
prepared IR; only that compiled arm repeats, while the valid native baseline
is kept. [Both initial failures](catalog-memory-initial-attempts.csv),
[diagnostic completion](catalog-memory-diagnostic-completions.csv).
No verifier change or raised budget repairs the stale input.

Stale requests return ESTALE. After six explicit live native restorations,
the same worker PIDs, pointers and data sequences continue, with at least
444,096 updates before STOP; native
controls separately contribute their own continuation. No faulty body executes.
This is code restoration and finite data continuity, not automatic executing-
fault recovery or state inversion. The earlier fragmentation/ENOMEM after
code rollback remains. [Restored work](catalog-memory-restored-work.csv).
Raw: `results/ev-eval-20261016-35/`. [Runner](../catalog_memory_run.py), [reader](../catalog_memory_report.py).
