# Same-table data across rejected updates and native restoration

All six guests finish with zero controller errors:192 fixed jobs,6,979,626
transactions,714 fork/COW snapshots and1,659 matching entry-byte snapshots.
All final arenas are released; corresponding record states match native.
Six active faulty admissions return EACCES(-13) at real invalid scalar memory
accesses, while current entry bytes and reported versions remain intact.
Original/revised memory admission processes137/254 instructions with root
JIT extents380/457bytes; the instruction limit stays1,000,000.

Raw: `results/ev-eval-20261016-15/`.
[Guest outcomes](live-record-completions.csv), [checks](live-record-checks.csv),
[admission](live-record-admissions.csv), [active refusals](live-record-refusals.csv),
[restoration states](live-record-recovery.csv).

Every event comes from the same worker PID and arena in its guest. Record
transactions, snapshot counts and checksums agree across separate native and
compiled guests at corresponding protocol points. Full expected-table and
sentinel checks run, snapshot children exercise COW isolation, and cleanup
must release the entire arena. These are bounded functional observations,
not proof of whole-source equivalence or every memory-permission property.

Two real faulty-body admissions per compiled guest occur while an original
or revised resident is active and the client's transaction is open. The verifier
must reach its invalid scalar memory access; negative results alone are not
sufficient. Entry bytes and reported state remain unchanged after refusal.
The controller then publishes another healthy body before the client resumes;
this run does not claim post-refusal calls to the previously retained version
before that subsequent publication. Earlier EV13 after-window calls keep
their own evidence. Cold generic/real memory rejections, invalid/stale requests
and final full native-byte restoration are also retained.

Five VMAs around rollback are expected even in the native control while the
middle page is writable. Closing the transaction merges the data pages, leaving three VMAs including
the two guards. Code restoration alone is not a general state-recovery operation;
the earlier late-limit ENOMEM failure remains valid. Old graphs are retained,
not physically retired. The first report invocation stops on an omitted empty-
list initializer before reading data; original reader/receipt remain in raw.
Only extraction is fixed, with no guest rerun. Verifier/authority semantics,
JIT and budgets remain unchanged on the inherited2,048-subprogram image.
