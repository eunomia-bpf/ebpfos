# Keeping old export removal separate from a fresh publication

The effect ledger now gives each publication a registration incarnation, using
the token of its existing inventory writer. Export cells, published ledgers and
entry bindings retain that identity. Removing an earlier publication cannot
remove a later publication of the **same compiled code and target entries**.
The compiled C repair follows a measured counterexample on min/max in separate
native and eBPF KVM guests.

## Counterexample and repair

The earlier ledger compared code owner and target. These identify admitted code,
but the same resident code can be published again. The test retains a copy of
version one's actual committed ledger after two held Linux calls drain. It
publishes version two, calls the original Linux functions on its live objects,
removes version one's original registrations, and publishes version one again.
BTF-generated reverse migration carries the current state back to its layout.
The fresh entries have the same owner and targets as the retained older ledger.

Delayed removal of that ledger then succeeds in both guests, deletes both fresh
exports, and clears the entry binding. Every source object remains unchanged,
but the fresh version cannot reopen. Run 01 records two lost registrations,
not a memory-corruption claim. Its zero diagnostic failures mean that this
explicit counterexample occurred as expected.

The product runtime now distinguishes code identity from registration lifetime.
The existing writer generation supplies a positive odd incarnation when it
applies a prepared journal. Apply records it in each after-image and the ledger;
successful publication stores it in the entry binding. The writer already
refuses overflow, so no new counter allocator or per-call operation is needed.
Removal touches only cells with both its owner and incarnation, and clears an
entry binding only if that binding belongs to the same publication. A delayed
old removal marks its own journal removed while preserving the fresh entries.

Partial rollback compares owner, target and incarnation before any inverse
write, then restores the complete predecessor tuple. Committing discards that
abort inverse; later removal still unregisters only its own publication rather
than resurrecting a predecessor. The same apply path is used by ordinary export
publication and by the migration transaction; test-only partial application
passes the writer token that transaction actually owns.

The registration cell grows 16→24 bytes, the ledger 344→480 bytes, and the entry
binding 16→24 bytes. The migration domain grows 520→720 bytes. All known runtime
users, callers and storage compile against those expanded descriptions before
loading; the two handover engines use that same layout. This step does not
migrate an already running runtime from its former record layout.

The target's original Linux functions, the six retained source fields and their
24→56-byte migration remain unchanged from the sample-growth step. The source
has no callback/timer/work/ops registration pair. This measures the runtime's
actual two exported entry registrations and their lifetime across reuse.

## Separate KVM execution

Raw paths below are untracked under `results/`. Compressed source snapshots,
commands, generated C/IR, BTF reports, objects, states, timings, serial output
and verifier logs remain. Each run boots native then eBPF separately in KVM
with four vCPUs and the same pinned Linux 7.1.8 L1 image:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 and the restored 23-stage project pipeline compile this selected
closure. No whole-image batch, canonical IR/BTF/image copy, kernel change,
verifier budget increase, private verifier/JIT or bytecode rewrite ran.

| Raw run | Evidence per guest |
| --- | --- |
| `rt-registration-reuse-20261012-01/` | Original runtime: two publications, one delayed removal deleting both fresh registrations, seven observations, ten Linux calls and one refused late entry. The entry cannot reopen. |
| `rt-registration-reuse-20261012-02/` | Initial repair: eight reuse trials, sixteen publications, eight delayed removals preserving both exports, 49 observations and 128 source calls. |
| `rt-registration-reuse-20261012-03/` | Final check adds legitimate current removal: sixteen publications, eight harmless delayed removals, one current removal, 50 observations, 150 object rows, 128 source calls and one refused late entry; no registrations lost. |
| `rt-registration-reuse-20261012-04/` | Grown-layout rollback: sixteen cancellations, eight unavailable inverses, eight validation aborts, eight later publications, 97 observations, 112 source calls and 256 denied entries; no unsafe reopenings. |
| `rt-registration-reuse-20261012-05/` | Migration-runtime handover: eight runtime publications, twelve migration cancellations, 81 observations, 104 source calls and 128 denied entries. |

Every normalized native/eBPF state, registration, transaction and verdict table
matches, with zero unexpected failures. The initial counterexample is reported
separately from safety of the repair. Run 02 is retained as an intermediate
positive execution; run 03 also tests current removal. No preparation or guest
failure needed another repair.

Each reuse trial holds two real source calls in version one, closes admission,
and observes that they block drain. They return entirely through their original
graph. Version two then runs six calls before being replaced again. Six more
calls execute through fresh version-one min/max entries after delayed old
removal. The test retains completed source work and compares all source storage
bytes before/after that removal. The entry binding and registry also remain
byte-identical in the repaired case; only the retired journal and writer state
change. Matching current removal finally clears both cells and the binding,
keeps admission closed and refuses reopening that absent entry.

For example, run 03 trial zero retains registration incarnation 1. Version two
publishes at 17 and fresh version one at 41. Delayed removal of incarnation 1
leaves both cells and the entry at 41. The compiled version and target handles
are unchanged; the registration lifetime distinguishes these publications.

The native oracle invokes the unmodified original Linux algorithm through its
native-only named-field adapter. It does not share the BTF source relayout and
packed-word conversion. The compiled guest runs only admitted eBPF through test
syscalls and has no native fallback. These are actual Linux functions in a test
process; canonical NET=n omits their TCP/RxRPC callers.

## Admission, timing and evidence

The final reuse worker admits with **5,760** processed instructions and the
manager with **10,680**, under the unchanged **1,000,000** limit. The worker has
1,569 BPF instructions, 6,940 JIT bytes and 20 functions. Runtime admission uses
the pinned image's approved generic memory and global-argument checks. Expanded
record offsets affect compiled glue geometry; these counts are not a measurement
of ordinary-call performance. All four handover roots admit; key CSV records
those processed counts and actual limits.

| Run 03 delayed removal, eight samples, ns | Native | eBPF |
| --- | --- | --- |
| Min / median / max | 110 / 115 / 260 | 420 / 505 / 1570 |

The interval includes only the command invocation, excluding observation and
reporting. Compiled time includes one BPF test-run syscall; native time invokes
C directly inside its separate guest. Eight samples establish no worst-case
bound. Ordinary-call performance was not remeasured. Registration incarnation
work happens at publication/removal and rollback, with no new lookup or counter
inside the Linux functions.

[README](README.md) gives reproduction. Committed extracts are
[key data](registrations.csv), [publication identities](registrations-identities.csv),
[timings](registrations-timings.csv),
[counterexample objects](registrations-counterexample-cases.csv),
[counterexample storage](registrations-counterexample-storage.csv),
[repaired objects](registrations-fixed-cases.csv) and
[repaired storage](registrations-fixed-storage.csv), each below 1 MB.
The extractor independently checks old/new identity separation, current-cell
ownership, source-state preservation, later min/max execution and current
removal. Zero identity columns in the original run mean the original runtime
had no incarnation field; they are not identifiers for old real registrations.

The measured domain contains three private pointer-free objects, two prepared
resident graphs and the complete three-slot task-entry inventory. General
source registration-pair discovery, queued effects and rearm producers,
all-context/object/reference integration, independent code patching/loading,
live runtime-layout migration and executable-reference retirement remain open.
These finite histories establish the counterexample and its bounded repair,
not a complete switching proof.
