# Switching Linux's high-resolution timer selection group

The component contains `hrtimer_update_next_event`,
`__hrtimer_get_next_event` and their real helper `hrtimer_bases_first`.
The two entries update/query the same CPU's hard and soft timer queues,
next-timer pointers and soft expiry. WK's completed `20261013T221458Z` table
records admission and complete call closures for all three, units 6327–6329.
The canonical BusyBox trace records two/four entry calls respectively; the
helper is not a separately traced BusyBox original. The newer open-boundary
check has compiled its roots but caller admission remains pending. This run
adds no WK admission credit. No selected function calls a native Linux callee.

## Loading, linking and state

`run_hrtimer.py` reads canonical/prepared images in place and extracts exactly
these three bodies. The separate native guest uses independently selected
original Linux IR. The compiled form uses the retained project's seven-stage
compiler, with ordinary LLVM O3 for version two. Original bit-scan assembly
in the helper uses existing compiler lowering; no KOperation is introduced.
All three complete original bodies and the needed entry ABI wrappers remain
in the component. Two entry calls are direct, as are the original nested calls.
There is no lookup or switching counter in the Linux bodies.

Separate objects must match by symbol, logical/physical ABI, BTF prototype
and type version before assembling each complete version object. Existing
compiled C owns actual BPF loading, typed selection, admission closure,
execution records, draining, publication, both entry registrations, inverse
application and old-program close. The C++ controller supplies ELF preparation,
BusyBox request transport and observations.

BTF generates the actual 640-byte `hrtimer_cpu_base` and 80-byte `hrtimer`
declarations. A 1,664-byte, 64-byte-aligned owned record holds the CPU, eight timers, a
360-byte observation and a marker. All loaded programs reuse that state map.
Queue first/root pointers, next/soft-next pointers, each timer's clock-base
pointer and clock bases' CPU pointers remain real typed addresses. Each active
base has a one-element linked timer tree; inactive bases are empty. Callback
functions stay NULL and are never invoked. The source functions select cached
first nodes; no timer interrupt, callback registration or device programming
is executed by this fixture.

Eight patterns include empty queues, hard-only/soft-only/all bases, a pending
soft interrupt, exact hard/soft ties, negative effective deadlines and offsets
that change the earliest base. Requests query hard, soft and all bases. The
entry applies a bounded deadline change to one active timer between calls;
initialization occurs only at batch boundaries. The observation includes all
source-read expiry/offset/active values, selected pointers as address selectors,
all first/base/queued relationships, original unchanged hard expiry and NULL
callbacks. It compares meaningful state and queue topology, not every unused
field or padding byte.

## Replacement and reversal

The BusyBox producer sends 128 acknowledged requests. Eight more pause after
`hrtimer_update_next_event` and before the direct query; another eight run
after publication. While an old request is held, compiled C loads the next
version, closes admission and refuses drain, publication, old-code release
and a new entry. Both calls finish in the original version. Actual return
releases the supplied execution record before both registered routes are
published together. A new request then completes on retained state before
old code is closed.

A deliberately stale predecessor on the second registration fails after the
first registration changed. Its inverse restores the first update, retains
the old closed binding and preserves completed source state. Rebuilding the
ledger and draining again permits retry. Final removal reverses the registered
entries. These are two supplied runtime entry effects; automatic discovery
of Linux timer/callback/work registrations remains open.

## Counterexamples

Raw `results/rt-hrtimer-selection-20261014-01/` retains focused selections,
actual WK records and BTF declarations. An initial declaration-preparation
command applies the BPF closure audit before lifting the helper's two original
bit scans and refuses an unlifted instruction. Original-ABI audit mode retains
that x86 assembly while emitting declarations; actual later BPF compilation
still must lower it and emit the complete closure. No emitted-byte repair or
assembly deletion is used.

`results/rt-hrtimer-group-20261014-01/` emits/links both versions, then stops
at the host controller build before any guest. The C++ compiler already has
an `_Bool` macro, and Linux's actual const clock-base fields delete whole-record
assignment. The controller header temporarily preserves/restores bool macro
spellings and reads only the mutable observation subobject from the state map.
The exact Linux declarations and compiled source inputs are retained.

Attempts `results/rt-hrtimer-group-20261014-{02,03}/` each run one KVM guest
but execute zero timer entries. The first reaches the unchanged 8,193-jump
limit at 137,712 processed instructions. Outlining the existing scalar bit
calculation alone still reaches that limit at 179,925. The frozen runtime
recipe predates WK's general scalar outlining and bitmap-word progress rule.

The current, already landed C++ bitmap rule proves that every source iteration
clears its selected low set bit. Its population count decreases, so a
32-bit word permits at most 32 visits. It exposes this source bound to the
verifier; no work is truncated and no limit is raised. The runner builds the
current zero-count/bitmap plugin from its recorded sources and records its
actual identity separately from the retained baseline compiler. Forty-three
existing host bitmap controls pass. One context-test launch happened before
its tool binary existed; its failed launch and corrected test remain raw.

The product context packager can now invoke the existing scalar-calculation
outliner and retain public memory-free scalar functions as globals, together
with independently checked readers. It retains their all-input contracts and
adds no pointer authority. The scalar pass drops source-only overflow/exactness
promises from the new helpers. The original timer bodies remain static in
caller context, and their two bit calculations are independently checked.

