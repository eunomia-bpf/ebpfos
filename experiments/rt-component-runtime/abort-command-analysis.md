# A migration command must own recovery before it validates its token

An abort already inside the old runtime could undo a newer migration. The
separate native and compiled KVM counterexample holds an abort after token 51
has been validated. A second abort finishes, releases the inventory writer,
and lets a new begin obtain token 53 in the same domain. The held call resumes,
rolls back the new journal, marks the new cursor aborted, and releases its
writer. Both guests record this failure. The repaired product C reserves the
abort or publication command before validating the retained token. The primary
pair and the actual manager-replacement pair pass with that repair.

This continues the [pending-input layout handoff](pending-handoff-analysis.md)
on `pcpu_block_update`, the original allocator accounting body with two exports
per separately loaded component object. Four explicitly owned CPU cells change
from 32 to 40 bytes each. Source bodies, direct calls, BTF-generated migration,
entry registration inverses, accepted inputs and descriptor retirement remain
the previously measured paths. The counterexample and scheduling hold concern
runtime recovery, not a replacement allocator algorithm.

The transaction's odd inventory generation reserves admission and holder
membership throughout copying. It does not by itself distinguish two commands
that have both validated that generation. `runtime/link/compiled/migration.c` now
atomically changes the existing cursor phase from copying to aborting or
publishing, then checks the command's retained token, inventory generation,
retiring version and closed binding. Taking the phase before checking the token
also handles a delayed command encountering a new copying transaction: it
releases only its command claim after the token check refuses. Competing abort
and publish return `-EBUSY` while a command owns the journal. Begin still refuses
while the inventory writer remains reserved.

Successful abort records its error and releases the writer using its retained
argument token. A failed inverse returns the command phase to copying while
retaining the transaction writer for repair and retry. Incomplete publication
returns `-EAGAIN` and releases only its command claim. Publication failure runs
the inverse within the publisher's owned command; it does not re-enter the
public abort API and expose the journal to another command. The original phase
values and record widths remain unchanged. Copy stores and cursor advance still
require the serialized owner. Old-protocol calls must finish before adopting
this protocol; the measured manager replacement uses the fixed protocol in
both versions.

The diagnostic holds the actual abort API after command ownership and token
validation. It is bounded and enabled only by
`EBPFOS_TEST_MIGRATION_ABORT_HOLD`; production builds omit the hook and hold
storage. Native test variants share the same hold storage. Compiled requests
use the real syscall test interface and their private context reply. During
actual manager replacement, the independent compiled owner records the held
abort as an executing call in slot 1 until the call returns. Existing manager
segments use slot 0. `migration_abort_legacy.c` contains the historical C
algorithm solely to reproduce the failure; it is never a runtime fallback.

The successful runs use the retained L1 image in place,
`.build/p-native-source-prototypes-20261013/image`, SHA-256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, Linux
7.1.8 #6 SMP PREEMPT. Clang and LLD are 18.1.3. Each guest has four CPUs and
1 GiB; native Linux runs in a separate guest. Compiler stages and input snapshots
are retained in each run. Canonical IR, BTF and images were not copied, and no
whole-image compilation batch was run. No compiler, verifier, kernel,
KOperation or native-set entry changes are part of this step.

| KVM pair | Inputs / original calls per guest | Held abort cases per guest | Result |
| --- | ---: | ---: | --- |
| `rt-abort-command-unsafe-20261013-03` | 2 / 4 before the counterexample | 1 | Old token 51 aborts new token 53; expected diagnostic exit 12 |
| `rt-abort-command-20261013-02` | 168 / 336 | 8 | Abort, publish and restart each refuse eight times; zero failures |
| `rt-abort-command-runtime-20261013-01` | 160 / 320 | 8 | Same command refusals; actual manager replacement passes |

In each repaired case the first abort remains inside the API. The second abort
and publication return `-EBUSY`, and restart returns `-EAGAIN`. Complete
transaction bytes, all three accepted input records and both owned storage
arrays remain unchanged across these refusals. Releasing the first call returns
its requested `-EIO`, marks only its own cursor aborted, and advances its own
writer generation to even. Each subsequent cancellation, registration rollback,
layout publication and source call completes. The primary pair retains eight
producer, claim, completion and pending-return races, plus eight pending-input
layout handoffs. The manager regression loads and closes nine actual manager
objects, makes eight replacements, and retains four held source calls and four
saved successful continuations. Its eight held abort calls additionally retain
the actual manager until return.

