# Generate the table owner's view reference, 2026-10-17

The C++ BTF [binding compiler](../../tools/componentizer/plan/ops-bindings.md)
now emits typed owner preparation and release helpers. Preparation acquires
the selected immutable view, resolves every requested export in a temporary
table, then stores the table and retained view in the unpublished owner.
Failure drops any acquired reference and leaves the entire owner unchanged.
Release clears the view member and drops its reference. The C compiler checks
the operations and view member types and refuses overlapping storage. The
caller still supplies the owner contract and calls release only after ordinary
object references exclude all operations callers. This factors the existing
native glue into generated code; it does not infer that release condition.

The native diagnostic factory now uses these helpers for construction, later
failure cleanup and final file release. Linux's normal file/VMA references
keep each table and its code view alive. The source-discovered owner layout,
projection bitcode, transformed original constructor bitcode and complete
73-byte constructor object remain unchanged. All five original blocks and
`touch_atime` remain. [Publication](../../archive/experiments/pp-process-versions/lease-data/constructor-publication.csv),
[lowering](../../archive/experiments/pp-process-versions/lease-data/projection-lowering.csv).

Eight new host controls pass. Ten reference/table transitions cover invalid
descriptors, missing or ambiguous second exports after a first slot resolves,
unchanged failed outputs, selector closure/reuse, old/new owners, repeated
release, unpublished source aliasing and balanced references. Wrong view/table
types and overlapping owner fields fail C compilation. All twelve earlier
binding controls pass. These are host diagnostics, not Linux lifetime proofs.
[Controls](../../archive/experiments/pp-process-versions/lease-data/lease-controls.csv), [references](../../archive/experiments/pp-process-versions/lease-data/lease-references.csv),
[regressions](../../archive/experiments/pp-process-versions/lease-data/binding-regressions.csv).

Separate four-vCPU/2 GiB KVM guests pass the native oracle and compiled policies.
Two UID/GID-1000 BusyBox groups select memory policies 1/2, then 2/1, while
sharing the inode and page cache. Each guest passes 96 real split requests,
48 shared-alias and 48 private-copy checks. All 32 ranges attach during
construction; 16 observations preserve 104 untouched table bytes. Existing,
new and transferred files keep their expected versions. Child mappings retain
all three program IDs after files, selectors and parent mappings close;
IDs disappear after the final child VMA release, without a physical JIT-free
claim. The compiled guest additionally makes two constructions through a real
view lacking the memory export. Both return `ENOENT` after view acquisition;
final shared-program disappearance detects a leaked failed-view reference.
[Outcomes](../../archive/experiments/pp-process-versions/lease-data/factory-outcomes.csv), [refusals](../../archive/experiments/pp-process-versions/lease-data/lease-kvm-refusals.csv),
[lifetimes](../../archive/experiments/pp-process-versions/lease-data/factory-lifetimes.csv).

The unchanged 60-byte ordinary `__split_vma` callback prefix adds zero version
selection instructions. Callback-plus-loop cell medians span 2.148–3.066 ns
compiled versus 2.734–3.066 ns native; 11 of 96 compiled medians are slower.
Maximum window averages are 46.046/30.050 ns. Each guest times 1,572,864 calls,
16 windows of 1024 per cell, outside construction/release. These shared-host
observations give no causal speedup, whole-system-call cost or individual-call
tail. The policy/shared graphs retain 8/18/14 processed verifier instructions
and two functions each. [Caller](../../archive/experiments/pp-process-versions/lease-data/call-path.csv),
[costs](../../archive/experiments/pp-process-versions/lease-data/factory-costs.csv), [graphs](../../archive/experiments/pp-process-versions/lease-data/factory-programs.csv).

All 272 retained RT bindings, including 230 scheduler functions, restore;
2,062 entry-byte checks pass and 38 complete compiled BusyBox blocks match
native. All 272 BPF objects and write-authority tables match the prior cohort;
261 bitcodes match. All 272 native sites move while keeping their native BTF
function IDs. This focused re-emission gives no new admission, shared-function
timing or per-function execution-hit credit. Newer RT cohorts remain separate.
[RT workload](../../archive/experiments/pp-process-versions/lease-data/shared-runtime.csv), [reuse](../../archive/experiments/pp-process-versions/lease-data/reuse.csv).

Raw evidence: `results/pp-lease-host-20261017-01/`,
`results/pp-lease-controls-20261017-01/`,
`results/pp-lease-regression-20261017-01/`,
`results/pp-lease-image-20261017-01/`, and
`results/pp-lease-kvm-20261017-{01,02}/`. Preparation 01 was explicitly killed
after controller/worker compilation and before guest launch: inspection found
incoming view descriptors must be copied before selector 127 is replaced.
Its original receipt incorrectly says before controller compilation; a separate
correction retains the successful build logs. No alias failure or execution is
claimed for 01. Only corrected 02 runs KVM. Exact sources, generated C, tools,
configured headers, relative includes, original LLVM, objects, commands,
logs and report inputs are retained. [Attempts](../../archive/experiments/pp-process-versions/lease-data/attempts.csv).

Product tools are Clang/LLVM 18.1.3 and libbpf's C API. Execution uses retained
RT Linux 7.1.8 build 6 with earlier L1/verifier extensions and its inherited
2,048-subprogram ceiling, unchanged by PP. Constructor, factory and generated
owner helpers remain native diagnostics, with no eBPF admission credit. The
owner layout/fields, factory entry and extracted source remain supplied;
source association alone supplies no general table-identity or ownership/lifetime
proof. Automatic release placement, task-entry
routing and larger/contextful components remain open. No PP kernel, verifier,
JIT or budget change and no whole-image compiler batch.

After evidence commit `302e0edea` was pushed, all four owned build trees
were removed with no live process references: 1,403,494,400 allocated regular-file
bytes (1338.5 MiB), counted by unique inode rather than net filesystem
reclamation. All 36 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/lease-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