Attempt `results/rt-hrtimer-group-20261014-04/` clears the loop stop, then
rejects pointer bitwise AND at 214,827 processed instructions. The initializer's
actual pointer-or-NULL select became an integer mask in BPF selection. The
late C++ packager now preserves pointer alternatives with branches and a PHI,
without moving either arm, speculating loads or converting addresses to integers.
The host regression checks retained reader/scalar contracts, exclusions for
memory/pointer computations, the pointer PHI and actual BPF instruction selection.
Re-emitting the preceding fair component preserves both executable sections.

Attempt `results/rt-hrtimer-group-20261014-05/` completes source verification
at 648,726 processed instructions but returns ENOSPC without a program handle:
its rotating level-two diagnostic output fills exactly 16,777,215 bytes of a
16 MiB buffer. That truncated log is retained and no timer request executes.
The final controller requests compact level-one output, retaining the final global
success name and verifier statistics. Earlier global success names are
popped by level-one logging; the full-log attempt retains one reader and both
scalar names for version one. Final CSVs count only the names actually visible
in each log, not assumed missing successes. BPF instructions remain unchanged. A host
review also splits two C++ auto declarations before this attempt's context-tool
build; both initial/final source snapshots and the correction record remain.

Final raw `results/rt-hrtimer-group-20261014-06/` contains the separate passing
native/eBPF guests. Each completes 144 requests, 144 calls to the update entry
and 144 direct calls to the query entry, plus the original nested query/helper
calls. Each records nine loads/publications/closes, eight held calls, eight
registration rollbacks, 49 expected refusals and zero failures. All four
complete differential histories match: 144 request records, 34 owner/registry
observations, eight held-call records and the verdict.

Forty reset batches produce 54 zero-clamped results, 18 empty-queue results,
18 pending-softirq states and 18 update/query scope differences per guest.
All first-node, timer-base and queued selectors and source-visible expiry
fields match. Counters reach 288 direct entry calls. Ties and retained state
are compared to the actual native functions, without reimplementing their
selection algorithm in the test.

Nineteen checks cover state/version progression, direct source calls, the
source-proven loop bound, pointer choices, independent scalar/read contracts,
43 host bitmap controls and the context regression. The host controls ran
in attempt 05 against the final compiler/context sources; only the controller's
logging changes for attempt 06. Both preceding fair component executable
sections remain unchanged under the repaired default packager. All five
final executable objects also match attempt 05, isolating the diagnostic
change. Raw source/tool snapshots, commands, contracts, serial/workload/
verifier output and compressed work archives remain in the seven cited raw
roots. All nineteen adjacent `hrtimer-group-*.csv` extracts are at most
213,036 bytes. An initial extraction incorrectly required every global name
in the compact logs; its retained failure is corrected to the actual logging
scope without changing the guests.

## Measurements

The four-vCPU, 1 GiB guests use Linux 7.1.8 #6 and Clang/LLVM 18.1.3, with
P's open-boundary L1 image `.build/p-busybox-open-20261014/image`, SHA256
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
The actual libbpf archive resolves under
`/var/tmp/sc-native-inline-cr4-20261012/image/`, SHA256
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
The retained seven-stage compiler, current bitmap plugin override and current
C++ packager are recorded separately with actual commands and sources. No
newer native frontier is needed by this closed source group.

| Measurement, median | Native guest | eBPF guest |
|---|---:|---:|
| Candidate preparation, 8 samples | 2.093 s | 2.194 s |
| Successful publication, 8 samples | 24.520 µs | 33.520 µs |
| Old-program close, 8 samples | 96.305 µs | 104.860 µs |
| Closed entry through publication, 8 samples | 303.465 µs | 384.850 µs |
| Ordinary two-entry request, 128 samples | 22.745 µs | 28.370 µs |

Preparation includes actual verification in both guests. The broad interval
excludes preparation and includes held return, refused operations, intentional
partial publication and retry. Concurrent workstreams were active; there is no speed
ranking or isolated switching-overhead claim.

Each version has 1,249 instruction slots and eleven function records. Final
loads process 648,726/648,884 instructions; the unchanged compiled owner
processes 4,990. Every instruction limit remains 1,000,000 and the jump limit
remains unchanged. Compact component logs retain one scalar success name per
load, with zero reader names retained. The verbose ENOSPC attempt separately
records the first version's reader and two scalar successes; it is not counted
as an admitted program handle or source execution. Final public load success,
actual global linkage and execution are distinct recorded observations.

BusyBox ftrace records 85/129 native `hrtimer_update_next_event` events in the
native/eBPF guests. These show workload reach; those live native calls are
not redirected to the component.

## Scope

This is a private component-owned timer state exercised under a BusyBox
workload. Native Linux runs separately as the differential oracle. Live Linux
timer routing remains zero, and no 80% execution-path share is claimed. The
private executed BusyBox-original inventory grows from eleven to thirteen
when this pair passes; its untraced helper receives no additional path credit.
No new layout migration is claimed here; the preceding fair-scheduler owned
record migration is the completed layout step.

Complete scheduler/interrupt/task context quiescence, all-object/reference
and producer discovery, actual timer effects, live caller binding and physical
storage reclamation remain open. Ordinary timings include observations,
transport, clocks and scheduling; they do not isolate source cost or prove
zero measured switching overhead for real Linux callers. No kernel change,
new native entry, KOperation, verifier-budget change or whole-image batch is
introduced.
