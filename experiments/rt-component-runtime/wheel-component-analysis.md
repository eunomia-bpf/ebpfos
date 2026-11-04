# Original timer-wheel calculation in the compiled component runtime

The runtime now loads and switches Linux's admitted `calc_wheel_index` under
BusyBox work. Separate native/eBPF KVM guests match 144 original calls across
eight held switches and eight partial-registration rollbacks. The source writes
the retained bucket expiry; its component entry stores the returned index beside
it. All nine wheel levels, overdue timers, distant expiry limits and unsigned
clock wrap are exercised. The preceding time-component regression remains
unchanged. The privately exercised BusyBox-path original count grows from three
to four; live Linux entry replacement remains zero.

## Selection and compiled structure

WK `184705Z` row **6291** marks `calc_wheel_index` compiled, admitted and
closure-complete, with no ordinary callees, assembly or indirect edges. The
canonical BusyBox trace has five original calls in `kernel/time/timer.c`.
[Selection CSV](wheel-component-selection.csv) retains both records. Linux's
`internal_add_timer` and `__mod_timer` call this function to compute the bucket
and its effective expiry before enqueueing. Those complete callers, queue roots
and their synchronization are not compiled or discovered by this step.

The initially considered `timespec64_add_safe` and its normalizer are admitted,
but the addition function is absent from WK's canonical BusyBox trace. It is
excluded before any build; selecting the actual timer-wheel member increases
coverage of the requested paths. This is a new small timer component following
the completed time-record lifecycle, not a new compiler rule or WK admission.

The runner reads WK's already-prepared `221458Z/prepared/linked.bc` in place,
holding its input descriptor while the existing project extractor selects
exactly `calc_wheel_index`. The retained selected source is 7,072 bytes; no
whole-image preparation or batch runs. Its separate native input selects the
same original function from canonical IR. The original body remains intact.
LLVM had optimized this private C function to `fastcc`; the existing C++
`export_abi.cpp` creates a source-C entry calling the internal implementation
with its actual convention. Both source and native arms use that pass. This
compiled ABI entry is not a native/eBPF bridge or a rewritten timer algorithm.

Each component version is one BPF object with four function records: original
implementation, generated C export, component entry and diagnostic hold callback.
Calls to the source are direct subprogram calls, checked by the existing logical
prototype/physical ABI importer. Version two uses ordinary O3 on the selected
unit; version one retains its prepared optimization. Actual BTF contracts bind
the component entry by symbol, callable type and type version, including its
48-byte request, 16-byte owned record and 24-byte hold storage. Corrupting a
candidate's owned type version refuses linking before publication.

Product publication, loading, reference ownership, registered entries, drain,
rollback and descriptor release remain the existing C runtime compiled through
the project passes and admitted by L1. C++ prepares ELF/BTF and arranges/observes
the finite workload; Python runs and reports. No kernel service, KOperation,
verifier rule, budget increase, interpreter or code cache is added.

## Switching and effects

The actual BusyBox producer supplies 128 FIFO requests. Inputs derive tick
clocks and expiry differences around wheel ranges, signed-overdue differences,
the distant cutoff and unsigned wrap. Two private registered entries share the
owned record. Every call executes the original source and returns its complete
bucket/index result with equal entry/return version markers.

Each of eight trials holds an old component entry after its source writes,
on CPU `trial % 4`. The fresh object reuses the actual owned and hold map
descriptors. Closing entries does not revoke the old execution holder; drain,
publication and old-code release return `EBUSY`, and a closed new entry returns
`EAGAIN`. After actual return clears the holder, a stale second registration
causes publication to fail after the first update. Compiled rollback reverses
that first update and retains both old routes and complete owned values. Fresh
selection/drain then publishes both routes together; the first new call uses
only the new program. Closing the detached old descriptor preserves the
completed new values. Final removal reverses both registrations and clears
owned code references.

The entry ledger records these two runtime registrations and their inverses.
The original wheel calculator performs no callback, timer or work registration;
compiling Linux's enqueue/callback/producer idioms remains open. The test covers
one private record and two task slots, not discovery of every real timer object,
CPU/interrupt frame, alias or future producer. This step performs code replacement
on a retained layout; wheel layout migration and accepted-input handover remain
future work.

## Raw runs, repairs and extraction

- [rt-wheel-component-20261013-01](../../results/rt-wheel-component-20261013-01/):
  host import refuses `incompatible compiled target`. The newly extracted module
  is pre-lowering x86 IR, while the import checker expects the compiled BPF
  provider. Supply the provider after project lowering; keep the check intact.
