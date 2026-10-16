# SQLite control and ordinary workload costs

SQLite uses1024 rows with 128-byte payloads and 256 indexed SQL UPDATE
statements per ordinary transaction. Original/revised stable batches each
perform 16,384 updates in 64 transactions. Batch timers include the driver,
SQLite, journal operations and transaction timing output, excluding final
row audit and protocol waits. Revised/original batch-cost ratios are 0.984–1.002x
across two ordinary guest pairs. [All batch costs](../usefulness/sqlite-batches.csv),
[paired comparisons](../usefulness/sqlite-benefit.csv).

The changed memory predicate receives 0 compiled calls and 0 native calls in stable SQLite batches; the compiled worker has 2 calls across all counted phases. The policy is not exercised in these timed batches, so their timing differences do not demonstrate a benefit from that change.

The same guests also run BusyBox and simple OS benchmarks. Across both
versions and both ordinary pairs, ratios to same-image native are BusyBox
0.967–0.984x, accounting1.270–1.820x, round-robin0.784–1.135x
and pipe1.020–1.038x. [Ratios and sample counts](sqlite-ratios.csv),
[all fixed jobs](sqlite-workloads.csv). Shared-host and loaded-copy variation
remain; no stable per-call compiler penalty or causal scheduling/cache cause
is inferred. Counted-arm timings are separate. The frozen hot kernel bodies
are unchanged; favorable ratios do not supersede earlier slower cohort runs.

Every explicit SQL transaction has a timestamped raw row. [Extracted median,
p99 and maximum](sqlite-transactions.csv) are transaction distributions for
this small driver/database, not per-row kernel costs. Held transactions also
include the controller pause and publication/refusal. No new per-call span
is measured; EV18's warmed-observer +10/0 ns comparison retains its own scope.

This is tmpfs (`statfs` 0x1021994), not a physical disk or a crash-durability
benchmark. SQLite uses its built-in `unix-none` VFS, DELETE journal,
synchronous=NORMAL and 8 MiB mmap limit. The first default WAL setup fails
natively with missing file locking. Full defaults and concurrent database
access remain untested here.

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
