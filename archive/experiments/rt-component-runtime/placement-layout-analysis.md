# Scheduler placement: current-state layout migration and rollback

The three-function placement component now changes its owned record layout
while retaining Linux's scheduler settings. Separate native and compiled KVM
guests match all 152 requests, eight layout switches, eight cancellations and
eight failed-publication rollbacks, with zero failures. The existing compiled
C runtime and C++ BTF migration generator provide the protocol and migration;
this step adds their placement storage, entry wiring and differential test.

The selected originals remain `place_entity`, `avg_vruntime` and
`vruntime_eligible`, all admitted with closure in WK's completed open-boundary
rows retained by the [preceding placement measurement](placement-group-analysis.md).
Their original provider executable sections remain byte-identical to that
measurement. This step increases layout coverage of the existing group;
private BusyBox originals remain fourteen and live Linux routes replaced remain
zero. It does not change WK's admission counts.

The owned type changes from `rt_placement_record` (1,216 bytes) to
`rt_placement_record_v2` (1,280 bytes). Adding an unsigned `reserved` field with
default zero moves the aligned state from offset zero to offset 64. The nested
Linux runqueue and three entity layouts themselves stay unchanged. BTF generates
C that checks sixteen pointer fields, transfers 132 scalar leaves and preserves
one four-byte numeric union representation. Non-null pointers must select typed
subobjects of this supplied allocation; an external address refuses before any
store. Reverse migration requires the current added field to equal its declared
default. Both old/new storage versions in publication contracts equal the
migration plan's actual BTF hashes.

The two original setting sections, `.data` and `.data..read_mostly`, retain their
allocations while the owned record moves between two distinct allocations.
The diagnostic hold allocation also stays shared. The original source data
names, types, initializers and section contracts remain intact. Each replacement
object uses the manager's corresponding old/new owned allocation and the current
component's setting allocations. Thirty-six observations per guest establish
one stable map ID for each of the two setting sections, hold section, old owned
section and new owned section. The old section appears on five loads and the
new section on four. Publication changes code and owned layout together; a
code-only publication request cannot substitute for migration.

Each component object contains all three complete originals as subprograms,
with their original internal calls, including placement's nested average call.
Linux function bodies receive no switching lookup or counter. The second
version uses ordinary LLVM O3. Provider lowering uses canonical callable BTF;
entry, manager and generated migration lowering use the actual storage schema.
The compiled manager loads source programs, checks contracts, closes and drains
the two supplied entry slots, journals both registration cells, copies the owned
object and publishes or reverses the registration update. Host C++ is the test
transport; native C functions execute only in the separate native oracle guest.
The selected originals need no new native import, KOperation or kernel change.

Raw execution is compressed under `results/rt-placement-layout-20261014-01/`.
Both four-vCPU, 1-GiB KVM guests run Linux 7.1.8 #6, built by Clang/LLD 18.1.3.
The image SHA256 is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`;
libbpf SHA256 is
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
The retained compiler record gives the seven actual lowering stages and frozen
compiler sources. Canonical IR/BTF and the image are read in place; selected
units, schema, generated C, tools, objects, native oracle and logs are archived.

Each guest completes 128 FIFO-acknowledged BusyBox mount/file requests, eight
held requests, eight requests after cancellation and eight after publication.
That is 152 direct calls to each selected entry function, 456 total, plus the
original nested average calls. Forty reset batches cover all eight constructed
input patterns, varying virtual time, weights, lag, custom slices, feature bits
and initial-placement flags. Both eligibility results occur. The held requests
use patterns four and five so the current pointer is definitely non-null:
borrowing the other allocation's current pointer is a real external-reference
negative control rather than a valid NULL.

For every trial, an actual call remains in flight between average and placement.
It blocks drain, migration, new admission and retirement until its thread really
returns. A copied inactive object can be cancelled without changing the active
record or registrations. The old version then completes another request, and
subsequent copies must retain that progress and the setting increment. Eight
external references and four non-default reverse prefixes refuse before writes;
56 complete-record comparisons check preserved sources and untouched targets.
Eight stale second-registration predecessors force failure after the first
registration was applied. The runtime reverses that first change, keeps old code
and data active with admission closed, and retries from current state. All
117 expected refusals per guest, nine loads/publications/closes and final
registration removal pass. Inactive storage remains resident after cancellation
or code removal.

Twenty-six differential checks compare five complete native/compiled histories,
all returned observations, both settings against the full accepted input stream,
map identities, type contracts, unchanged source provider sections and the
code-only regression. An independent decoder reconstructs all 1,216 normalized
state bytes, including inactive fields and padding. Only the three actual
runqueue addresses become selectors in reporting; executed calls retain typed
pointers. All 118 ownership and migration observations agree. The extractor's
initial attempt parsed a command-framed host log as one JSON document; its
source and failure remain compressed. Reading the final report record in both placement extractors repairs
extraction without changing or rerunning the successful layout guests.

The compiled manager admits at 23,736 processed instructions. Source versions
admit at 3,637 / 3,645 processed instructions, 915 / 918 slots and thirteen
function records, with the unchanged 1,000,000 limit. Compact level-one logs
report the last named success, not an exhaustive per-helper verification list.

| Observed operation | Native median | Compiled median |
|---|---:|---:|
| Preparation, including verification | 14.239 ms | 13.297 ms |
| Final current-state copy | 1.571 us | 8.282 us |
| Final publication | 1.696 us | 8.121 us |
| Old program close | 76.779 us | 86.765 us |
| Final drain/copy/retry interval | 123.577 us | 244.420 us |
| Broad closed interval, including injected controls | 736.463 us | 1,110.860 us |
| Ordinary request transport, 128 samples | 1.511 us | 2.456 us |

These are observed transport timings under shared-host load. Preparation
includes object work and real verification; closed intervals include deliberate
faults, copies and inspection. Ordinary measurements include request transport
and three direct function calls, plus nested source calls. They do not isolate
switchability overhead or establish a performance ranking. Native kernel tracing
records 3,206 / 3,257 actual `place_entity` events during the respective BusyBox
workloads; those events establish original workload reach, not compiled routing.

`results/rt-placement-layout-regression-20261014-01/` retains two further KVM
guests on the code-only path: 144 requests, eight switches/rollbacks and zero
failures each. All five executable outputs, both exact publication contracts
and all four complete histories match the preceding passing placement result.
This checks the default path after adding optional layout support. The shared
data host controls also pass, with no new generator or verifier rule.

[Results](placement-layout-results.csv), [differential checks](placement-layout-differential.csv)
and [migration plan](placement-layout-migration.csv) give the key extracts.
Twenty-five CSVs preserve layout results, decoded states, references, contracts,
selection, verifier work, timings, traces and all complete histories. Ownership
is split into two lossless parts; every CSV is at most 657,739 bytes. Both raw
roots remain compressed and untracked. No whole-image batch ran.

This is one explicitly supplied, private runqueue/entity graph and two entry
records under a BusyBox workload. It does not discover every Linux layout user,
external alias, interrupt frame or registration producer. Source callback/timer
registration discovery, live scheduler routing, independent replacement of the
scheduler used by the handover, eventual drain and physical storage reclamation
remain open under the frozen switching obligations. The finite differential is
execution evidence, not a proof of general replacement safety.

```sh
python3 archive/experiments/rt-component-runtime/run_placement.py --layout --out results/NEW-LAYOUT
python3 archive/experiments/rt-component-runtime/run_placement.py --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_placement_layout.py \
  --run results/NEW-LAYOUT --regression results/NEW-REGRESSION \
  --baseline results/rt-placement-group-20261014-03
```