Extraction checks all 27 primary differential streams: 24 compare complete bytes, while the
three existing producer streams compare their documented acceptance-ticket
projection. The full producer replies and completed-input records still check
each issued ticket. All 26 manager-regression streams compare complete bytes.
Extraction checks 160 complete abort-command records, eight historical-failure
records, 320 pending-input handoff records and 656 completion records across the
successful guests, as well as 36 retained-state comparisons against the previous
primary and manager runs. Original source objects are byte-identical to the
retained provider. Runtime code changes for command ownership; this report does
not assert runtime executable equality with the earlier protocol.

Admission records show 10,654 processed instructions for the primary manager,
11,647 and 11,648 for replacement manager variants, and 1,404 for the independent
owner, all under the unchanged 1,000,000-instruction budget. These fixture managers
include the bounded scheduling diagnostic; these are their actual admission
counts. The deliberately
incomplete second-entry function information remains a verifier rejection and
never publishes. Actual admitted source bodies process 1,055 or 1,057
instructions. The [verifier extract](abort-command-verifier.csv) retains each
identity, verdict and raw log path.

| Median time, ns | Primary native / compiled | Manager regression native / compiled |
| --- | ---: | ---: |
| Component publication | 21,315 / 26,820 | 26,785 / 29,680 |
| Closed admission to component publication | 3,216,570 / 2,160,200 | 2,727,079.5 / 4,755,499.5 |
| Ordinary entry, 128 samples | 292,975 / 322,350 | 356,553.5 / 876,798 |
| Actual manager publication | — | 21,750 / 6,980 |

Publication has eight samples per guest. These observations include test
transport, map reads, records and validation work. They do not establish bare
call cost, zero ordinary-call overhead, or an optimization effect relative to
previous runs. Preparation and retirement timings and ranges remain in the
[measurement extract](abort-command-measurements.csv).

Two earlier counterexample attempts stopped in host builds, before any guest:
`rt-abort-command-unsafe-20261013-01` had a hidden struct tag and an inferred void
lambda result; `rt-abort-command-unsafe-20261013-02` defined hold storage in an
excluded variant branch. The first fixed run,
`rt-abort-command-20261013-01`, passed natively but its compiled controller exited
21 after four original calls. Its admitted manager did not execute the held
abort: the syscall test interface rejects `ctx_out` and copies back through
`ctx_in`. Removing that attribute produced the successful rerun. These attempts
remain distinct in [abort-command-attempts.csv](abort-command-attempts.csv) and
the existing [test execution lesson](../../archive/lessons/test-run-not-execution.md).
The recovery bug updates the existing
[migration undo lesson](../../archive/lessons/migration-undo-value-validity.md).

Raw output remains compressed and untracked under:

- `results/rt-abort-command-unsafe-20261013-01/` and
  `results/rt-abort-command-unsafe-20261013-02/`: failed host builds.
- `results/rt-abort-command-unsafe-20261013-03/`: both real counterexample guests,
  complete transaction observations and expected controller/workload exits.
- `results/rt-abort-command-20261013-01/`: complete native run and partial
  compiled guest, including actual admission and the unexecuted held request.
- `results/rt-abort-command-20261013-02/`: corrected primary pair.
- `results/rt-abort-command-runtime-20261013-01/`: fresh actual manager pair.

Successful runs retain source/input snapshots, `work.tar.gz`, verifier logs,
serial output, return codes and complete CSVs. Failed expanded build directories
are compressed and verified only after this analysis and extracts are pushed.
Each committed `abort-command-*.csv` is below 1 MB. The
[README commands](README.md) reproduce the negative, repaired and replacement
runs; Python performs orchestration and reporting, while runtime policy remains
compiled C and loading preparation uses C++ with the libbpf C API.

Linux BusyBox traces independently observe `pcpu_block_update`: primary native
5,428 calls and compiled-guest Linux 6,235; manager regression native 9,112 and
compiled-guest Linux 10,183. These are native Linux workload observations,
separate from the private compiled component calls above. BusyBox's actual Linux
entry has not been rebound. Live BusyBox replacement remains zero; WK's last
completed BusyBox line is 53 admitted of 1,012 functions. General caller closure,
object/alias discovery, source registration producers, owner-death recovery and
live BusyBox binding remain open. This finite command differential does not
prove those obligations or parallel safety for generated copy stores.
