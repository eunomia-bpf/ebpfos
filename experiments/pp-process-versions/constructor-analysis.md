# Retarget the original Linux constructor, 2026-10-16

The generic C++ LLVM [constructor pass](../../tools/componentizer/plan/ops-constructor.md)
now retargets the operations-table store in the original, unmodified Linux
`generic_file_mmap_prepare` definition. Its five basic blocks, `touch_atime`
call, read-folio refusal and other instructions remain. One constant-table
store instead receives the already bound table from the file owner. The
read-only C projection is inlined: 22 original instructions become 27, with five
cold pointer-projection instructions. The handwritten `policy_file_prepare`
wrapper is absent. Native code contains only the original entry instrumentation
and `touch_atime` call, with no call to the old constructor or projection helper.
[Lowering](../../archive/experiments/pp-process-versions/constructor-data/constructor-lowering.csv),
[native calls](../../archive/experiments/pp-process-versions/constructor-data/constructor-calls.csv).

The pass has no Linux function/member cases. It takes an extracted definition,
a constant operations record and a typed owner projection. Another equally sized
record, a writing projection and a projection rooted in a global all refuse.
64 host comparisons preserve results and source-side effects, including NULL
owners on the original refusal path. These are host diagnostics, not proof of
all Linux constructor behavior. An actual earlier compiler accepts the global
pointer counterexample; the final origin check refuses it and leaves the valid
constructor object byte-identical. [Controls](../../archive/experiments/pp-process-versions/constructor-data/constructor-controls.csv).

Raw host evidence: `results/pp-constructor-20261016-01/`. The first five checks
used a simpler constant-global fixture; a rerun reused filenames and overwrote
that initial variant before publication. Current sources/logs describe the final
controls. The refined counterexample's earlier acceptance is separately archived;
the initial variant is not independently replayable from retained files.

Image01 at `results/pp-constructor-image-20261016-01/` stops before linking:
parsing two modules into one LLVMContext renamed a record, despite its matching
source identity/layout. The repaired compiler uses source declarations and
the linked layout; image02 (`results/pp-constructor-image-20261016-02/`) builds.
Final image03 (`results/pp-constructor-image-20261016-03/`) refreshes the compiler with
argument-origin checking and regenerates initcall selectors. Its valid constructor,
projection and diagnostic-owner objects match image02 byte-for-byte. Only 03
runs in KVM. Source bitcode, tools/headers, commands, binaries and failures remain.
The first report stops after its 21 inherited tables because a text-only helper
tries to decode an object file as UTF-8; its source/error are retained. The
corrected read-only report generates 24 tables.
[Attempts](../../archive/experiments/pp-process-versions/constructor-data/attempts.csv).

Separate four-vCPU/2 GiB native and compiled KVM guests pass at
`results/pp-constructor-kvm-20261016-01/`. Two UID/GID-1000 BusyBox groups use
memory policies 1/2, then 2/1. All 96 real split requests, 48 shared-alias checks and
48 private-COW checks pass per guest. All 32 policy ranges receive their table
through the transformed Linux mmap constructor, without post-mmap attachment.
All 104 bytes outside the bound eight-byte slot match the original 112-byte
operations table in 16 observations across the guests. Existing files keep their
version; new files capture the new view; peer files keep their sender's version.
VMA references retain all three compiled policy/shared program IDs after selectors,
descriptors and parent mappings close; all three IDs disappear after child exit. BusyBox
`dd` reads matching peer-file bytes; C workers issue the split requests.
[Results](../../archive/experiments/pp-process-versions/constructor-data/factory-outcomes.csv),
[tables](../../archive/experiments/pp-process-versions/constructor-data/table-preservation.csv), [leases](../../archive/experiments/pp-process-versions/constructor-data/factory-lifetimes.csv).

Callback-plus-loop cell medians span 2.148–3.330 ns compiled versus
3.037–4.907 ns native; none of 96 compiled medians exceeds its native partner.
Maximum window averages are 51.280/147.904 ns respectively. Each guest runs
1,572,864 timed calls in 16 windows of 1024 calls per cell. Construction and
projection are outside that timer. These shared-host results establish no
general speedup, syscall cost or individual-call tail. The allowance/field/shared
graphs verify at 8/18/14 processed instructions, two functions each, under
unchanged limits. [Costs](../../archive/experiments/pp-process-versions/constructor-data/factory-costs.csv),
[windows](../../archive/experiments/pp-process-versions/constructor-data/factory-samples.csv), [graphs](../../archive/experiments/pp-process-versions/constructor-data/factory-programs.csv).

The original 60-byte `__split_vma` caller prefix is unchanged: zero added
per-call selection instructions. All 272 shared RT bindings
(230 scheduler) restore; 2,062 entry-byte checks pass and 35 complete compiled
BusyBox blocks match native. No new shared-function timing or per-function hit
credit is claimed.
All 272 shared BPF objects and write tables remain identical after focused
rebasing. This re-emits an existing ready set; no whole-image compiler batch,
kernel-submodule, verifier, JIT or budget change.
[Caller](../../archive/experiments/pp-process-versions/constructor-data/call-path.csv), [shared runtime](../../archive/experiments/pp-process-versions/constructor-data/shared-runtime.csv),
[rebase](../../archive/experiments/pp-process-versions/constructor-data/rebase.csv), [image types](../../archive/experiments/pp-process-versions/constructor-data/image-types.csv).

This automates the selected constructor's attachment store. The ramfs factory,
owner projection and transformed constructor remain native diagnostics; the
constructor has no eBPF admission or execution credit. Owner discovery, general
constructor selection, task-entry routing and contextful/larger components remain
open. The owner must establish the table/view lifetime and the actual source/header
ABI; this pass does not infer those facts. The private shared scheduler export is
retained, not invoked through these views. Earlier [typed-table evidence](table-analysis.md)
retains the complete object-transfer, permission and cost scope.

After evidence commit `bfefa79c1` was pushed, all four owned build trees
were removed with no live process references: 1,596,981,248 allocated regular-file
bytes (1523.0 MiB), counted by unique inode rather than net filesystem
reclamation. All 24 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/constructor-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
