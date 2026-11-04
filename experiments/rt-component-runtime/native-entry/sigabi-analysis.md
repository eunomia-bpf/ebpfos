# Original weak signal hook joins six live groups

Fifteen original Linux entries execute in six independently published groups
under BusyBox. The new entry is `sigaction_compat_abi`. This execution image
has compatibility support disabled, so its **original weak body is empty**.
The measurement covers replacing a real void-return hook while its caller
holds a signal lock; it exercises no compatibility-flag mutation.
Separate native and compiled KVM pass **352 current checks**.
A fresh preceding native-import/five-component pair passes **709 checks**.
[Check scopes](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/checks-summary.csv) distinguish those fresh tests
from retained historical tables inside earlier extractors.

## Selection and the unavailable scheduler interface

WK's completed open-boundary `20261014T200028Z` admits both `entity_lag` and
`sigaction_compat_abi`. The first candidate selected the original scheduler
calculation from the matching image's `kernel/sched/fair.o`. Its source has
three arguments, no non-intrinsic callees and an empty write set; this optimized
unit uses division directly and does not write an inverse-weight cache.

The native guest in `results/rt-busybox-lag-20261014-01/` stops before any
replacement: libbpf cannot find a BTF FUNC for `entity_lag` and returns ESRCH.
The ELF symbol exists, but its actual machine interface has four arguments:
the source runqueue's cached root and current entity have become separate
incoming values, followed by the source entity and virtual runtime. The source
interface cannot be attached to those registers as though it were unchanged.
The [interface record](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/candidate-interface.csv), original selected
IR and native disassembly retain the evidence. No signature is invented and
no scheduler replacement credit follows from compilation alone.

The next [selected row](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/wk-selection.csv) has an actual retained
two-argument BTF interface. In this image the x86 compatibility override is
absent; Linux uses the weak definition in `kernel/signal.c`. Native `do_sigaction`
still directly calls that hook while holding the current task's signal lock.
BusyBox reaches it through actual signal installation and queries. This is a
small supported entry-context extension, not a substantive new compatibility
implementation. Fifteen of 1,012 path functions is about **1.48%**; the 80%
target remains distant.

## Compilation and publication

The runner reads the matching original
`/var/tmp/sc-native-inline-cr4-20261012/image/kernel/signal.o` in place.
The existing source/BTF/import tools retain `k_sigaction` and the original
void interface. Version two applies ordinary O3 to the same body. Ordinary
optimization can inline and remove this no-op source call; there is no native
fallback. Diagnostic version markers distinguish whole calls. One BPF object
per version contains the entry and its helper subprograms. The earlier five
groups' source modules and ten authority tables remain
[byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/source-regression.csv).

The [new source write set](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/source-writes.csv) is empty. The native
target is BTF FUNC **58284**, prototype **23760**, returning void with two typed
pointer arguments. It has no native dependency or source registration. The
existing product C tracing-set runtime instantiates a sixth journal; loading,
binding, synchronous update and inverse operations execute in verified compiled
C. C++ prepares ELF objects, transports commands and observes results; Python
orchestrates and reports. There is no added policy in L1.

The [two program records](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/sigabi-programs.csv) contain
**271/273 BPF slots**, **4 functions**, and **1387/1397 JIT bytes**.
They process **5405/5408** instructions; the manager processes
**2967**, under the unchanged **1,000,000** limit. The separate native-only
fexit observer processes **23** instructions. It records calls to original
Linux and installs no replacement in the oracle guest.

## Held calls, registered entries and removal

Eight children are forked before threads. Each waits behind a pipe, runs on
CPU 1, then installs a real signal action. The first hook call for that child
holds inside the compiled diagnostic until its parent has observed both the
group and actual binding UPDATING. The publisher runs on CPU 0, the parent
observer on CPU 2. Releasing the call sets a separate blocked signal bit in
the parent, so it does not need the child's held signal lock.

Every [held-call record](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/sigabi-trials.csv) has the old version
before and after the original operation. All eight
[release records](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/sigabi-gates.csv) observe the explicit bit before
the diagnostic loop expires, with no bad count. Epochs advance from one to
nine; all five other publication journals compare unchanged during each update.
The earlier groups also complete their forty held switches and sixteen
partial-publication reversals.

