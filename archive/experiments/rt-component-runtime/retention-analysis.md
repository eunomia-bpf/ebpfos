# Retain the component journal before releasing the migration command

A delayed component wrapper marked a newer migration ready. Both separate
native/eBPF KVM guests reproduce this on the chosen `pcpu_block_update` allocator
component. Token 51's abort completed its core recovery, then the wrapper
selected the aborted disposition and held before retaining the journal.
Another, refused wrapper retained that terminal result and enabled a new begin
with token 53. The held old wrapper resumed, copied the newer prepared journal
and marked its still-running set ready. Its writer stayed odd, and the new
copy returned `-ESTALE`. Complete source data and accepted inputs were preserved,
but the component could no longer finish that migration through its normal
interface. The repaired product C keeps journal retention inside the owned
command. The primary and actual manager-replacement pairs pass.

This follows [generated copy ownership](copy-command-analysis.md) and extends
the cleanup boundary demonstrated by the
[journal-reuse prototype](../../../experiments/proto/archive/runtime/migration-journal-reuse/README.md). The component
still has two entries per separately loaded object and four explicitly owned
CPU cells. BTF-generated migration changes each cell from 32 to 40 bytes, with
an eight-byte reserved prefix and all eight original integer fields retained.
Source objects and ordinary direct calls remain unchanged.

`ebpfos_migration_abort_prepare` and `ebpfos_migration_publish_prepare` return a
positive retained token after their actual journal work succeeds. They retain
the aborting/publishing command phase and inventory writer. A refused prepare
confers no right to retain or complete another command. The component wrapper
copies the actual journal into its registration and records the corresponding
set state before calling `ebpfos_migration_complete`. Complete then publishes
the binding and terminal phase, opens admission for publication, and releases
the writer. Domain and registration stores do not follow that release. Generic
standalone abort/publication use the same prepare/complete functions. No new
runtime record fields or layout changes are needed; all APIs fit the BPF argument
limit. Inverse failure retains the writer for repair, and incomplete copying
still refuses publication.

The winning invocation alone completes once. Actual code remains referenced
until that invocation returns. Diagnostic holds interrupt the wrapper before
metadata stores, while it owns the command; production builds omit the hook
and extra hold map. `entry_set_migration_legacy.c` contains the historical wrapper
solely for the negative test. It is never a product fallback. The older
`--unsafe-abort` recipe also selects that historical wrapper because its core
has the historical API; that earlier counterexample was not rerun here.

The manager regression also checks a pending runtime entry reserved before
runtime admission closes. It later changes that same reservation to executing
in the original runtime. Refused peer commands preserve the parent's saved
continuation while copying, aborting, publishing or owned-copy work is active.
After metadata completion, the parent re-enters, observes the completed command
and returns before runtime retirement. This disposition is compiled C. The
independent compiled owner records actual entry/return lifetimes separately
from the migration cursor. General frame/object discovery and owner-death
recovery remain unresolved.

Each guest uses the retained L1 image in place,
`.build/p-native-source-prototypes-20261013/image`, SHA-256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, Linux
7.1.8 #6 SMP PREEMPT, four CPUs and 1 GiB. Clang/LLD are 18.1.3. Native Linux
runs separately. Compiler stages, input snapshots and actual verifier logs are
retained. There is no compiler, kernel, verifier, KOperation or native-set change,
no whole-image batch, and no canonical IR/BTF/image copy.

| KVM pair | Inputs / original calls per guest | Retention cases per guest | Result |
| --- | ---: | ---: | --- |
| `rt-retention-unsafe-20261013-02` | 2 / 4 before diagnosis | 1 abort | Old token 51 marks new token 53 ready; expected diagnostic exit 12 |
| `rt-retention-20261013-01` | 168 / 336 | 8 aborts, 8 publications | All command refusals and final retention pass |
| `rt-retention-runtime-20261013-02` | 160 / 320 | 8 aborts, 8 publications | Same checks and actual manager replacement pass |

During each corrected hold, abort, publication and copy return `-EBUSY`, and
restart returns `-EAGAIN`. Complete transaction, registration, input and storage
bytes remain unchanged across all four refusals. After release, the registration
contains the exact completed journal; the binding and terminal phase then finish
in the same epoch. Publication remains closed until retention is complete.
All prior held-copy/abort cases, cancellations, inverse refusal/repair,
registration rollback and pending-input layout handoff still pass. Source
entries total 26 loads/closes, eight expected incomplete second-entry rejections
and nine component publications per guest.

