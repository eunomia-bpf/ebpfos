# Freed eventfs objects survive component switching correctly

The admitted tracefs component now exercises the original callback's false
result over real deleted eventfs objects. Separate native and compiled KVM
guests pass all eight lifetime cases and all eight active callback-count
comparisons. Both compiled versions reject freed objects. This extends the
previous test, which observed only true returns; it adds **zero** original
functions. Coverage remains **sixteen entries in seven components**, sixteen
of 1,012 BusyBox-path functions, about 1.58%.

[Step checks](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/checks.csv) contain 75 passing checks,
including aggregation of the preceding reports. The existing seven-group
suite passes **422 checks in the current pair and 422 in a fresh preceding
pair**. [Report scopes](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/preceding-checks.csv) distinguish
those fresh checks from historical tables used by the earlier extractors.
These counts are not independent proofs of every switching obligation.

## Actual objects and source behavior

Before each switch the diagnostic creates a disabled dynamic uprobe event
through Linux's `uprobe_events` interface. The probe names BusyBox's actual
ELF entry, translated through its executable load segment to a file offset.
It is never enabled. Linux creates the eventfs directory and its `enable`
file. O_PATH descriptors retain both real objects, and a lookup warms the
cached child. BusyBox also resolves the event's `enable` path during each
active version's workload.

After publication completes, the diagnostic removes the event through the
same Linux interface. It checks the retained descriptors' device/inode values
against their own pre-switch values, and requires ENOENT from both a child
lookup through the old directory and the full deleted path. It recreates the
same event name and verifies a distinct directory inode with a usable regular
`enable` file. The retained old directory still returns ENOENT for that child.
A second removal rejects the recreated directory's cached child too. All
[eight complete histories](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/eventfs-lifecycle.csv) match
native Linux exactly. Inode numbers are compared within each guest; they are
not equated across independent boots.

This uses the unchanged original `tracefs_d_revalidate`: its eventfs private
data is live during ordinary lookup, then Linux's actual removal sets
`is_freed`. No fixture writes that bit, substitutes an event object, inserts
a source guard or changes the source algorithm. The
[selected WK row](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/wk-selection.csv) is the preceding
completed open-boundary measurement `20261014T200028Z`. Actual entry admission
here remains a separate check on the retained RT image.

The compiled versions complete **2,148 callbacks**, including **1,917 BusyBox
calls**, **2,117 true** and **31 false** results. Version one has fifteen false
returns; version two has sixteen. Each active
[native prefix](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/callback-prefixes.csv) equals the sum of
the two compiled versions for entered/completed calls, true/false returns and
BusyBox calls. [False-result increments](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/false-results.csv)
are three in the first lifetime and four in each later lifetime, identically
in both guests; the report does not assume one callback per user lookup.

The native observer continues after the compiled inverse: its final single
stream has 2,309 calls and 32 false returns, including the later absent-phase
workload. The compiled counters remain at 2,148/31 after removal. The
[unique native stream](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/native-observer-counts.csv) avoids
summing the fixture's duplicate native version columns.

## Publication, admission and limits

The existing verified C runtime still loads the two component objects, binds
the actual BTF entry, switches through its registration journal and performs
the entry inverse. C++ only drives syscalls and transports management requests;
Python selects inputs, invokes tools/guests and reports results. No native
replacement policy or product algorithm is added.

All eight held calls retain their old version until completion, epochs advance
one through nine, and six other journals remain unchanged. The retained
eventfs references span those switches. The deliberately held callback itself
looks up ordinary `tracing_on`; event deletion occurs **after** the switch
completes. This does not establish deletion racing with that held callback.
Removal reaches ABSENT at epoch ten and stops both retired counters while
preserving all other journals. Linux owns the diagnostic event registrations;
this is not automatic discovery or inversion of component-created effects.

All seven original source modules and fourteen authority tables remain
[byte-identical to the fresh regression](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/source-regression.csv).
The new source writes no kernel fields. BTF FUNC **61817**, prototype **24379**,
and the four-argument callback interface are unchanged. The two admitted roots
retain **302/304 BPF slots**, six functions and **1,672/1,682 JIT bytes**.
[Verifier records](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/verifier.csv) show **5,510/5,521**
processed instructions, manager **3,088**, native observer **76**, with the
unchanged **1,000,000** limit. No compiler rule, verifier condition, native-set
registration or KOperation changes.

[Switch timing](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/timings.csv) has median **522.876 ms**;
removal takes **258.986 ms**, including transport, the deliberate hold and
grace periods. Four instrumented path/file cases measure median **78.210 us
native / 91.805 us compiled**. [Event operations](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/eventfs-timings.csv)
measure median removal **35.380/38.195 us**, recreation **99.365/104.660 us**
native/compiled. Recreation includes ELF reads and Linux registration. These
are instrumented, shared-host measurements; the fresh regression's compiled
guest overlapped the current native guest. They do not isolate ordinary-call
overhead or establish near-native performance.

## Evidence and remaining work

Raw output is compressed under `results/rt-tracefs-lifecycle-20261015-01/`
and `results/rt-tracefs-lifecycle-regression-20261015-01/`. Both first builds
and all four guests complete successfully. Each guest uses four vCPUs,
1,024 MiB and real KVM. The actual image SHA-256 is
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
This retained L1 Linux 7.1.8 image, generic kernel pin `afcb9745d`, uses
LLVM/LLD 18.1.3 and the recorded typed-store/global-contract extensions and
entry substrate. It is **not unmodified stock Linux or the latest WK checker**.
[Execution records](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-lifecycle-data/execution.csv) retain both boots.

No whole-image batch or new RT build tree is created. The active L1 input is
read in place; expanded per-run work is compressed and removed. Source layouts
are unchanged. Complete live user/alias closure, source effect discovery,
joint all-user layout migration and rollback, arbitrary saved frames,
switching the runtime's own dependencies and physical reclamation remain open.