Both new versions execute real BusyBox signal calls. After the synchronous
inverse, [final compiled counters](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/sigabi-counts.csv) conserve
**9,611** entered/completed calls, including **9,472** labeled BusyBox
calls and all eight held calls. Removal leaves the new journal ABSENT at
epoch ten and preserves the other five journals. A later BusyBox workload
leaves both retired counters unchanged, then the compiled policy closes their
program descriptors. This tests the runtime's registration inverse; the empty
source hook performs no registrations of its own. Descriptor close does not
establish physical code reclamation.

The native raw count schema presents the same single observer through both
version columns inherited from the two-version test interface. These are
duplicate views, not two native implementations. The
[unique native stream](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/native-observer-counts.csv) retains one view
as version zero; no native totals are summed across the duplicate columns.

## Signal differential and the libc counterexample

The first signal-hook attempt, `results/rt-busybox-sigabi-20261014-01/`, loads
the native observer and reaches the first signal case. Its whole libc
`sigaction` restoration comparison fails and the compiled guest is not launched.
The original hook is unchanged. The final pair,
`results/rt-busybox-sigabi-20261014-02/`, explicitly records that observation:
restoring a default action through libc changes flags **0 → 67,108,864**
(`SA_RESTORER`), with handler and mask equal. The old whole-record predicate
is false in both guests. The [observer records](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/sigabi-libc-observer.csv)
preserve the counterexample rather than crediting the runtime for repairing it.

The corrected differential uses the actual x86-64 `rt_sigaction` wire record
and its eight-byte mask. In each of eight epochs it tests SIGUSR1, SIGUSR2,
SIGPIPE and SIGHUP: install SIG_IGN with a SIGUSR2 mask bit, query that exact
handler and mask, restore the previous record and query exact restoration.
All **32 cases** agree with native Linux run separately, including status and
the complete restoration check. All nine additional BusyBox outputs match,
including the removed phase. The preceding address-fault, mapping, file, exec,
allocator and process-wait differentials also pass. These are real Linux
syscalls through the active hook, not private scalar replays.

## Timing and scope

[Switch timings](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/timings.csv) have median **506.987240 ms** across
eight updates. Removal takes **190.252910 ms**. These include management
transport, the deliberately held call and L1 grace periods. Instrumented
batches of four signal-action cases have medians **50.730 us native**
and **50.235 us compiled**. Each case includes four syscalls; the batches
do not isolate one ordinary source call or establish zero total overhead.
Runtime publication adds no journal lookup to the original call path;
diagnostic counters and holds remain measurement overhead.

The fresh preceding run, `results/rt-sigabi-random-regression-20261014-01/`,
executes the earlier native-import candidate controls and all five preceding
groups without the new journal. Its 709 checks retain the actual TRACING
native-import refusals, 192 exact source/RNG relationships, candidate-prefix
cleanup and existing BusyBox switches. The new component does not relax that
earlier program-context restriction.

Both pairs use separate native and compiled four-vCPU, 1,024-MiB guests with
`qemu-system-x86_64 -enable-kvm -cpu host`. The execution image SHA-256 is
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
This retained L1 Linux 7.1.8 image, from generic kernel pin
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, uses LLVM/LLD 18.1.3 and the previously
recorded typed-store/global-contract extensions and entry replacement substrate.
It is **not unmodified stock Linux or the latest WK checker image**.
[Execution identities](../../../archive/experiments/rt-component-runtime/native-entry/sigabi-data/execution.csv), raw bundles and all failed
attempts remain compressed. The build selection spelling was corrected before
the first hook build; its earlier script snapshot is retained. The first report decoded binary bitcode through its text reader and failed
with UnicodeDecodeError after the KVM comparisons. Comparing decompressed
bytes repairs only extraction; its failed script and actual repeated host
traceback remain compressed. No additional KVM or product change follows.
No kernel,
compiler rule, native registration, verifier budget or KOperation changes.
No whole-image batch or new RT build tree is created.

This finite compatible-code test changes no source-owned layout. Full source
effect discovery, complete live caller/alias closure, joint all-user layout
migration and rollback, arbitrary saved frames, and physical reclamation remain
open. Holding this no-op hook does not establish replacement of arbitrary
signal-lock logic, compatibility-enabled mutation or a whole scheduler.