The manager pair loads and closes nine actual manager objects with eight
replacements, four held source calls and four saved successful continuations.
Four publication-retention entries reserve before closure, retain their exact
entry ticket while executing behind the closed admission boundary, and release
only after actual return. All retention entries keep the matching runtime
binding; the waiting parent and worker both finish before retirement.

Extraction passes 31 primary differential streams, including four comparisons
with the documented producer acceptance-ticket projection; 27 compare complete
bytes. All 30 manager-regression streams compare complete bytes. Extracts retain
192 abort-retention and 192 publication-retention records, 140 complete runtime
ownership records, eight historical-failure records, 224 copy records, 160
abort-command records, 320 pending-layout records and 656 completion records.
All 36 retained-state/count comparisons against the prior primary and manager
runs pass. Original source objects are byte-identical. Manager admission is
12,352 processed instructions, replacement variants 13,352/13,354, independent
owner 1,404, under the unchanged 1,000,000-instruction budget. Manager counts
include the bounded diagnostic. [Actual admission/raw identities](retention-verifier.csv).

| Median time, ns | Primary native / compiled | Manager regression native / compiled |
| --- | ---: | ---: |
| Component publication, 8 samples | 694,979 / 489,260 | 1,024,500 / 1,175,014 |
| Closed admission to publication, 8 samples | 4,682,893 / 3,956,103 | 5,941,615 / 8,367,680 |
| Ordinary entry, 128 samples | 219,600 / 371,598 | 348,410 / 847,925 |
| Actual manager publication, 8 samples | — | 23,620 / 32,540 |

Component publication includes the deliberate retention hold, competing commands,
transport, map reads and observations. These numbers do not establish bare
publication or call cost, zero ordinary-call overhead, or a performance gain.
Ranges and preparation/copy/retirement observations remain in
[retention-measurements.csv](retention-measurements.csv).

The first negative attempt ran four original calls natively, but its observer
polled the preceding abort channel. Three ordering checks failed, controller
exit was 22, and the intended hold was not established. No compiled guest was
launched. The first manager attempt ran 44 original calls natively, then refused
a new retention reservation after runtime admission closed, exiting 21. The
repair reserves pending entry before closure and preserves active-command
continuations; its fresh pair passes. These attempts remain separate in
[retention-attempts.csv](retention-attempts.csv) and the existing
[test execution lesson](../../lessons/test-run-not-execution.md).

Both primary guests returned zero, but the initial report stopped at 18
publication-retention rows across three producer races. The only differing bytes
were known producer acceptance tickets inside complete input records. The
existing projection now covers this stream as well; every retained ticket is
checked against its actual producer reply, stored acceptance and completed
operation. Full raw differences remain in `report-diagnostic.json.gz`, and all
other fields compare exactly. No guest was rerun for this report correction.
The reader initially needed the compressed work archive, and report-local
variables briefly shadowed output collections; both extraction errors were
repaired before producing the validated extracts.

Compressed untracked raw output remains under:

- `results/rt-retention-unsafe-20261013-01/`: failed native observer, exit 22.
- `results/rt-retention-unsafe-20261013-02/`: both real counterexample guests.
- `results/rt-retention-20261013-01/`: successful primary guests, original report
  stop and complete ticket-order differences.
- `results/rt-retention-runtime-20261013-01/`: partial native manager run, exit 21.
- `results/rt-retention-runtime-20261013-02/`: fresh successful manager pair.

Input/compiler snapshots, `work.tar.gz`, serial output, return codes, complete
CSVs and verifier logs are retained. Expanded directories are removed only after
this analysis and extracts are pushed and their archives are verified. Each
committed `retention-*.csv` is below 1 MB. The
[README commands](README.md) reproduce the runs; the existing
[migration recovery lesson](../../lessons/migration-undo-value-validity.md)
records this recurrence. Python orchestrates and reports; runtime policy is
compiled C, with C++/libbpf preparation.

Linux BusyBox traces independently observe 5,288 native / 6,641 compiled-guest
Linux calls in the primary, and 10,482 / 11,040 in the manager pair. Those native
Linux calls are separate from the private compiled component calls above.
BusyBox's actual entry remains unbound; live replacement is zero. WK's last
completed BusyBox line remains 53 admitted of 1,012 functions. Original caller
closure, all-context holder discovery, source registration producers, general
alias migration and live BusyBox binding remain open. This finite differential
does not establish a complete switching proof.
