# Switches while one SQLite connection stays open

A SQLite connection persists through a 1,048,576-update stream and six
controlled publications. Each controlled publication occurs after BEGIN
IMMEDIATE and one tentative UPDATE, before COMMIT. The final native code
restoration also occurs inside an open SQL transaction. Ordered row checks,
checksums, integrity checks and a later read-only reopen pass in all six
successful controls. [Events](../usefulness/sqlite-events.csv),
[database outcomes](../safety/sqlite-database.csv).

The three compiled guests make 36 loaded requests during the stream: 33
retargets and three unchanged 1→1 selections following warm-start. Initial
publications occur earlier. Ordinary retarget medians are 19.09/23.29 ms.
[Summary](sqlite-summary.csv), [all requests](sqlite-requests.csv),
[verification and load](sqlite-loads.csv). These are full control-request
latencies including userspace transport, not just entry-write time.

Raw SQL transactions retain begin/end times. [Request overlap](sqlite-overlap.csv)
counts actual stream transactions whose intervals overlap a loaded request.
[Heartbeat intervals](sqlite-disruption.csv) provide another view of concurrent
service. These associations do not establish a causal disruption bound.

The changed memory predicate's call counts and workload limitations are
reported separately. Passing SQL transactions does not prove that every
selected body ran, nor whole-call epochs, old-frame drain, physical code
retirement or general state recovery. Earlier late-limit ENOMEM after code
rollback remains.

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
