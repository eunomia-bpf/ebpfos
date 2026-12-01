# Load-average layout migration, October 14

The preceding two-function load-average component now switches between
3072-byte and 3136-byte owned records. The C++ BTF generator produces the
migration and checked inverse; compiled C drains users, copies current state,
publishes both entries with the new layout, and reverses failed publication.
Final separate native/eBPF KVM guests each match 152 requests, 456 direct
original calls, 24 copies, eight cancellations, eight registration rollbacks,
117 expected refusals and zero failures. All 33 comparisons pass.

This completes another private layout step. Coverage remains six originals
on the current checker, twenty-two with historical private switching evidence,
and **zero live Linux routes replaced**. Sixteen historical originals await
recheck. These are private instances under the acknowledged BusyBox workload,
not replacement of BusyBox's live scheduler call sites. WK owns the BusyBox
admission counts and denominator; no WK admission gain or 80% coverage claim
follows from this experiment.

## Layout, original state and publication

Selection remains `calc_global_load` and `calc_global_load_tick`, the two
BusyBox-executed originals chosen in the [preceding step](loadavg-group-analysis.md).
Both freshly admit here. Version two adds an unsigned `reserved` word before
the aligned owned state, moving the complete runqueue container by 64 bytes.
The runqueue's own Linux layout stays unchanged. Entry code uses the new
container; original functions receive its actual typed runqueue address.
The change is to the owned enclosing type, not a relayout of every kernel rq.

The BTF plan enumerates 251 pointer leaves, 139 scalar leaves, ten bitfields
and eight bytes of numeric union storage. An anonymous pointer union has two
addressable alternatives, both required to be empty. The other 249 pointer
fields retain their complete compatible target sets, with every destination
subobject offset shifted by 64 bytes. The added word defaults to zero;
reverse migration refuses a nonzero current word before stores. Both layouts
come from actual compiled C BTF. No member, pointer target or type check is
removed to obtain admission.

The fixture's unused runqueue pointers and lock representations are zero.
The original functions use the live running count, uninterruptible count,
local update time and local active count. All original globals retain their
strong definitions and initializers: one clock, shared task count, global
update time and three load averages. Their two maps retain one map ID and
extent across nine loads. They are neither copied per version nor supplied
as weak zero-valued substitutes. The two owned layouts occupy separate,
preallocated maps; only one is callable in an epoch. The hold map is shared.

All generated migration and runtime code is C compiled through the project's
existing LLVM pipeline into the admitted manager object. The generator is
C++ using the libbpf C BTF API. C++ test transport prepares maps/relocations
and forwards system calls; compiled C owns load, selection, execution records,
admission closure, drain, migration, registration inverses and publication.
Original source calls remain direct subprogram calls. No new native import,
KOperation, verifier rule, budget, interpreter or code cache is introduced.

Each trial holds a real request after its first original call. Its execution
record blocks drain, migration and code closure; closed admission rejects
another entry. Migration starts only after the actual return. A copied
candidate is cancelled without changing active state. An external task pointer
in the runqueue's anonymous union refuses before any target stores. After
restoring that input, the old layout reopens and runs another three-call
request. A new drain therefore copies this updated state, rather than an
earlier snapshot. A stale second registration fails after the first is applied;
its inverse restores the complete registry while both entries stay closed.
A fresh copy and successful publication commit the code and layout together.
Final removal reverses both registrations.

These are runtime entry registrations, not a complete inventory of Linux
callbacks, timers or work items. The selected originals register none. Both
allocations remain resident. Full Linux object/user/alias discovery, live
locking and effect producers, physical storage reclamation and actual Linux
caller routing remain open. The private root and its known users do not
establish a complete update set for the kernel's shared runqueue type.

## Counterexamples and generic repair

Attempt 01 stops before KVM: repeated target comparisons produce an 11 MB
migration source, BPF stack overflow and an out-of-range branch in LLVM.
The large runqueue has many fields of the same list-pointer type, each with
the same large set of possible contained targets.

The generator now shares typed membership tests and translations for target
sets larger than 32 subobjects. Source/target pointers retain their C types;
membership uses pointer equality and stores use actual destination members.
Pointer bits are never converted into an unchecked destination. The complete
BTF plan and all target sets are byte-for-byte equal to attempt 01's plan.

Attempt 02 emits, and its native guest passes, but the compiled manager
rejects at **1,000,001 processed instructions**. Returning different pointers
from a shared helper retains many distinct caller states. Scalar-returning
global store functions keep the store inside an independently checked body;
their scalar selector names complete BTF fields. Attempt 03 then exposes the
remaining repeated preflight work at the same unchanged limit. Scalar-returning
global field-checking functions give preflight the same modular structure.
All validation still completes before the first copy store. The verifier sees
every comparison and store in the generated functions; no bytecode rewrite
or change to verifier analysis hides the work.

Attempt 04's two guests pass with this final generated code. A report assertion
then incorrectly expects all global success messages in the level-one manager
log. The kernel deliberately resets successful function logs at that level,
leaving only the final success message and total statistics. That redundant
receipt-count assertion is removed. Attempt 05 uses `BPF_LOG_STATS` for the
manager; original component logs remain detailed. It preserves all three
executable objects and all six complete layout histories from attempt 04.
This is an observer correction, not another admission or compiler gain.

