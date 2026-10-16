# Scoped execution during a SQLite workload

The existing 272 entries are installed in compiled guests. The counted pair
selects only the `ev-sqlite` worker through a removable fentry observer; it
excludes the controller, BusyBox and background tasks. During worker windows covering SQL batches, final validation, maps reads
and IPC, 30 compiled entries are observed. [Entries](sqlite-entries.csv),
[module counts](sqlite-modules.csv), [actual calls](sqlite-calls.csv),
[observer misses](sqlite-misses.csv). The native/compiled pair has 816 successful
fentry attachments. Plain guests have no removable entry counter.

The changed memory predicate receives 0 compiled calls and 0 native calls in stable SQLite batches; the compiled worker has 2 calls across all counted phases. The policy is not exercised in these timed batches, so their timing differences do not demonstrate a benefit from that change.

The worker-specific scope differs from prior record-job windows that included
control and background activity. Counts are not an admission delta or evidence
that previously observed functions stopped working. Observed scheduler/time
functions support this workload. The filesystem entries `inode_just_drop`
and `vfs_statx_path` each receive 192 calls per compiled version across three
stable batches. Their observation includes the worker's validation and IPC.
Only functions receiving real calls get execution credit. No whole-subsystem closure or
complete filesystem coverage follows from these selected entries.

The normal SQLite/WAL attempt fails in the native image before a worker
reports ready. It gets no compiled-execution credit. Successful controls use
SQLite's built-in `unix-none` VFS with one private connection at a time.
[Setup and constraints](../usefulness/sqlite-analysis.md).

Raw: `results/ev-eval-20261016-20/`. Seven real KVM guests: one default
native setup refusal and six successful constrained controls. Successful arms
use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC
readbacks. Kernel code uses Clang/LLD 18.1.3; the C client uses GCC 13.3.0.
SQLite 3.45.1 is the installed unmodified library (Ubuntu 3.45.1-1ubuntu2.5);
its public header is from 3.45.1-1ubuntu2.8. Both expose the 3.45.1 C API. Actual binary/library/header
inputs are retained. Frozen EV19 controller and 272 compiled entries are reused.
The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
stay unchanged; no verifier/JIT/authority change or whole-image batch runs.
This remains partial native Linux with the open native boundary.
