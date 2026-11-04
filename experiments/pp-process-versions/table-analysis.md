# Compile object-operation bindings, 2026-10-16

The C++/libbpf [operations compiler](../../tools/componentizer/plan/ops-bindings.md)
now emits the construction-time stores that bind an object's operations to an
immutable RT view. The file constructor uses this generated code instead of a
handwritten `may_split` assignment. It resolves exports by native function
identity, prepares every requested slot before publication and preserves all
other table bytes. Ordinary calls still use Linux's existing operations slot.

The input names a record and its requested member/export bindings; the compiler
contains no Linux function or member cases. It compares actual BTF return and
parameter type IDs, ignoring parameter names, and checks the consumed C header's
size, offsets and function-pointer type. Unsupported argument contracts remain
refused. Twelve host controls cover two-slot construction, failed/ambiguous
lookup without changing the destination, unchanged fields, nominally different
pointees, argument contracts and invalid/overlapping slots. It also emits plans
for two real scheduler-class members; those plans have no admission or execution
credit. [Controls](../../archive/experiments/pp-process-versions/table-data/compiler-controls.csv),
[real plans](../../archive/experiments/pp-process-versions/table-data/compiler-real-plans.csv), [executed binding](../../archive/experiments/pp-process-versions/table-data/bindings.csv).

Raw host diagnostics are at `results/pp-table-plan-20261016-01/`. An initial
overly strict comparison refused different prototype IDs whose return/argument
types were identical; their parameter names differed. The final compiler uses
the type comparison above. The initial output/inspection is recorded, but its
initial source/executable were replaced before archival. Both focused image
builds pass at `results/pp-table-image-20261016-{01,02}/`; only the final image,
refreshed with the tested compiler, is used for KVM. Sources, emitted headers,
commands, binaries and logs are retained. [Attempts](../../archive/experiments/pp-process-versions/table-data/attempts.csv).

Separate four-vCPU/2 GiB native and compiled KVM guests pass at
`results/pp-table-20261016-01/`. Two UID/GID-1000 BusyBox process groups select
memory policies 1/2, then 2/1: unconditional allowance versus a shared-mapping,
64 KiB alignment predicate. Their file and VMA references retain the selected
code across later mappings, peer descriptor transfer, selector closure and
fork after parent unmap. All 96 real split requests, 48 shared-alias and 48
private-COW checks pass per guest. All 32 mapped ranges acquire their table
during mmap, with no post-mmap attachment. Sixteen table observations across
the two guests show one eight-byte binding at offset 24; all other 104 bytes of the
112-byte table match Linux's original. All three compiled private policy/shared graphs
retire after child exit. Unmodified BusyBox `dd` reads matching bytes through
peer files; the split requests themselves come from C syscall workers.
[Table preservation](../../archive/experiments/pp-process-versions/table-data/table-preservation.csv),
[decisions](../../archive/experiments/pp-process-versions/table-data/factory-checks.csv), [lifetimes](../../archive/experiments/pp-process-versions/table-data/factory-lifetimes.csv),
[outcomes](../../archive/experiments/pp-process-versions/table-data/factory-outcomes.csv).

Callback-plus-loop cell medians span 2.139–3.643 ns compiled versus
3.037–4.893 ns native; two of 96 compiled medians exceed their native partners.
Maximum window averages are 82.697/50.382 ns respectively. Each guest runs
1,572,864 timed calls, with 16 windows of 1024 calls per cell. Selection,
construction and descriptor operations are outside the timer. These shared-host
measurements establish neither a general speedup nor syscall costs or individual
call tails. The allowance/field/shared graphs verify at 8/18/14 processed
instructions with two functions each, under unchanged limits.
[Costs](../../archive/experiments/pp-process-versions/table-data/factory-costs.csv), [windows](../../archive/experiments/pp-process-versions/table-data/factory-samples.csv),
[programs](../../archive/experiments/pp-process-versions/table-data/factory-programs.csv).

The original 60-byte caller prefix is unchanged: zero additional per-call
selection instructions. All 272 retained shared RT bindings, including 230
scheduler functions, restore and all 2,062 entry-byte checks pass.
All 37 complete compiled BusyBox blocks match native; the native guest has
two complete blocks. No new shared-function timing or per-function hit credit
is claimed.
This rebases an existing ready set against a focused native-owner image;
there is no whole-image compiler batch. All shared BPF objects and write tables
remain identical. No kernel-submodule, verifier, JIT or budget change.
[Caller](../../archive/experiments/pp-process-versions/table-data/call-path.csv), [shared runtime](../../archive/experiments/pp-process-versions/table-data/shared-runtime.csv),
[rebase](../../archive/experiments/pp-process-versions/table-data/rebase.csv), [image types](../../archive/experiments/pp-process-versions/table-data/image-types.csv).

This step compiles attachment stores. The explicit ramfs constructor and its
lifetime handling remain native diagnostics. Automatic constructor discovery
and rewriting, general task-entry routing, contextful components and layout
migration remain open; C/BTF type matching alone cannot infer ownership or the
correctness of an arbitrary policy. The unchanged scheduler export is retained
in private views and is not invoked through those views. The earlier
[file-constructor analysis](factory-analysis.md) retains the shared-inode,
read-only permission and ordinary file/VMA lifetime details.

After evidence commit `e99e42a62` was pushed, all three owned build trees
were removed with no live process references: 1,477,431,296 allocated regular-file
bytes (1409.0 MiB), counted by unique inode rather than net filesystem
reclamation. All 21 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/table-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
