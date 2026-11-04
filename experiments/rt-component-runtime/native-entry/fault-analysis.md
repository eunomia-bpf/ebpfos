# Original address classifier joins five BusyBox components

Fourteen original Linux entries now execute in five independently published
components. The new entry is `fault_in_kernel_space`, reached by actual
BusyBox page faults. Two compiled versions switch while an original call is
held. Separate native and compiled four-vCPU KVM runs pass **293 current
checks**, including 96 exact address/result/signal differentials. A fresh
preceding four-component cancellation run also passes **409 checks**.
[Check scopes](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/checks-summary.csv) distinguish fresh execution
from the retained historical filesystem/rseq tables inside earlier reports.

## Selection and compilation

WK's completed open-boundary `20261014T200028Z` admits this function's body
and closure. Its [selected row](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/wk-selection.csv) is a scalar
address predicate with no external source calls, mutable kernel fields,
allocation or registration. BusyBox supplies frequent real callers. This
adds one actual replaceable entry alongside the existing state-owning groups;
it is not another WK admission. Fourteen of the 1,012 BusyBox-path functions
are covered here, about 1.38%; the 80% goal remains distant.

The runner reads the matching execution image's original
`/var/tmp/sc-native-inline-cr4-20261012/image/arch/x86/mm/fault.o` in place.
The existing instruction lifter selects the configured address-limit
alternative; this guest has no LA57 capability. The resulting source compares
against `0x7ffffffff000` and preserves the exception for the entire
`0xffffffffff600000` vsyscall page. Original native disassembly, captured CPU
features and the twelve tested addresses agree in this execution domain.
This does not establish the alternative choice on another boot/CPU domain.
Version 2 applies ordinary O3 to the same source. No Linux algorithm,
source guard, prototype, verifier condition or KOperation is added.

The existing C++ source/BTF/import/context tools compile one object per
component/version, ten objects total. The new source has an
[empty kernel write set](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/source-writes.csv); its original C body
is a direct subprogram, without a call to the native classifier. The entry
binds native BTF function **44921**, prototype **20134**, with one scalar
argument. Its two [program records](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-programs.csv) have
438/440 BPF slots, four functions and 2,361/2,371 JIT bytes. The instrumented
entries process **6,055/6,065** instructions and the compiled manager **2,709**,
under the unchanged **1,000,000** verifier limit.

The manager instantiates the existing product C tracing-set runtime for a
fifth group. Loading, publication, quiescent waits and inverse operations all
execute in verified compiled C. C++ prepares objects, transports requests and
checks observations; Python orchestrates and reports. The preceding source
modules and eight authority tables remain
[byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/source-regression.csv).

## Actual calls, switches and inverses

The existing four groups run their preceding file/type/exec/mapping,
allocator and process-wait differentials, thirty-two held switches and
sixteen partial publication reversals. The new
[eight histories](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-trials.csv) alternate the classifier
versions while a child is inside its old entry. Children are forked before
threads and registrations. The publisher is created before releasing the
child; publisher CPU 0, held child CPU 1 and observer CPU 2 keep diagnostic
release independent of the held fault.

The observer sees both the group and actual binding UPDATING before setting
a distinct blocked signal bit in the child's parent. The compiled diagnostic
observes that bit and leaves its bounded hold. All eight
[release records](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-gates.csv) report explicit release before
expiry and no bad count. Every completed old call keeps the same version
before and after the original predicate. Group epochs advance from one to
nine; all four other registration journals remain unchanged.

Both classifier versions execute actual BusyBox faults. After removal,
[final counters](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-counts.csv) conserve **489,443** entered
and completed calls, including **396,477** with BusyBox's command name.
Each version takes both predicate branches; all eight held calls finish.
Retired observations stay unchanged across later workloads. The compiled
registration inverse leaves the new group ABSENT at epoch ten while the
other four journals remain unchanged; a later BusyBox workload changes
neither removed version's counters. This tests the runtime's actual entry
registration ledger. The classifier itself performs no source registrations.

