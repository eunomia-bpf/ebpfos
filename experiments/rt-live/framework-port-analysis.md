# Shared named global/task pipeline (2026-10-18)

`python3 tools/rt.py` is the shared command, documented in
[the runtime README](../rt-component-runtime/README.md). Global batch replay
now defaults to the resident named service. Caller-task selection uses that
same JSON-lines protocol and candidate loader; the old per-process component
loader also calls the common loader. KVM transport and batch orchestration
moved from experimental runners to `runtime/`; old imports remain wrappers.
The existing compiler prepares explicit source manifests, the actual live
load verifies against the execution image, and L1 checks entry/context
compatibility. No verifier, budget, JIT, code cache or kernel change was made.

The scoped run is `results/rt-framework-port-20261018-01/`. `inputs.zip`
retains exact target objects, authority tables, SDK, cold adapters, final rebuilt
binaries, plans and command lists; `outputs.zip` retains all sixteen boot
exports, initial failures and host receipts. The final eight successful arms
are native/compiled pairs for `task-final`, `task-observed-final`, `batch`,
and `file-regression`. Archives and small key extracts live alongside this
analysis in [framework-port-data](../../archive/experiments/rt-live/framework-port-data/arms.csv). Raw output
is untracked; archives remain after expanded duplicates are retired.

The native oracle boots separately on the retained L1-capable Linux7.1.8#6
image (SHA256 `3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`),
with no target publication. Both arms use KVM, four vCPUs,2GiB and TSC
readbacks. Controllers/managers are rebuilt using Clang/LLVM18, the retained
libbpf and image headers. Replacement objects are the previously compiled
Linux-source candidates from `results/rt-file-snapshot-fork-20261018-01/inputs.zip`
and `results/rt-link-interface-20261018-01/inputs.zip`; this step changes their
loading/switch framework, not their algorithms. Existing checked native
boundaries and current-image verifier loads remain authoritative.

## Results

Two concurrent named task sessions each offer32 functions and select31
exports,62 task bindings together. The x86-64 `sync_file_range2` candidate
refuses with `missing_native_entry`, errno-2; the other names proceed.
Each session links31, unlinks `mmap` to30, rolls back to31, then rolls back
to native. `exec` children inherit the selected view, share a real file inode
through descriptor aliases, and rendezvous in each phase. The eager variant
populates four PTEs for read-only shared mappings, while the demand variant
starts with none. Removing/restoring `mmap` changes that policy as expected.
The same-source policy is made explicit in the separate native oracle.

Both the counter-free and counter-observed task pairs pass all eight phase
byte comparisons and736 workload checks per arm (2,944 checks across four
arms). [Commands](../../archive/experiments/rt-live/framework-port-data/commands.csv),
[checks](../../archive/experiments/rt-live/framework-port-data/checks.csv) and
[differentials](../../archive/experiments/rt-live/framework-port-data/differential.csv) retain the readback.
The removable observer records22 actual calls total across `mmap`, `munmap`,
`ftruncate`, and `sched_get_priority_max`,11 per group; it attaches successfully
to all four requested exports in each session. The other linked exports are
not credited as individually executed by this workload.

The global snapshot batch uses the same named service: five native entries
link, unlink, and roll back through5→0→5→0 active entries. All five workload
windows match the separately booted native window. There are25 successful
entry-byte checks. Five offered bodies retain execution-context refusals
(errno-95); this port does not relax that boundary. The shared file
component regression is rebuilt with the new common candidate loader and
passes8,142 child checks per arm plus its supervisor checks: zero reported
errors,31 exports per selected group and41 loaded graphs. Both ordered child
check tables match native exactly. An additional global/task pair rerun after diagnostic-only resource-refusal
classification preserves these results; the earlier pair exports remain under
`batch-before-refusal-labels` and `task-observed-before-refusal-labels`. The existing alias inverse, handover,
fork ownership and snapshot checks remain successful.

The [cost table](../../archive/experiments/rt-live/framework-port-data/sampled-cost.csv) reports every linked
name in these cuts with timings unavailable. This is a counter-only step;
no new timing study ran. Selection and child draining occur on the cold
path. The port adds no instruction to ordinary component calls, but does
not establish zero total overhead or a native-cost distribution.

The [frozen committed WK union](../../archive/experiments/rt-live/framework-port-data/headline.csv) is3,283
functions; RT gain is0. This is a metadata union of prior checked cuts,
not3,283 simultaneous entries or a whole-image execution claim. No whole-image
batch ran. The interface migration advances the requested framework, while
PoCs5/6 and the conflicting-policy usefulness experiment remain unaccepted.

## Failures and limits

The first `task` pair has two failed `initial-ptes` checks: the fixture
requested writable mappings although the retained eager specialization
requires exactly read-only shared mappings. Disassembly shows the protection
and flag predicates. Only the fixture was corrected; all failed outputs remain
in the raw archive and [failure extract](../../archive/experiments/rt-live/framework-port-data/initial-failures.csv).
The first observed pair (`task-observed`) supplies an incomplete observer
plan. Both controllers return2 before target publication; no workload or
execution credit is assigned. The final plan includes the existing required
result-width/scalar fields. The exported readback now checks controller
status before attempting workload comparisons, so this failure reports its
actual cause rather than a missing output file.

Code review also corrected the new task adapter's distinction between a
constructor returning errno-1 and the native-selection descriptor-1. Failed
construction must never publish native selection as if it had succeeded.
This was found before KVM and is not claimed as an observed injected failure.

[Compatibility obligations](../../archive/experiments/rt-live/framework-port-data/compatibility.csv) are checked
only for this bounded shared-inode fixture and unchanged layouts. The global
adapter retains independent per-function L1 journals/visibility points; a
named list is not an atomic whole-module cutover. The task adapter composes
one immutable view and selects only the calling controller; children inherit
it. It does not select remote PIDs, propagate to workers/IRQs, establish
arbitrary cross-version invariants, migrate layouts, or invert application
effects. Workload children drain before subsequent switching; existing kernel
leases protect retained frames. Exact physical code retirement remains open.
Catalogs are fixed per session; streaming multi-snapshot/version-refresh work
still uses the explicit legacy mode and has not been ported in this step.

The successful step is a common command and shared loading/switch mechanism,
including per-name refusal and recovery reporting. It is not completion of
two different compatible algorithms, agent evolution, or usefulness experiment2.

After `16671d407` and its extracts were pushed, retirement removed3,879 owned
build/expanded-raw files (166,898,214 logical bytes;179,486,720 summed allocated
path bytes). No RT build tree remains. Both retained archives pass CRC/SHA256
readback unchanged, and the22 sampled calls,2,944 task checks,8,142 file
differential rows and25 entry-byte checks remain readable.
[Removal](../../archive/experiments/rt-live/framework-port-data/cleanup.csv),
[remaining builds](../../archive/experiments/rt-live/framework-port-data/remaining-builds.csv), and
[archive readback](../../archive/experiments/rt-live/framework-port-data/post-retirement-readback.csv) record this.
