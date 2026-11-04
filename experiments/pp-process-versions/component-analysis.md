# Two memory-policy exports in one process component, 2026-10-17

Each process now captures two typed function addresses from one verified graph:
VMA splitting and remapping. Version 1 permits both operations; version 2 permits
splits only for shared mappings at 64 KiB boundaries and remaps only for shared
mappings. The generic C++ BTF compiler binds `may_split`/`mremap` at bytes 24/32
of the 112-byte operations table and preserves the other 96 bytes. Their native
function IDs are 68555/68553, with distinct two-argument/one-argument prototypes.
The LLVM-generated owner projection and original constructor bitcode and
73-byte object remain byte-identical to the preceding one-slot experiment.
No Linux-specific cases were added to the compiler.
[Bindings](../../archive/experiments/pp-process-versions/component-data/bindings.csv), [tables](../../archive/experiments/pp-process-versions/component-data/table-preservation.csv),
[constructor](../../archive/experiments/pp-process-versions/component-data/projection-lowering.csv).

Separate four-vCPU/2 GiB KVM guests pass native C oracle and compiled policy
versions. Two UID/GID-1000, capability-free BusyBox groups select versions 1/2,
then 2/1, sharing the inode and page cache. All 16 table observations retain the
expected component version; all eight compiled observations identify the same
verified graph for both methods. Native IDs are zero placeholders, with no
verified-graph credit. Old, new and transferred
files retain their expected component versions. Each guest passes 96 real split
requests,48 shared-alias checks,48 private-copy checks and 32 real `mremap`
requests:24 successful moves and 8 refusals. Moves retain the written data and
leave the old range unmapped; refusals retain the original data/mapping and
leave the destination unmapped. Test bytes are distinct across processes and
objects. Remaps use fresh complete VMAs; later split tests cover retained and
forked VMAs. [Outcomes](../../archive/experiments/pp-process-versions/component-data/factory-outcomes.csv),
[coherence](../../archive/experiments/pp-process-versions/component-data/component-coherence.csv), [remaps](../../archive/experiments/pp-process-versions/component-data/component-remaps.csv).

The two compiled graphs verify with 12/32 processed instructions and three
functions each: two policy exports and the loader entry. The loader's NULL
calls are diagnostic; the typed global bodies and native export contracts
govern real VMA arguments. No BPF helpers or contextful exports were introduced.
A partial view exports the split function from version 1 but omits remap;
both process groups receive `ENOENT` after the first export resolves. Neither
owner is published. Both graph IDs remain available through forked mappings
after selectors, files and parent mappings close, and disappear after final
child VMA release. This observes references, without a physical JIT-free claim.
[Graphs](../../archive/experiments/pp-process-versions/component-data/factory-programs.csv), [partial views](../../archive/experiments/pp-process-versions/component-data/component-refusals.csv),
[lifetimes](../../archive/experiments/pp-process-versions/component-data/factory-lifetimes.csv).

Both ordinary Linux call paths retain their machine bytes: the 60-byte
`__split_vma` prefix and 27-byte remap callback block in `move_vma`. Each loads
the existing operations slot and calls its bound address, with zero additional
version-selection instructions. Callback-plus-loop cell medians are:

| Method | Native, ns | Compiled, ns | Cells per guest |
|---|---:|---:|---:|
| Split | 3.057–4.668 | 2.148–3.662 | 96 |
| Remap | 2.754–3.237 | 2.139–2.432 | 32 |

No compiled cell median is slower in this pair. Maximum window averages are
53.771/52.784 ns native/compiled for split and 80.392/34.688 ns for remap.
Each cell has 16 windows of 1024 calls:2,097,152 timed calls per guest, excluding
construction/release. Shared-host windows establish no general speedup,
whole-system-call cost or individual-call tail.
[Callers](../../archive/experiments/pp-process-versions/component-data/call-path.csv), [split costs](../../archive/experiments/pp-process-versions/component-data/factory-costs.csv),
[remap costs](../../archive/experiments/pp-process-versions/component-data/component-costs.csv).

All 272 retained shared RT bindings, including 230 scheduler functions, restore;
2,062 entry-byte checks pass and 37 complete compiled BusyBox blocks match
native. All 272 BPF objects and write-authority tables match the preceding
cohort;261 bitcodes match. Native sites move while native BTF function IDs stay
unchanged. The component views contain the two memory exports; the earlier
unused private scalar export is not imported here. The shared RT cohort and
the legacy workload remain. This credits no new admission of original Linux
bodies, shared-function timing or per-function execution hits; newer RT cohorts
remain separate. [RT workload](../../archive/experiments/pp-process-versions/component-data/shared-runtime.csv),
[reuse](../../archive/experiments/pp-process-versions/component-data/reuse.csv).

Raw evidence: `results/pp-component-host-20261017-01/`,
`results/pp-component-worker-20261017-01/`,
`results/pp-component-control-20261017-01/`,
`results/pp-component-report-regression-20261017-01/`,
`results/pp-component-image-20261017-01/` and
`results/pp-component-kvm-20261017-01/{native,compiled}/`.
Initial host builds are unexecuted diagnostics; the final worker uses disjoint
data bytes. All 36 preceding generated tables reproduce byte-for-byte with the
updated readers. Exact source, generated C, configured headers, relative
includes, original LLVM, tools, objects, guest commands/logs and report inputs
are retained. [Attempts](../../archive/experiments/pp-process-versions/component-data/attempts.csv).

Product tools are Clang/LLVM 18.1.3 and libbpf's C API. The verifier is retained
RT Linux 7.1.8 build 6 with earlier L 1/verifier extensions and its inherited
2,048-subprogram ceiling, unchanged by PP. Policies are intentional source
variants. Constructor, factory and reference helpers remain native diagnostics;
the owner contract and final-reference condition remain supplied. General
lifetime proof, automatic release placement, task-entry routing and larger
contextful components remain open. No PP kernel-submodule, verifier, JIT or budget
change, and no whole-image compiler batch.

After evidence commit `c789f27af` was pushed, all three owned build trees
were removed with no live process references: 1,102,979,072 allocated regular-file
bytes (1051.9 MiB), counted by unique inode rather than net filesystem
reclamation. All 37 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/component-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
