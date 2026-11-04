# Select the original constructor publication from source, 2026-10-17

The C++ LLVM [constructor](../../tools/componentizer/plan/ops-constructor.md)
and [projection](../../tools/componentizer/plan/ops-projection.md) compilers now
select the unique constructor and constant table publication in an extracted
source module. Neither executed command supplies `--function` or `--table`.
They recover `generic_file_mmap_prepare`, `generic_file_vm_ops` and the pointer
field `vm_area_desc.vm_ops` at byte 64. The earlier source-derived owner path
still supplies the factory association. Projection and transformed constructor
bitcode, and the complete 73-byte constructor object, match the preceding
explicit-name version. All five blocks, `touch_atime` and five construction-only
projection instructions remain. [Publication](../../archive/experiments/pp-process-versions/publication-data/constructor-publication.csv),
[lowering](../../archive/experiments/pp-process-versions/publication-data/projection-lowering.csv).

Selecting a store merely because its address originates in an argument was
too broad: the previous compiler accepts four retained inputs that publish
through casts into scalar storage, another record pointer, a dynamic offset
or an interior byte. Both compilers now require a constant direct field address,
complete pointer storage and the table's source record type and size. Explicit
selection obeys the same restriction. Multiple functions or tables refuse
automatic selection. All 25 publication controls pass, including earlier
acceptances, both selection modes, both compilers, byte-identical inferred and
explicit output, and 64 original/transformed host behavior comparisons.
The 11 earlier projection and 13 owner-association controls also pass.
[Controls](../../archive/experiments/pp-process-versions/publication-data/publication-controls.csv), [repair](../../archive/experiments/pp-process-versions/publication-data/publication-repair.csv).

Separate four-vCPU/2 GiB KVM guests run the native oracle and compiled policies.
Two UID/GID-1000, capability-free BusyBox process groups select policies 1/2,
then 2/1, while sharing the inode and page cache. Policy 1 permits splitting;
policy 2 requires a shared mapping and a 64 KiB boundary. Each guest passes
96 real split requests, 48 shared-alias checks and 48 private-copy checks.
All 32 ranges attach during construction, with no post-mmap binding operation.
Existing, newly created and transferred files keep their expected versions;
16 observations preserve all 104 untouched bytes of each 112-byte table.
Child VMAs retain the three program IDs after files, selectors and parent
mappings close; IDs disappear after child exit. This observes references,
without establishing when physical JIT storage is freed.
[Outcomes](../../archive/experiments/pp-process-versions/publication-data/factory-outcomes.csv), [tables](../../archive/experiments/pp-process-versions/publication-data/table-preservation.csv),
[lifetimes](../../archive/experiments/pp-process-versions/publication-data/factory-lifetimes.csv).

The ordinary `__split_vma` callback path retains the identical 60-byte prefix:
load the operations table, load `may_split`, call its bound address. There are
zero added per-call version-selection instructions. Callback-plus-loop cell
medians span 2.148–3.799 ns compiled versus 3.057–4.893 ns native; one of 96
compiled medians is slower. Maximum window averages are 68.937/54.776 ns.
Each guest times 1,572,864 calls, in 16 windows of 1024 per cell; construction
is outside the timer. These shared-host observations establish no general
speedup, whole-system-call cost or individual-call tail, and no timing gain
is attributed to source selection. The policy/shared graphs retain 8/18/14
processed verifier instructions and two functions each.
[Caller](../../archive/experiments/pp-process-versions/publication-data/call-path.csv), [costs](../../archive/experiments/pp-process-versions/publication-data/factory-costs.csv),
[graphs](../../archive/experiments/pp-process-versions/publication-data/factory-programs.csv).

All 272 retained RT bindings, including 230 scheduler functions, restore;
2,062 entry-byte checks pass and 35 complete compiled BusyBox blocks match
native. All 272 BPF objects and authority tables match the prior cohort after
focused rebasing. This gives no new shared-function timing or per-function hit
credit; RT's newer 338-function cohort is separate.
[RT workload](../../archive/experiments/pp-process-versions/publication-data/shared-runtime.csv), [reuse](../../archive/experiments/pp-process-versions/publication-data/reuse.csv).

Raw evidence remains under `results/pp-publication-host-20261017-01/`,
`results/pp-publication-controls-20261017-{01,02}/`,
`results/pp-publication-regression-20261017-01/`,
`results/pp-publication-owner-20261017-01/`,
`results/pp-publication-image-20261017-01/` and
`results/pp-publication-kvm-20261017-01/{native,compiled}/`.
A missing-include compiler failure is retained with its exact sources and a
repeated diagnostic; the corrected build succeeds. Initial controls01 have
14 rows; final02 adds explicit-refusal and projection coverage. Distinct attempt
directories preserve all outputs. Clang/LLVM 18.1.3, libbpf's C BTF API, configured
headers, compiler relative includes, original LLVM, native artifacts, KVM
commands, logs and reporting sources are retained. [Attempts](../../archive/experiments/pp-process-versions/publication-data/attempts.csv).
The verifier is the retained RT Linux 7.1.8 build 6 substrate, including its
earlier L1/verifier extensions and inherited 2,048-subprogram ceiling; PP
changes none of those semantics or limits.

Selection is bounded to an extracted definition and direct publications; it
does not locate arbitrary constructors in a whole Linux module. The factory
entry remains explicit. Allocation, table initialization, safe table-identity
changes and owner lifetime remain obligations. Constructor and factory execute
as native diagnostics, with no constructor eBPF admission credit. General
task-entry routing and larger/contextful components remain open. No PP kernel,
verifier, JIT or budget change, and no whole-image compiler batch.

After evidence commit `297a096e5` was pushed, all three owned build trees
were removed with no live process references: 1,102,913,536 allocated regular-file
bytes (1051.8 MiB), counted by unique inode rather than net filesystem
reclamation. All 32 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/publication-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
