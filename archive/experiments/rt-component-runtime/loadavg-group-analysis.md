# Linux load-average component, October 14

Two original BusyBox-path functions now share one replaceable component:
`calc_global_load` and `calc_global_load_tick`. Separate native and compiled
KVM guests each complete 144 requests, 432 direct source calls, eight switches,
eight registration rollbacks and 49 expected refusals with zero failures.
All 26 comparisons pass, including an independent reconstruction of every
owned byte and all original mutable globals. The preceding VMA component
also passes a fresh separate-native/compiled regression.

This is execution of private component state under the acknowledged BusyBox
workload. It adds two private originals to the earlier twenty. Six originals
have now been checked on the newer verifier; sixteen historical originals
await recheck. Live Linux routes replaced remain **zero**. Neither this report
nor ftrace activity establishes that BusyBox's kernel callers enter the
compiled functions. WK owns the BusyBox admission denominator and percentage.

## Selection and implementation

WK's retained `20261014T065004Z` open-boundary table identifies both functions
as BusyBox-executed, closure-complete and independently admitted; selected rows
4877/4878 are in `loadavg-group-selection.csv`. That table predates the newer
checker. Both bodies are freshly admitted here. They make a useful small
stateful group: the tick folds a runqueue's active tasks into the shared count,
and the global updater advances three load averages and the next update time.
Both come from `kernel/sched/loadavg.c`, have no unresolved source callees,
and exercise state shared across independently compiled versions. The source
atomic addition becomes an ordinary BPF atomic ADD through the existing
compiler pipeline. No new native import or KOperation is built.

The existing C++ component linker selects both bodies together, retaining
their common global definitions. Its existing `--data-symbols` option binds
the linker alias `jiffies` to the defined `jiffies_64`: both canonical symbols
have address `ffffffff81a07a40`, compatible eight-byte storage, and one original
initializer, 4294892296. The numeric address is an equality witness only; it
is never emitted as a memory pointer. Standard LLVM global removal retains
the reachable definitions and initializers. No whole-image compilation or
measurement is run.

The existing C++ BTF header generator emits the actual `rq`, atomic type and
four global declarations. It requires their source definitions. C++ observation
uses the generated types; the fixture supplies no weak or zero-valued substitute
for original Linux state. Typed source imports and LLVM linking precede the
common ABI lowering. Each version is one BPF object containing both original
global subprograms and static helpers; source calls are direct. Version two
uses a separate optimization of the same original source. Publication checks
the exported symbol, callable prototype, owned type versions and every mutable
section layout. There is no component lookup between source calls.

The unchanged compiled C manager owns program loading, typed selection, entry
admission, execution records, draining, two registration inverses, publication
and program closure. The C++ libbpf transport prepares ELF relocations and
maps and forwards actual system calls. It reuses all four mutable sections:
40-byte `.bss`, eight-byte original clock, 3072-byte owned runqueue container
and 24-byte hold control. Each section keeps one map ID and size across all
nine loads in each guest. It does not privatize the load averages per version.

A request calls tick, global update, then global update again. In each switch,
a worker is held after the tick has changed state and before the two global
updates. Closing admission blocks new entry; the live execution record blocks
drain, publication and old-code closure. After the actual return, a deliberately
stale second registration fails after the first was applied. Its inverse
restores the complete registry while admission stays closed. Retrying publishes
both entries in one epoch with the current shared state. Before/after version
markers, partial state and complete histories show that each tested request
stays in one version. Final removal reverses both registrations.

These are runtime entry registrations, not a complete inventory of Linux
callbacks, timers or work items. The selected bodies do not register such
effects. This group has no new layout change; the preceding VMA layout step
and its current-checker revalidation remain the migration evidence. Complete
live user/reference inventory, Linux caller routing, this group's layout
migration and general physical retirement remain open.

## Counterexamples retained

The borrowed WK prepared image was retired after the two selected modules
had been saved. Attempt 01 stopped before any guest. The runner can consume
those selected compressed modules. The VMA runner can likewise restore its
already-retained selected inputs; its explicit restored-input branch is tested
in the regression. The later default fallback selects the same provider.

Attempt 02 failed native linkage on `jiffies`. Applying the existing C++ exact
storage-alias binding fixed the missing source identity. It did not import
a native memory address.

Attempt 03 exposed a more serious preparation bug. `llvm-extract --func`
kept global declarations while dropping their definitions. Weak fixture
definitions silently supplied zeroes. Both guest controllers returned zero
and the native/eBPF histories matched, but the independent model rejected
the initial clock: **0 instead of 4294892296**. This is not a correct
differential result. Native agreement alone missed a preparation error shared
by both arms.

Selecting the group with the C++ linker and pruning with
`globaldce,strip-dead-prototypes,strip-dead-debug-info,verify` preserves original
strong storage. All weak replacements were removed. Attempt 04 then passed
with explicit extern declarations; final attempt 05 obtains those declarations
automatically from BTF. Earlier header requests for global layouts failed on
the declaration-only module; they do not demonstrate missing canonical BTF.
The complete-input global-header audit passes. A host negative link control
replaces the final source object with attempt 03's declaration-only object:
all four missing original globals now fail linkage. The current fixture can
no longer mask them. A duplicate `pattern` CSV column was also corrected to
the actual `running` output before attempt 04.

