# Replay the pipe/allocation native-import class through the framework

Raw: `results/rt-pipe-imports-20261018-01/`.

The shared image command now selects existing checked declarations directly
from actual missing-extern refusal receipts. It finds11 usable exports across
the pipe and allocation cuts, preserving all declaration metadata and context
flags. Six imports lack checked declarations, two need providers absent from
the current native image, and none is synthesized or treated as admitted.
This is build-input selection, not a verifier, interpreter, JIT, code cache or
new execution permission. [Command](../rt-component-runtime/README.md),
[every declaration outcome](pipe-imports-20261018-01-data/refusals.csv),
[complete selected native set](pipe-imports-20261018-01-data/native-set.def).

The scope is46 original pipe definitions plus23 allocation-related roots,
65 distinct names because four belong to both lists. These are the existing
source cuts, not a whole-image eBPF run. Native Linux header dependencies953
objects are refreshed using their configured recipes; kernel code stays pinned
to ed435a749 and no kernel change or new KOperation is made. The executable is
L1-capable Linux7.1.8#6. Clang/LLVM18.1.3 and existing verifier limits remain.
Native/compiled runtime boots are separate on the same45-declaration image;
only the compiled arm loads target graphs.

## Class result and complete-unit limits

| Scope | Compile | Complete admission | Entry prepared |
|---|---:|---:|---:|
| Pipe46, actual direct source callees retained |25→25|6→8|4→6|
| Allocation-related23, preceding original-body scope |18→18|2→4|1→1|

All prior admissions remain. New pipe admissions are pipe_lock and pipe_unlock;
new allocation admissions are post_alloc_hook and warn_alloc_show_mem. Their
native entry restrictions still apply: the latter two cannot be prepared at
an eligible own entry. They receive no link or automatic caller-coverage credit.
Several imports now reach real trust/nullability/layout checks or expose a
later missing callee; they are not called successfully admitted because an
earlier missing import cleared. [Every before/after root](pipe-imports-20261018-01-data/source-comparison.csv),
[counts](pipe-imports-20261018-01-data/source-counts.csv).

Seven entries prepare; the shared named service links five together and
retains all60 other outcomes. pipe_lock's actual replacement-context load
refuses and gfp_pfmemalloc_allowed retains a cold context refusal. **Five active
entries→0→5→0**,25 entry-byte checks, matching decoded targets and all native
prefixes restored. Independent entry journals/quiescence remain; this is not
one atomic65-name transaction or a complete pipe/allocation replacement.
[Bindings and receipts](pipe-imports-20261018-01-data/live/readback.csv),
[every refusal](pipe-imports-20261018-01-data/outcomes.csv),
[class totals](pipe-imports-20261018-01-data/refusal-classes.csv).

All five names already exist in the checked whole-image union. Thus this step
adds **zero names**, leaving **3,568 linked names /271 witnessed entries**.
Pipe's current cut improves4→5 linked helpers out of46 definitions; the prior
full three-unit allocation inventory of305 definitions/24 links is not rerun
or promoted to a newer-image complete-unit claim. Six byte-identical foreground
workload windows match native. Calls reach the actual pipe_unlock Linux entry:
72 positive compiled calls, all on the foreground CPU0; the other four linked
entries remain unobserved. Instrumented counters establish execution only;
individual state/effect equivalence and per-call median/tail remain unmeasured.
[Functions](pipe-imports-20261018-01-data/live/functions.csv),
[headline](pipe-imports-20261018-01-data/headline.csv),
[throughput](pipe-imports-20261018-01-data/throughput.csv).

## Keep ordinary traffic alive during switching

The common batch interface accepts --background-workload: the same shell job
starts on CPU1 in the native and compiled guests before the foreground control
sequence, obeys a stop marker, drains and exports its status. An error fails
shared readback even if foreground commands succeed. This adds no routing work
to ordinary calls and retains all normal verifier, context and rollback checks.
Two host lifecycle controls check drainage and an actual exit7 error; all22
related host controls pass.

The initial background workload repeatedly hashes a small payload through
ordinary BusyBox anonymous pipes. All353 native and3,088 compiled iterations
pass; the compiled log observes every command-completion phase0…4. This is
live application traffic through the switching interval, but **no compiled
pipe_unlock call is observed on CPU1**. Its72 witnesses are foreground calls.
A later FIFO workload will test the background entry path rather than inferring
it from anonymous-pipe progress. [All bounded checks](pipe-imports-20261018-01-data/background-checks.csv),
[phase coverage](pipe-imports-20261018-01-data/background-phases.csv),
[host controls](pipe-imports-20261018-01-data/host-controls.csv).

The matched pair takes24.8885s for staging/boot/execution/export: about723
revalidated links/hour and **0 new linked names/hour**. This excludes native
image construction, compilation and preparation; it is not sustained whole-image
throughput or per-call cost. Native executes one foreground window and compiled
five, so background iteration rates are not compared as a speedup.

## Retained failures and inputs

The first manually selected45-declaration image links. Its class output matches
all automatic selector records exactly. The first automatic resume then fails
because the cold linker refuses an existing image directory; this failure is
retained as image-auto-existing-diagnostic plus image-final-existing.log. The
shared command now accepts --image-output for a fresh destination while keeping
its current image and native object recipes. The final actual automatic command
and the two admission guests/runtime pair use that new output. No failed build
is a KVM admission or activation. [Exact inputs](pipe-imports-20261018-01-data/identities.csv).

Disk: retired1,915 own pushed raw files,31,368,700 logical bytes, from26 prior
PoC/diagnostic directories after5bf5192de was pushed. The old pipe/allocation
class receipts and current source/image inputs remain active.
[Retirement](pipe-imports-20261018-01-data/retirement.csv).

The distinct-algorithm immutable shared-object result remains191e9edee. Mutable
shared-state writer compatibility, worker/IRQ routing, descriptor transfer,
layout migration, joint effect rollback and complete functional paths remain
open. None is inferred from this source-identical helper-class replay.