- [rt-wheel-component-20261013-02](../../results/rt-wheel-component-20261013-02/):
  matching targets expose `incompatible logical source prototype`: the private
  helper is `fastcc`, while its C entry declares the C convention. Apply the
  existing C-ABI export pass to the original selected source and native input;
  retain the internal body/convention and all interface checks.
- [rt-wheel-component-20261013-03](../../results/rt-wheel-component-20261013-03/):
  all objects emit, then the C++ controller build needs explicit `struct` tags
  for `rt_runtime_owner`/`rt_wheel_hold`, whose names also denote extern objects.
  The correction changes no emitted eBPF code. All three failures occur before
  either KVM guest starts, and remain compressed with byte-verified work archives
  of **83/81/116** files. Expanded work retires only after evidence is pushed.
- [rt-wheel-component-20261013-04](../../results/rt-wheel-component-20261013-04/):
  corrected native/eBPF guests both return zero for control and workload. Each
  has nine loads/publications/closes, 144 source calls, eight held entries,
  49 expected refusals and eight partial-registration rollbacks.
- [rt-wheel-time-regression-20261013-01](../../results/rt-wheel-time-regression-20261013-01/):
  separate fresh preceding prepared-abort time guests both pass. All thirteen
  complete histories and five executable sections equal
  `rt-time-prepared-abort-20261013-01`. The wheel-specific input/ABI corrections
  leave the existing time recipe unchanged.

The existing [target-stage lesson](../../archive/lessons/target-triple-before-specific-pass.md)
and [call-ABI lesson](../../archive/lessons/bpf-call-abi.md) record the recurrences.
The first wheel recipe's context `unit` string still names the unused default
time option. Its original raw context stays unchanged: actual selection is
recorded by the selector command and retained `source-input.bc.gz`. CSV labels
the old string `unused_default_time_unit` and cites the retained input; future
wheel contexts now record their actual unit/prepared-image option. This is a
report-label correction with no execution or compilation change, retained in
`context-correction.json.gz`.
[extract_wheel.py](extract_wheel.py) emits fifteen adjacent
`wheel-component-*.csv` tables, largest 119,764 bytes. Its **30** comparisons
include six complete wheel native/eBPF streams, thirteen unchanged fresh/retained
time streams, five unchanged time executables, the unchanged BusyBox producer
and five wheel/runtime executables unchanged after the controller type-tag fix.
The extractor checks all 128 FIFO iterations, complete source outputs/version
markers, all nine returned bucket levels, wrap cases, held/drained/published
states, rollback values and registry targets, final removal and actual program/map
IDs. Complete owner prefixes normalize only descriptor numbers. Evidence retains
34 owner observations, 136 effect rows and 288 actual execution entry/return rows.
These finite tests are not a proof over all timer states or concurrent schedules.

## Admission, timing and remaining scope

All four passing guests use four-vCPU/1 GiB KVM with Linux 7.1.8 #6 SMP PREEMPT
and the existing L1 image in place, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Clang/LLVM 18.1.3 compiles fresh runtime C using the retained project pipeline
from `rt-vm-registered-direct-20261013-02`; the newly selected input and actual
extractor commands are recorded separately. This does not claim the concurrently
changing current compiler. Canonical IR, BTF and images are never copied.
The wheel owner takes **4,990** verifier work; both **203-slot/four-function**
components admit at **1,637/1,638**, against unchanged **1,000,000** limits.
Each guest loads nine distinct program IDs sharing one actual owned map ID.

Medians over eight switches:

| Operation | Separate native oracle | Compiled runtime |
|---|---:|---:|
| Preparation/loading/selection | 67.571 ms | 52.702 ms |
| Entry publication | 1.765 us | 9.061 us |
| Detached descriptor retirement | 103.942 us | 134.957 us |
| Ordinary source entry, 128 calls | 1.295 us | 1.945 us |

Publication ends before CSV output. Management transport, clock and scheduling
costs remain; ordinary compiled timing includes `BPF_PROG_TEST_RUN`. These figures
establish no speed ranking, isolated instruction cost or latency bound. The
original calculator gains no switching lookup, scan or counter; holder accounting
belongs to the private entry boundary. Descriptor release does not establish
physical code/map reclamation.

Kernel traces observe **521/535** original wheel calls during native/compiled
BusyBox work. Those are native Linux activity, separate from the private FIFO
component calls. WK remains at **60/1,012** admitted BusyBox closures, with an
80% target of 810 and gap 750; this RT application changes none of those numbers.
Private execution covers four original BusyBox-path functions, and live
replacement remains zero. Real caller/queue/object/alias/producer closure,
live Linux routing, source timer/work ledgers, wheel layout migration and input
handover, bootstrap/runtime self-replacement closure and physical reclamation
remain open.
