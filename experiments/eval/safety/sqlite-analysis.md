# SQL state and admission outcomes across live changes

One native default/WAL guest fails setup with `database is locked`; its
controller exits8 without a successful summary. The retained image config
has FILE_LOCKING disabled. Its original no-file-locking fcntl_setlk stub
returns EACCES, consistent with this refusal; no compiler/verifier cause is
assigned. The failure, initial C source, binary, commands and raw output stay
under `initial-default-wal/`. [All guest outcomes](sqlite-completions.csv).

Six controls with an explicitly configured private connection complete
192 fixed jobs, 6,979,626 SQL row updates in 27,306 explicit benchmark
transactions after setup, and 1,659 entry-byte comparisons. Every sampled
phase audits all 1024 rows and payload lengths. Integrity checks, closing then
read-only reopening the database, and removal of all database files pass.
[Database results](sqlite-database.csv), [checks](sqlite-checks.csv).

Three cold and six active faulty-body admissions reject scalar memory access.
During active refusals a SQL transaction is already open; a healthy
publication occurs before COMMIT. This establishes survival of the combined
refusal/publication protocol, not additional SQLite work on the old version
between them. The stronger isolated post-refusal execution evidence remains
in EV19. [Active refusals](sqlite-refusals.csv), [root extents](sqlite-admissions.csv).

No COW snapshot check is performed. The old evaluation wire layout is reused:
its transaction field carries row updates, arena field the connection
identity, snapshots is always zero, and cleanup remaining counts database
files. New CSV columns use these SQL meanings. SQLite's built-in `unix-none`
VFS disables locking; the test owns exactly one connection at a time. It does
not establish concurrent-access safety or crash/power-loss durability.

Guest statfs 0x1021994 establishes tmpfs, correcting the initial host recipe's
ramfs description. No guest or timing is rerun for that reporting correction.
Earlier fragmentation/ENOMEM after restoring native code remains outside this
bounded database check; no general state inverse or old-frame drain is proved.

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
