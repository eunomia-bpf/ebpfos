# Sleepable source closures at per-process syscall entries

**Two process groups run two source-derived versions of four real kernel
exports on one KVM kernel, including newly linked `__x64_sys_time`.** Both
groups execute BusyBox file workloads, fork/exec, swap their views and restore
native bindings. This advances the previous three-export task demo; it remains
same-source O0/O2 specialization, not two different scheduler algorithms.
The separately measured common cohort is **2,422 entries together, scheduler272,
canonical BusyBox147/1,012** in [Batch30](image-intake-analysis.md#batch30-three-memory-arrivals-one-additional-busybox-path-member).
The frozen named union moves2,436→2,439 from that cohort, then→**2,440** from
the new real task entry. These are historical distinct names, not2,440 active
in one guest. The four task exports are already represented except time.
[Scope table](../../archive/experiments/rt-live/task-syscall-context-data/named-scopes.csv).

The [task-view publication service](../../kernel/kernel/ebpfos/views.c),
kernel commit `b63b2cdf8`, changes only cold task-view publication. It
accepts an actual sleepable `BPF_PROG_TYPE_SYSCALL` graph with attach type0,
alongside the existing non-sleepable TRACING/REPLACE form. It retains component,
verified-global name/prototype/argument requirements, reachable-helper/callback
and implicit-RCU restrictions. It accepts only real syscall-table exports and
keeps the native `bpf` origin guard. No caller supplies an entry address.
The [shared loader](ondemand_switch.cpp) supplies this verifier domain explicitly;
there is no fallback that relabels a refused native-entry program. The binding
domain remains x64 syscall-root closures with CFI disabled; arbitrary interior
functions and worker/IRQ entries require their caller/context composition. Publication
resolves all addresses once, and task/file leases retain the graphs. This
extension adds zero instructions to dispatch or component calls. The existing
task-table pointer load and indirect call remain. No new verifier rule, budget,
JIT, KOperation or performance measurement is introduced.

Three final four-vCPU/2GiB guests run the original native oracle separately,
then native bindings and compiled bindings on the new image. **3,096 functional
rows pass**, with controller0/errors0 in each guest. Each group reaches the
same phase barrier after selection: native/native, O0/O2, native/O2, then O2/O0.
Each phase includes a fork/exec child that closes view descriptors and a
BusyBox shell that inherits the selected view. The groups share one inherited
anonymous mapping; all eight leader-written cells match after completion.
Parent view descriptors and observer links remain live until the groups finish;
this is not an isolated task-only or sleeping-frame lifetime check.
Each of24 BusyBox blocks performs eight file-copy/compare/read/remove iterations;
all complete outputs equal the native oracle. No test entry invokes a component
body. [Arms](../../archive/experiments/rt-live/task-syscall-context-data/arms.csv),
[functional rows and clock brackets](../../archive/experiments/rt-live/task-syscall-context-data/functional.csv),
[BusyBox outputs](../../archive/experiments/rt-live/task-syscall-context-data/busybox.csv).

The removable entry observers record **810/810 expected compiled calls** across
36 PID/version/function cells; both native arms observe0. Calls are165 each
for scheduler priority max/min,240 for the mmap entry and **240 for time**.
The syscall queries and mmap wrapper retain original policy/allocation callees;
this is not a replacement of the scheduling or allocation algorithm. Time
checks cover successful user-memory writes and `EFAULT` for address1. Its
nondeterministic value is checked against bracketing coarse realtime reads,
not assumed equal across separate boots. Full individual state/effect
equivalence remains unproved. [Exact routing](../../archive/experiments/rt-live/task-syscall-context-data/routing.csv),
[per-function counts and unmeasured costs](../../archive/experiments/rt-live/task-syscall-context-data/routing-summary.csv).

The two non-oracle guests each retain16 refused selections, two final native
restorations, incomplete/duplicate publication refusals and **8/8 released
program graphs** after producers, probes, views and tasks close. Invalid
selections leave the old routing intact, as witnessed by the same exact call
counts. These are bounded lifetime and binding-rollback checks. They do not
undo previous time stores, memory effects or queued kernel work.
[Selection](../../archive/experiments/rt-live/task-syscall-context-data/selection.csv),
[publication](../../archive/experiments/rt-live/task-syscall-context-data/publication.csv),
[graph release](../../archive/experiments/rt-live/task-syscall-context-data/released.csv).

The final before/after cold matrices keep18 cases each. Time remains refused
in the non-sleepable replacement context, but its syscall-context form now
publishes. The final matrix loads14 programs, publishes7 views, retains every
published graph after producer-FD close and releases14/14 graphs. Extra argument
bounds refuse with `EPROTOTYPE`; unsupported helpers and direct/callee/callback
implicit-RCU shapes refuse cold with `EOPNOTSUPP`. Sleepable verification itself
refuses the three RCU calls without protection. The explicit-RCU control
remains eligible. Synthetic control exports are **never selected or invoked**.
The old image's implicit-RCU cold acceptances demonstrate why this task image
also integrates P's already landed context and argument guards; they are not
retained as safe binding claims. [Complete cold controls](../../archive/experiments/rt-live/task-syscall-context-data/cold-controls.csv).

The image uses P's retained native IR with implicit-RCU bookkeeping and current
argument matching, plus rebuilt task initialization/fork/syscall units and the
new publication policy. It keeps the complete retained registration declarations,
appends the two existing task-service ABI closures, preserves all284 ordinary
initcall selectors, relocates per-CPU metadata against the final ELF, then passes
the unchanged strict storage finalizer. All178 task members and97 auxiliary
members retain named offsets/extents and record sizes. The first recursive LLVM
aggregate-shape comparison did not match; the named C debug-record audit is the
layout evidence, not a claim of identical LLVM type shapes.
[275 layout rows](../../archive/experiments/rt-live/task-syscall-context-data/layouts.csv),
[actual image identities](../../archive/experiments/rt-live/task-syscall-context-data/retained-images.csv).

The first cold boot used unrebound old-image objects: numeric KOperation41264
named `ud2_terminal` in that source image but `percpu_add32` in the new retained
BTF. Four original-export loads stopped before instruction0. The existing
generic image linker and field relocator remap all four source IR/authority
sets by actual names/prototypes/storage; both O0/O2 objects are then re-emitted
and stock-verified. There is no new operation or bytecode rewrite concealing a
verifier stop. Final objects differ from the earlier refused ELF while retaining
the same original source logic. Actual loaded JIT and native dispatcher dumps
are retained: policy wrappers49/37 instructions, mmap90/84, time52/43 for
O0/O2. These are code counts, not per-call cost or native-parity evidence.
[Static counts](../../archive/experiments/rt-live/task-syscall-context-data/code-counts.csv),
[instructions](../../archive/experiments/rt-live/task-syscall-context-data/instructions.csv).

Earlier attempts remain explicit in [all15 task-guest outcomes](../../archive/experiments/rt-live/task-syscall-context-data/all-arms.csv).
The first BusyBox extension had no `/tmp`, giving eight shell setup failures
per guest; `mkdir -p` corrects the setup. One subsequent native arm had32 failed
time brackets although the return/write/errno agreed. Source review found
`time()` reads `tk->xtime_sec`, so bracketing it with high-resolution realtime
was an invalid oracle. The final test uses `CLOCK_REALTIME_COARSE` and records
both bounds; all three final guests pass. The failed rows remain in the output
archive. Earlier host failures include omitted `mm/internal.h`, an unsupported
wildcard/init-stub selector and a missing LLVM diagnostic header. Complete
recorded source dependencies and exact initcall identities correct them;
none is reclassified as a verifier rejection. Unverified optimized-away cold
control exports were also corrected before the final contract matrix.

PoCs5/6 remain **not accepted**. The [explicit compatibility obligations](../../archive/experiments/rt-live/task-syscall-context-data/compatibility-obligations.csv)
separate checked representation and task leases from unresolved synchronization,
lock order, callbacks, in-flight calls, migration and effect rollback. The new
sleepable domain has no deterministic sleeping-frame witness here (`USERFAULTFD`
is disabled), no queued-descendant/layout composition and no two stateful
scheduler implementations with checked shared invariants. This is an actual
source-entry framework improvement and named headline gain, not acceptance of
those wider PoCs. Their time-box remains21:26UTC; the18:49UTC checkpoint precedes
that deadline. No new timing samples exist for any of these four functions.

Raw:`results/rt-task-syscall-context-20261017-01/`. The [CRC-read archives](../../archive/experiments/rt-live/task-syscall-context-data/archives.csv)
retain controller/kernel source closures, executed binaries, original/rebound
IR and field authority, all fifteen guest outputs, refusals, native IR/machine
members and build/guest commands. The final image pair and four canonical
version artifact sets remain outside the build tree. LLVM18.1.3/BPFv4 and the
inherited2048-subprogram/one-million instruction limits are unchanged. This
image is distinct from runtime358 used by Batch30; no cohort sum across boots.
Previous pushed RT cleanup5913fc801 removed39,631 files/248,147,968 allocated
bytes. This step's duplicates retire after the parent analysis/extract push.

After `4078c87b9` pushed both reports and extracts, combined [retirement](../../archive/experiments/rt-live/image-intake-data/batch-30/retirement.csv) removed 47,880 completed files/1,116,962,816 allocated bytes from owned arrival,task-native build and raw paths. All 7,285 canonical cohort/repair/task-version artifact references,three execution-image pairs and compressed replay archives remain hash-identical;all retained ZIP CRC readbacks pass. [Checks](../../archive/experiments/rt-live/image-intake-data/batch-30/retirement-checks.csv). Raw paths above are now historical;two reusable RT roots remain below3GiB.
