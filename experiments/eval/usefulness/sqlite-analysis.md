# A SQLite control for the ordinary memory-policy proposal

The existing agent proposal changes `is_mergeable_anon_vma` in ordinary
`mm/vma.c`, with no extension hook. Its verified original/revised full-source
bodies are reused and switched through Linux's own callers. This experiment
adds a different application control rather than another protection-loop
replication or a new policy edit.

The client is a small C driver of the installed, unmodified SQLite 3.45.1
library. It maintains 1024 rows with 128-byte payloads, groups 256 indexed updates
per transaction, checks every row at control boundaries, and retains one
connection across live changes. Each successful guest finishes 1,163,271 row
updates in 4551 explicit benchmark transactions, with matching checksums,
integrity checks and a read-only reopen after close. [Method](sqlite-method.csv),
[events](sqlite-events.csv), [batches](sqlite-batches.csv), [comparisons](sqlite-benefit.csv).

Revised/original stable batch-cost ratios are 0.984–1.002x across the ordinary
copies. The changed memory predicate receives 0 compiled calls and 0 native calls in stable SQLite batches; the compiled worker has 2 calls across all counted phases. The policy is not exercised in these timed batches, so their timing differences do not demonstrate a benefit from that change. The earlier 62.0–65.8% protection-record benefit is a
separate workload result and does not establish broad application benefit.

The first native run cannot initialize default file-backed WAL: the retained
kernel lacks file locking. Successful controls explicitly use SQLite's
[built-in unix-none VFS](https://www.sqlite.org/vfs.html) and DELETE journal
with one private connection at a time, on tmpfs. This configuration removes
file-locking requirements only for this control; it is not evidence that
normal or concurrent SQLite works. Database storage is memory-backed; no
physical-disk durability or power-loss claim follows.

The controller and all 272 compiled entries remain the frozen EV19 versions.
The removable counter selects only the worker, avoiding background attribution.
The old record IPC layout is reused with explicit SQL column meanings and
zero COW snapshots. Broad applications, whole-subsystem execution and general
state recovery remain open; earlier fragmentation/ENOMEM remains.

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