## Validation and measurement

Final native and compiled guests run separately, four vCPUs and 1 GiB each,
on Linux 7.1.8 with WK's generic checker at kernel pin `215e4ffe8`. Image SHA256
is `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Clang/LLVM is 18.1.3. Component and runtime compiler recipes remain separate;
their actual plugin bytes, complete verifier logs, objects, commands and
identities are compressed under the raw roots. No verifier limit changes.
The C++ tools are built against libbpf SHA256
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.

Both component versions independently check both original global functions:
778/750 processed instructions, 434 emitted slots, six function records,
2181/2177 JIT bytes. The compiled manager remains at 4990 processed instructions,
under the unchanged 1,000,000-instruction limit. Its executable sections match
the preceding runtime. The native oracle executes the selected original native
bodies and native-compiled manager separately; it also loads the BPF components
for the common load/contract controls. No native oracle executes in place of
the compiled component in the compiled arm.

The independent model checks all 3072 owned bytes, the six original global
values, initial state, intermediate held state, failed publication and successful
publication. Ten C/C++ layout facts agree and are checked against emitted BTF.
There are 40 resets and all sixteen patterns: 122 due ticks, 22 early ticks,
119 active-count changes, 106 load updates, 166 upward and 152 downward rounding
cases, 58 zero-active cases, four requests with two global updates and 35
unsigned clock wraps per guest. The second call's dependence on state changed
by the first is retained. The 34 full-state observations include registration
rollback and final removal. This is a bounded differential, not a proof.

| Measured interval | Separate native median | Compiled median |
|---|---:|---:|
| Preparation, eight samples | 17.255 ms | 22.217 ms |
| Publication, eight samples | 1.451 µs | 6.742 µs |
| Old-program close, eight samples | 75.375 µs | 102.450 µs |
| Admission closed through publication, eight samples | 263.044 µs | 384.567 µs |
| Ordinary three-call request, 128 samples | 1.190 µs | 2.870 µs |

The ordinary interval includes test-run transport and source work, excludes
the surrounding execution-record updates, and is noisy. It does not isolate
replacement overhead or establish zero ordinary-call cost. Ftrace observes
the guest's native scheduler and transport activity; it supplies no compiled
Linux-route count. Raw per-sample intervals and trace counts are retained.

The retained-input VMA regression completes 144 requests, 720 direct calls,
eight switches, eight registration rollbacks and zero failures per guest.
All four complete histories and all three executable objects match the
preceding strict-checker VMA run. Existing host layout, enum/prototype and
unwind controls also pass; these are host checks, not additional KVM evidence.

## Evidence and reproduction

The 28 adjacent `loadavg-group-*.csv` files retain final results, selected WK
rows, all cases, complete owned/global states, contracts, maps, verifier counts,
timings, layout facts, controls, alias facts and every attempt. Each is below
1 MB. Raw roots, all untracked:

- `results/rt-loadavg-selection-20261014-01/`: two-body selection, exact alias
  binding, original and incorrectly pruned inputs, header probes and commands.
- `results/rt-loadavg-group-20261014-01/`: retired input failure, no guest.
- `results/rt-loadavg-group-20261014-02/`: native alias failure, no guest.
- `results/rt-loadavg-group-20261014-03/`: two completed but semantically wrong
  guests and the independent initializer rejection.
- `results/rt-loadavg-group-20261014-04/`: two corrected guests, complete-input
  global declaration audit and intermediate host negative control.
- `results/rt-loadavg-group-20261014-05/`: final two guests, 26-check extract,
  missing-state control, actual tools/objects and source snapshot.
- `results/rt-loadavg-vma-regression-20261014-01/`: separate regression pair,
  executed runner and later default-provider update snapshot.

Work archives retain actual executed tool binaries. `tool-sources.tar.gz`
retains contemporaneous transitive C++ sources; concurrent source edits do not
supersede the archived binaries. Expanded failed work is retired only after
this analysis and extracts are pushed and archive contents are byte-checked.
Canonical IR, BTF and images are read in place; only the selected modules are
retained.

```sh
python3 archive/experiments/rt-component-runtime/run_loadavg.py \
  --source-group results/rt-loadavg-selection-20261014-01/source-complete.bc.gz \
  --native-group results/rt-loadavg-selection-20261014-01/native-complete.bc.gz \
  --out results/NEW-LOADAVG
python3 archive/experiments/rt-component-runtime/run_vma.py \
  --provider-run results/rt-vma-strict-20261014-01 --out results/NEW-VMA-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_loadavg.py \
  --run results/NEW-LOADAVG --regression results/NEW-VMA-REGRESSION
```

The extractor's missing-state control also reads retained attempt 03. The
compiler bundles and previous control tools are the retained dependencies
listed by the runner, not a new whole-image build.
