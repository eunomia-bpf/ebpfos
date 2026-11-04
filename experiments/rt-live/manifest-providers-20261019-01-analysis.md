# Provider intake for explicit source versions and unavailable native calls

Raw: `results/rt-manifest-providers-20261019-01/`. The shared source command
previously rejected --manifest with --provider-refusals before compilation.
The actual old command/exit2 remain in before-start/before-result.json.gz.
This interface restriction did not protect an ABI or admission property.
Explicit source-version manifests now use the same finite provider-intake
stage as name lists, retaining all original rows, source versions and IDs.
New configured-C providers receive IDs after the largest existing ID.
Relative source and source_build paths resolve against the original manifest;
source_command stays relative to its configured Kbuild directory.

The provider collector now also recognizes selected callers' actual
“calling kernel function F is not allowed” load stops. It requests F's
original configured C body for compilation; it does **not** register F,
change native-call permission, replace the call with a stub, or accept its
body without the ordinary compiler, complete verifier and source/ABI join.
Admitted records, foreign callers and compiler-only diagnostic strings remain
outside the discovery. Discovery stays one finite saved wave, with no recursive
pipeline growth or whole-image eBPF batch. [Requests and next stops](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/providers.csv).

## Scoped execution

The preceding73-row pipe/allocation manifest is retained exactly, including
its eight prior provider requests. Saved actual load refusals request three
more bodies: alloc_fd, folio_wait_bit_common and kmem_cache_alloc_noprof.
The first two compile; kmem_cache_alloc_noprof retains its native-boundary
refusal. The actual pin's configured C source files are copied into the retained
SDK; their hashes and recipes are in raw inputs.json.gz. Kernel remains
bb9c7a44d; image72, compiler0d3c5f9ab with NULL64391e131, entry tools and source
frontend stay the same as [a952a8dd1](source-interfaces-20261019-01-analysis.md).
No new native registration, KOperation, verifier semantics, budget, pointer
permission or per-call operation is added.

The public tools/rt.py source --manifest ... --provider-refusals ...
--component-closure --through run path performs compilation, complete graph
admission, source-checked provider joining, entry preparation and the common
named switch. **76 selected, 47 compiled, 13 complete admissions, 8 prepared,
6 linked**. All13 prior complete admissions retain. alloc_fd exposes a real
“R1 must be referenced or trusted” obligation; folio_wait_bit_common next lacks
__trace_set_current_state. Those bodies are not promoted to linked successes.
[All paired outcomes](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/comparison.csv),
[complete refusal classes](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/refusal-classes.csv).

Separate native and compiled KVM guests run ordinary BusyBox FIFO traffic
while the same six eligible entries settle **6→0→6→0**. Thirty entry-word
checks, twelve decoded nonzero destinations and six native-equal foreground
windows pass. Background checks pass: 297 native/2490 compiled.
The removable observer records **1786 compiled pipe_unlock calls**; the other
five entries have zero observed calls. There is no per-function differential
or per-call median/tail claim, and no new timing study.
[Readback](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/live/readback.csv),
[actual function observations](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/live/functions.csv),
[background checks](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/background.csv).

**New linked names0**, frozen3552-name baseline unchanged; this is not a
current whole-image recount or simultaneous activation claim. New-link rate
is0/hour across141.429s of source-through-runtime work. Complete pipe
and allocation replacement and mutable PoC6 remain unaccepted. The preceding
getgroups service's measured per-client benefit and adverse joint tails are
unchanged; this framework step supplies no new application-benefit credit.
[Guest revalidation rate](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/throughput.csv),
[full interval](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/interval.csv).

## Controls and remaining work

Thirty-five host controls pass before the KVM replay; code review then finds
that relocating an explicit manifest must preserve relative source_build as
well as source paths. A targeted relative-path control and the full36-control
suite pass after that repair. All73 actual absolute source/build rows are
identical before/after normalization, so that path repair changes no input
or command in the completed KVM replay. These host controls are diagnostics,
not extra guest evidence. [Controls](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/controls.csv).

The source-prototype refusal for round_pipe_size_ul remains. Reading the
actual extracted caller shows a function-address declaration without source
debug/prototype metadata, while its real provider retains its source signature.
Matching physical scalar registers cannot replace that missing source evidence.
The next compiler repair should retain actual declaration metadata through
component extraction; no equality or native prototype check is relaxed here.
Other pointer/reference, indirect-target, native-boundary and context refusals
remain explicit. The three requested providers are not complete functional units.

Raw contains the two complete KVM outputs, actual source/compiler/loader
failures, immutable source manifests and selected compiled products. The shared
report-batch reader generates these key CSVs below1MB each. Disk: two RT roots
remain below3GiB; this step's raw is retained until analysis/extract publication.
The previous26 duplicate extracts/24,949,567 logical bytes were retired after
pushed1262baf89; no foreign raw or build tree is removed.

After1e2e60f44 andthe predecessor analysis are confirmed pushed, retire
2771 inactive owned build/raw files/87,203,166 logical bytes
from the predecessor source-interfaces work. Keep its manifest, complete verdicts,
source selection/provider requests andsummary, plus the current76-row build/raw.
The actual callback caller/provider IR andoriginal callback definition remain
compressed in this run's metadata-diagnostic/ for the next compiler repair.
Earlier full raw-output extraction is now historical;its committed analysis/CSVs
remain. [Retirement](../../archive/experiments/rt-live/manifest-providers-20261019-01-data/retirement.csv);full inventory
is raw retirement.json.gz. Two RT roots remain below3GiB.
