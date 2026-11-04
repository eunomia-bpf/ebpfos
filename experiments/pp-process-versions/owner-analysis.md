# Discover the file-owner association from source, 2026-10-17

The C++ LLVM [projection compiler](../../tools/componentizer/plan/ops-projection.md)
now takes the factory's source bitcode and source-function name. It discovers
the owner type, embedded operations member and constructor pointer path;
`--owner`, `--member` and `--path` are absent from the executed build command.
There are no Linux function/member cases in the compiler. It joins a live
source pointer declaration, a direct `noalias` allocation with constant
`allocsize`, the embedded table address and publication of that same value.
The constructor's actual pointer loads identify the route to the publication
record. Ambiguous associations refuse. [Discovery](../../archive/experiments/pp-process-versions/owner-data/owner-discovery.csv).

For the native diagnostic factory, the compiler recovers a 120-byte allocation
from `__kmalloc_cache_noprof`, `policy_file.mapping_operations` at offset 8,
and publication to `file.private_data` at offset 24. The original Linux
constructor reaches it through `vm_area_desc.file` at offset 8. Generated
projection bitcode and the complete constructor object match the preceding
explicit-path version. Its 73-byte native body, five blocks, `touch_atime`
call and five construction-only projection instructions are unchanged.
[Lowering](../../archive/experiments/pp-process-versions/owner-data/projection-lowering.csv), [calls](../../archive/experiments/pp-process-versions/owner-data/constructor-calls.csv).

Nine source-association controls refuse: wrong/unknown allocation extent,
missing allocation attributes, a global owner, an interior pointer, volatile
publication, two possible table fields, another publication container and a
missing factory. Final controls also retain structural IR equality, byte-identical
explicit/discovered projections, and 64 original/transformed behavior comparisons,
including NULL owners on refused source paths. All eleven earlier explicit-path
controls pass with the same final compiler. These are host diagnostics, not
proofs of general ownership or source behavior.
[Owner controls](../../archive/experiments/pp-process-versions/owner-data/owner-controls.csv), [regressions](../../archive/experiments/pp-process-versions/owner-data/projection-controls.csv).

Preparation failures remain separate. An omitted local header stops the first
C invocation. An empty debug location crashes the first reader; a GCC ASAN
build locates the null read. Global `file` name lookup then refuses because the
actual BTF has multiple such records; the repair follows the constructor's
specific reached record. Borrowed LLVM names corrupt one report after module
destruction; owned strings repair it without changing projection bytes. Finally,
parsing the allocation module into the output LLVMContext adds `heapallocsite`:
42 metadata kinds instead of 41 despite identical printed instructions. An
isolated analysis context restores byte equality. Intermediate controls02 run
behavior checks without that byte assertion; final03 restores it after repair.
[Reader repairs](../../archive/experiments/pp-process-versions/owner-data/owner-reader-repairs.csv), [attempts](../../archive/experiments/pp-process-versions/owner-data/attempts.csv).

Raw host evidence: `results/pp-owner-inspect-20261016-{01,02}/`,
`results/pp-owner-discovery-20261016-{01..08}/`,
`results/pp-owner-controls-20261016-{01,02,03}/`, and
`results/pp-owner-regression-20261016-{01,02}/`. Each attempt has distinct
outputs. Discovery03 retains its actual producer binary, with its source
reconstruction explicitly labeled. The exact final sources, relative includes,
factory LLVM, owner BTF, configured headers, commands and tools remain archived.
Clang/LLVM18.1.3 and libbpf's C BTF API are the product tools; GCC ASAN is only
the host crash diagnostic. The verifier is unchanged from the retained RT image.

Initial `results/pp-owner-image-20261016-01/` builds but is not executed.
Final `results/pp-owner-image-20261016-02/` uses the isolated analysis context
and regenerates Linux initcall selectors. Projection/constructor bitcode,
constructor object and probe object match initial01 byte-for-byte. Only final02
is used for this step's KVM pair.

Separate four-vCPU/2 GiB native and compiled KVM guests pass at
`results/pp-owner-kvm-20261016-01/{native,compiled}/`. Two UID/GID-1000 BusyBox
groups use memory policies 1/2, then 2/1, sharing the inode and page cache.
Each guest passes 96 real split requests, 48 shared-alias checks and 48
private-copy checks. All 32 policy ranges attach during construction, with no
post-mmap attachment. All 104 untouched table bytes match in 16 observations.
Old, new and transferred files retain their correct versions. Child mappings
keep all three program IDs after selectors, files and parent mappings close;
IDs disappear after child exit, without a claim about physical JIT reclamation.
BusyBox reads matching peer-file bytes; C workers issue the split requests.
[Outcomes](../../archive/experiments/pp-process-versions/owner-data/factory-outcomes.csv), [tables](../../archive/experiments/pp-process-versions/owner-data/table-preservation.csv),
[lifetimes](../../archive/experiments/pp-process-versions/owner-data/factory-lifetimes.csv).

Callback-plus-loop medians span 2.129–3.643 ns compiled versus 3.037–4.854 ns
native, with none of 96 compiled cell medians slower. Maximum window averages
are 235.181/55.265 ns respectively. Each guest times 1,572,864 calls in 16
windows of 1024 per cell; construction is outside the timer. These shared-host
measurements establish no general speedup, whole-system-call cost or individual-call
tail. Policy/shared graphs still verify at 8/18/14 processed instructions and
two functions each. [Costs](../../archive/experiments/pp-process-versions/owner-data/factory-costs.csv),
[windows](../../archive/experiments/pp-process-versions/owner-data/factory-samples.csv), [graphs](../../archive/experiments/pp-process-versions/owner-data/factory-programs.csv).

The unchanged 60-byte ordinary callback prefix adds zero selection instructions.
All 272 shared RT bindings (230 scheduler) restore; 2,062 entry-byte checks and
38 complete compiled BusyBox blocks match native. All 272 shared BPF objects
and authority tables remain identical after focused rebasing. No new shared-function
timing or per-function execution-hit credit is claimed.
[Caller](../../archive/experiments/pp-process-versions/owner-data/call-path.csv), [RT workload](../../archive/experiments/pp-process-versions/owner-data/shared-runtime.csv),
[reuse](../../archive/experiments/pp-process-versions/owner-data/reuse.csv), [types](../../archive/experiments/pp-process-versions/owner-data/image-types.csv).

This discovers a source association for the selected factory and constructor.
The factory selection, allocation correctness, table initialization and Linux
file/VMA lifetime discipline remain obligations; there is no inferred ownership
or general lifetime proof. The factory and transformed constructor remain native
diagnostics with no constructor eBPF admission credit. General constructor
selection, task-entry routing and larger/contextful components remain open.
No PP kernel-submodule, verifier, JIT or budget change and no whole-image batch.
Earlier [projection evidence](projection-analysis.md) retains the policy and
object-transfer scope. RT's newer338-function result is separate; this run
reuses the retained272-function PP cohort.

After evidence commit `5d5372691` was pushed, all three owned build trees
were removed with no live process references: 1,451,143,168 allocated regular-file
bytes (1383.9 MiB), counted by unique inode rather than net filesystem
reclamation. All 29 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/owner-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
