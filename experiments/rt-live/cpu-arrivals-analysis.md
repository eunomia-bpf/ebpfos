# Integrate the CPU-utilization arrivals at the next switch point

**358 functions linked in place together (+4), including 255 scheduler
functions (+4) and 103 elsewhere, under one journal. Canonical BusyBox
membership remains 134/1,012.**

The committed P/SC handoff (`90f02f2b5`) verified a common five-body graph:
`cpu_util_cfs`, `cpu_util_cfs_boost`, `sched_cpu_util`, `sugov_get_util` and
`effective_cpu_util`. Four names are new to RT's cohort; the last was already
linked. RT offers every new name together and offers the new complete graph
for the existing name through the same version-update path. This is combined
runtime installation credit, not new compiler admission credit.
[P/SC's scoped source/ABI evidence](../../archive/experiments/p-asm-files/cpu-util-physical-abi-20261017/analysis.md),
[functions](../../archive/experiments/rt-live/cpu-arrivals-data/functions.csv),
[modules](../../archive/experiments/rt-live/cpu-arrivals-data/modules.csv).

The handoff needs the one newly registered checked NULL-task specialization
of `cpu_util`. RT constructs its matching 8,518-entry native image itself,
using the matching registration/inline/machine object set, the exact retained
RT entry substrate, existing generic native-direct optimization, and the same
48 compiler-reserved entry sites. The handoff's older entry object is replaced
as a substrate object; no source function gets a special adapter. All 281
original ordinary initcalls retain source order, the existing probe initializer
makes 282, and the retained RT substrate appends its existing initializer.
The image is cold-booted separately in every guest. No live task/runqueue
layout is changed or migrated. All retained bindings and complete source
field tables are freshly relocated to the execution image before admission.
[Image identities](../../archive/experiments/rt-live/cpu-arrivals-data/images.csv),
[machine inputs](../../archive/experiments/rt-live/cpu-arrivals-data/machine-inputs.csv).

Separate native, normal and forced-failure four-vCPU/2-GiB KVM guests boot
the matching image and each report 8,518 live registrations, with zero
registration/replacement errors. Both compiled arms freshly admit, link,
update and restore all 358 functions together under one journal, with zero
load, cold-link or runtime errors. All 3,580 entry-byte checks pass.
Native completes 2 BusyBox blocks, normal 58 including
2 with the full cohort active, and forced failure
55 complete blocks plus 179 partial-tail bytes.
All complete bodies equal native. The intended failure triggers successful
rollback and receives no successful-workload credit; partial tails receive no
complete-block credit. [Arms](../../archive/experiments/rt-live/cpu-arrivals-data/arms.csv),
[journal](../../archive/experiments/rt-live/cpu-arrivals-data/journals.csv),
[workload](../../archive/experiments/rt-live/cpu-arrivals-data/workload.csv),
[entry bytes](../../archive/experiments/rt-live/cpu-arrivals-data/entry-bytes.csv).

All 354 previous names remain. 338 prior object/IR/field triples remain
byte-identical; 16 previous names select changed graphs, including
the offered `effective_cpu_util` graph. Fresh sites are retained for every
binding. The changed image/source coordinates mean this is not a causal
performance comparison. [Artifact comparisons](../../archive/experiments/rt-live/cpu-arrivals-data/artifact-rebase.csv),
[cohort](../../archive/experiments/rt-live/cpu-arrivals-data/cohort.csv).

The snapshot-sized runner introduced in `74a9739eb` builds both cold endpoints
from every offered name; no hand-maintained capacity or per-function setup is
used. Existing or compiled callers enter through the cold-resolved direct
jump. The manager executes only cold work, with no per-call version lookup,
lock, atomic, table lookup or `bpf_prog_run`. All complete graphs are independently
loaded; repeated shared-library bodies are not extra installed source names.

Actual KVM JIT dumps cover all four arrival roots, their complete library
bodies, native boundaries/callees and native caller edges. Root static sizes:

- `cpu_util_cfs`: 11 JIT instructions / 34 bytes versus 6 native / 23 bytes.
- `cpu_util_cfs_boost`: 11 JIT instructions / 37 bytes versus 6 native / 26 bytes.
- `sched_cpu_util`: 76 JIT instructions / 261 bytes versus 25 native / 94 bytes.
- `sugov_get_util`: 47 JIT instructions / 157 bytes versus 42 native / 134 bytes.

The 3,036-row instruction catalog includes repeated shared bodies,
native/execution-image readbacks and unselected siblings. Its total is not
per-call overhead, and static body sizes are not executed instruction counts.
[Root sizes](../../archive/experiments/rt-live/cpu-arrivals-data/new-code-counts.csv),
[calls](../../archive/experiments/rt-live/cpu-arrivals-data/new-calls.csv),
[callers](../../archive/experiments/rt-live/cpu-arrivals-data/new-native-callers.csv),
[instructions part 1](../../archive/experiments/rt-live/cpu-arrivals-data/new-instructions-01.csv).
[Every thin-wrapper instruction](../../archive/experiments/rt-live/cpu-arrivals-data/wrapper-instructions.csv)
and its [category deltas](../../archive/experiments/rt-live/cpu-arrivals-data/wrapper-delta.csv) distinguish
landing padding, frame setup, argument preparation, calls/tail jumps and returns.
Each CFS wrapper adds six landing/frame/return instructions and needs one
fewer argument-preparation instruction, giving the net five-instruction
root difference. The native wrapper tail-jumps where the JIT wrapper calls
and returns. Three ordinary native caller edges reach `sugov_get_util`; no
decoded direct caller edge is found for the other three arrival roots.
These are static edges, not observed execution hits.
The tiny CFS wrappers retain their extra JIT frame/landing/call-return glue;
shared reader filters, saves and CPU-boundary calls remain. This integration
removes none of those instructions and claims no speedup. The native-direct
pass only repeats the existing single GUP packet-forwarder simplification
while retaining the same 48 reserved entry sites.


An initial host-only preparation lost the copied entry reader executable bit;
restoring its mode reruns the unchanged reader before any replacement is
activated. This is a driver setup failure, not a verifier refusal.
[Diagnostic](../../archive/experiments/rt-live/cpu-arrivals-data/diagnostics.csv).

No timing study is run. Individual hits, state differentials and per-call
median/tail costs remain unmeasured and their cells stay empty. Static source
call edges, verifier admission, successful binding and equal BusyBox output
do not establish that every installed source function executed or had equivalent
effects. Existing P ABI-family measurements keep their historical scope.

Publication uses the existing native text-poke/ftrace synchronization followed
by stop-machine publication per journal transition. This is not a claim that
all text writes occur with CPUs stopped or in-flight frames share an atomic
version snapshot. Both loaded generations remain pinned; full scheduler-frame
drain, physical reclamation, source-effect undo and layout migration remain
open. Rollback restores bindings without reversing prior I/O effects.

LLVM/Clang 18.1.3 emits source BPF v4; the cold manager uses v3. Linux 7.1.8
build 6 retains prior L1/verifier extensions and its inherited 2,048-subprogram
ceiling rather than upstream's 256. No kernel source or verifier semantics,
budget, JIT, cache, interpreter or KOperation changes. The only source graph
re-emission is this scoped retained cohort plus the five-body handoff; the
native oracle image relink is not a whole-image eBPF compilation/admission batch.

Raw: `results/rt-cpu-arrivals-20261017-01/`, final guests in `kvm/`, scoped
JIT/native binary readback in `code/` and per-root tables in `code-focus/`. `arrival-inputs.zip` retains exact P input
IR, objects, fields, source image and registration; `image-inputs.zip` retains
matching machine inputs and image recipes; `runtime-inputs.zip` retains actual
cold executables and frozen source, and references retained generic SDK
dependencies. Current selected
triples and final ELF/bzImage remain canonical in `artifacts/` and
`execution-image/`; unchanged earlier triples keep their preceding canonical
paths. Manifests and native IR/aggregates remain retained. Raw and owned build
scratch retire after evidence and CSV push.

After `064a81b88` and its extracts were pushed, RT removed the owned
CPU-arrivals build leaf and published guest/code/preparation output:
24 paths, 13784 regular files, 1526943744 unique allocated file bytes.
These deep raw citations now name retired output; the committed tables retain
observations. All 1076 current artifact/image references remain hash-identical;
all 6 own/dependency archives pass CRC checks and the three native IR/aggregate
streams pass gzip checks. Canonical manifests, images, function triples and
source/input archives remain, with two reusable RT build roots.
[Retirement inventory](../../archive/experiments/rt-live/cpu-arrivals-data/retirement.csv).