The [96 user fault cases](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-cases.csv) exercise twelve
addresses per switch: zero, small unmapped addresses, either side of the
selected task limit, canonical kernel addresses, and either side/interior
of the vsyscall page. Each child produces one actual classifier observation
and SIGSEGV. Native and compiled results match exactly. Another 256 ordinary
mapped pages retain all written values through reads and unmapping. All nine
new BusyBox workload outputs, including the absent phase, match native.
These are actual Linux entry calls, not private object or scalar replays.

## Counterexamples retained and repaired

[Run history](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/run-history.csv) records three host-only failures.
The source unit's unused task debug descriptions are ambiguous, so the
diagnostic uses the complete task/signal header already derived for the
same image's actual wait entry. No pointer contract is guessed. Compiling a
BPF-target declaration directly loses the native Boolean `zeroext` return
attribute; checked linking refuses it. Both translation units now begin with
the same C ABI and pass through the existing target lowering before linking.
A multiline diagnostic signal loop also failed the C++ warning check; its
explicit constant bound fixes that host error. No guest ran in these attempts.

The first full native/compiled pair completes both controllers but fails
**32 of 96** classifier comparisons. The native exit observer interpreted
the entire 64-bit return word as a Boolean. The original native instruction
sequence loads the address limit in RAX, then writes only AL with `setbe`.
On those false returns RAX is `140737488351232`, while its declared Boolean
byte is zero. The source implementation and compiled predicate were correct.
The corrected observer reads the declared byte and retains the full word in
[96 records per guest](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-return-words.csv). The corrected pair
matches all 96 results; all 32 high-word/false-byte observations remain
visible. No source, physical ABI check or verifier rule is weakened.

## Timings and execution scope

[Timing samples](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/timings.csv) give new entry switch median
**357.871 ms**, range **155.701–370.974 ms**, and one removal **187.516 ms**.
These include request transport, diagnostic release and synchronous L1 grace
periods. Eight ordinary map/fault/read/unmap batches of 32 pages have medians
**137.625 microseconds native / 140.245 microseconds compiled**. The compiled
entry carries diagnostic counters and hold selection, and other components
are also replaced. Host load is uncontrolled; these numbers establish no
isolated compiler speedup or zero total ordinary-call overhead. The source
calls do not consult the runtime's publication journal.

Both guests use the retained L1 image, Linux **7.1.8 #6**, Clang/LLD
**18.1.3**, four virtual CPUs and 1 GiB with `-enable-kvm -cpu host`.
[Execution identities](../../../archive/experiments/rt-component-runtime/native-entry/fault-data/execution.csv) retain the image SHA and
actual guest versions. The source pin is
`afcb9745d94aecc2c106f8908342d2ff27172d3b`; the image has the previously
landed generic typed-store/global-contract extensions and exclusive entry
replacement substrate. It is neither an unmodified stock image nor WK's
latest image. Native Linux's original bodies run in a separate guest as the
oracle. The fresh preceding cancellation test uses its preceding request
layout and four groups, exercising cancelled prefixes, refused inverses and
retained completed BusyBox writes again.

Raw compressed evidence is retained, untracked:

- `results/rt-busybox-fault-20261014-01/`, `-02/`, `-03/`: host failures.
- `results/rt-busybox-fault-20261014-04/`: completed controllers, malformed
  native return observer and retained 32-case differential refusal.
- `results/rt-busybox-fault-20261014-05/`: corrected five-component pair,
  source/tools, verifier logs, all outputs, return words and 293 checks.
- `results/rt-fault-recovery-regression-20261014-01/`: fresh preceding
  four-component pair and 409 recovery/publication checks.

No whole-image batch, kernel change, new native registration or KOperation
ran in this step. This remains compatible code-only publication. Joint
publication of dependency cycles, complete source-effect discovery,
all-user live layout migration, arbitrary saved frames and physical code
reclamation remain open. No new RT build tree is retained; the active L1
input tree is the lane's sole build tree.