## Validation and measured limits

Final native and compiled guests run separately, four vCPUs and 1 GiB each,
on Linux 7.1.8, WK's published generic-checker image at kernel pin `215e4ffe8`.
Image SHA256 is
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Clang/LLVM is 18.1.3; actual component and runtime plugin bundles remain
separate and archived. The libbpf SHA256 is
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.

The full manager admits at **422,228 processed instructions** under the
unchanged 1,000,000 limit. Components admit at 778/754 processed instructions,
434/436 slots, six function records and 2181/2184 JIT bytes. Each component's
two original global functions are independently checked. The generated check
and store functions are BTF globals within the manager, not kernel kfuncs.
Successful admission covers its reachable global functions under the kernel's
ordinary global-function checking rules; the statistics-only log supplies the
total, not separate per-helper success receipts.

The independent model reconstructs all 3072 active owned bytes and all six
original global values, including Linux's initial clock value 4294892296.
Ten C/C++ layout facts agree with emitted BTF. There are 40 resets, sixteen
patterns, 122 due ticks, 30 early ticks, 119 active-count changes, 106 load
updates, 172 upward/146 downward rounding cases, 56 zero-active cases, four
double-update requests and 35 unsigned clock wraps per guest. All 118 state
and migration observations include partial work, cancellation, refusal,
rollback and publication. Fifty-six complete-record unchanged checks cover
refusals and source stability. This is a bounded differential, not a proof.

Existing host controls exercise non-NULL contained-pointer rebasing across
40 objects, refusal at the final external pointer, inverse/default behavior,
NULL roots, qualifiers, const fields, unions and bitfields. The revised tool
also emits byte-identical preceding VMA and dentry migration C. These are
host controls, not extra KVM pointer-domain coverage. The new code-only KVM
regression matches the preceding load-average group's four full histories
and all three executable objects: 144 requests, 432 calls, eight switches,
eight registration rollbacks and zero failures per guest.

| Final measured interval | Separate native median | Compiled median |
|---|---:|---:|
| Preparation, eight samples | 33.747 ms | 10.635 ms |
| Publication, eight samples | 2.240 µs | 13.956 µs |
| Final generated copy, eight samples | 23.564 µs | 49.941 µs |
| Final drain/copy/failure/retry/publication, eight samples | 651.421 µs | 1129.842 µs |
| Old-program close, eight samples | 88.204 µs | 87.627 µs |
| Ordinary three-call request, 128 samples | 1.240 µs | 2.840 µs |

The final closed interval includes two copies and failed-publication recovery.
The separately retained first-close-to-publication interval includes reopening
and old-layout work; it is not one continuous closed period. Ordinary timing
includes test-run transport and excludes surrounding execution-record updates.
Shared-host noise and outliers remain in the extracts, including a native
preparation above 654 ms. These data establish neither a speedup nor isolated
switching overhead. Native scheduler ftrace counts do not measure compiled
Linux routes.

## Evidence and reproduction

The 51 adjacent `loadavg-layout-*.csv` files retain key results, complete
cases/states, migration observations and plan, pointer target sets, contracts,
maps, admissions, all timings, host controls, regression and attempts. Each
is at most 333571 bytes. Compressed untracked raw roots:

- `results/rt-loadavg-layout-20261014-01/`: host stack/branch-range failure;
  no guest, original generated source and complete plan retained.
- `results/rt-loadavg-layout-20261014-02/`: passing native guest and actual
  compiled verifier-limit rejection; no compiled component requests.
- `results/rt-loadavg-layout-20261014-03/`: passing native guest and remaining
  preflight verifier-limit rejection; no compiled component requests.
- `results/rt-loadavg-layout-20261014-04/`: first passing layout pair,
  original level-one statistics and the report assertion failure.
- `results/rt-loadavg-layout-20261014-05/`: final passing pair, 33-check extract,
  actual tool binaries, objects, command logs and transitive source snapshot.
- `results/rt-loadavg-layout-regression-20261014-01/`: passing code-only pair.

Work archives retain the actual executed binaries. The transitive C++ source
snapshot is contemporaneous; it does not supersede archived binaries when
other workstreams edit shared headers. Expanded failed work is removed only after
analysis and extracts are pushed and archive contents pass byte comparison.
Canonical IR, BTF and images are read in place and never copied.

```sh
python3 archive/experiments/rt-component-runtime/run_loadavg.py --layout \
  --source-group results/rt-loadavg-selection-20261014-01/source-complete.bc.gz \
  --native-group results/rt-loadavg-selection-20261014-01/native-complete.bc.gz \
  --out results/NEW-LOADAVG-LAYOUT
python3 archive/experiments/rt-component-runtime/run_loadavg.py \
  --source-group results/rt-loadavg-selection-20261014-01/source-complete.bc.gz \
  --native-group results/rt-loadavg-selection-20261014-01/native-complete.bc.gz \
  --out results/NEW-LOADAVG-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_loadavg_layout.py \
  --run results/NEW-LOADAVG-LAYOUT --regression results/NEW-LOADAVG-REGRESSION
```

The extractor also consumes the retained initial plan, passing layout pair,
earlier declaration-only source counterexample and preceding generator schemas.
Those retained inputs are required; historical results are not substitutes.
