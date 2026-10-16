# Protected-record data and COW across original and revised decisions

All six KVM guests finish with zero controller errors:240 fixed jobs,
288 record cases,2,304 checked fork/COW snapshots and4,718,592 transactions.
All1,632 entry-byte snapshots match. Every arena is released, all case
checksums match native/original/revised execution, and sentinels remain intact.
Each of the three compiled guests rejects the real scalar-memory bug before
publication. Original/revised admission processes137/254 instructions with
root JIT extents380/457bytes; the million-instruction limit is unchanged.

Raw: `results/ev-eval-20261016-14/`. Every completed record case checks its
full table against the expected values, preserves the left/right sentinels,
and releases its arena. Snapshot children verify inherited data then mutate a
private writable page; the parent verifies COW isolation after wait. Across
native/original/revised runs, each case's final checksum must match. These
are bounded functional checks, not a proof of source equivalence or all memory
permissions. [Guests](records-completions.csv), [checks](records-checks.csv),
[memory admissions](records-admissions.csv),
[per-case data](../usefulness/records-samples.csv).

Each compiled guest also refuses the correctly relocated faulty real body
for invalid scalar memory access before publication, refuses generic bad
memory code and invalid/stale manager requests, and restores native entry
bytes. The earlier six active scalar-memory refusals keep their EV13 scope;
they are not rerun or relabelled as record-specific refusals here. New source
counters bracket ordinary record jobs in separate observed guests.

The first record reader stops on an incorrect assumed VMA range, because
this workload counts both guard regions. The original reader and stop receipt
are retained, and only postprocessing is corrected. No execution is repeated
to select preferred data. Code rollback still does not undo existing retained
VMAs; earlier ENOMEM failures after a late limit change remain valid. No new
verifier semantics, authority, JIT or budget is introduced. This image remains
partial native Linux with its inherited2,048-subprogram cap and unchanged
million-instruction limit.
