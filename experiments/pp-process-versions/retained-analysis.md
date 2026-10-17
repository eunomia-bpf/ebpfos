# Both component methods survive descriptor closure and fork, 2026-10-17

The memory-policy test now calls the remap export after the process selector
and every policy-file descriptor close, then repeats in a child after the
parent unmaps its copies. Previously only the split export executed in these
states. This changes the C workload and report, with no runtime, compiler,
kernel image, verifier or binding ABI change.

Each of two UID/GID-1000, capability-free BusyBox process groups retains eight
complete 64 KiB VMAs in addition to its sixteen split-test ranges. These cover
both component versions, private/shared mappings, an old file after process
selection changes, a newly created file and a transferred peer file. Version 1
permits both methods; version 2 requires shared mappings for remap and shared,
64 KiB boundaries for split. Both versions use the same inode/page cache.
The complete retained VMAs prevent a split refusal from masking the remap
callback. Successful remaps preserve written bytes and leave the old range
unmapped; refusals preserve the original mapping/data and leave the destination
unmapped. Test bytes are distinct between groups and objects.

The parent calls remap with its selector closed, then forks. It unmaps all
24 ranges before a supervisor barrier releases the child. The child calls both
methods through inherited VMAs, explicitly unmaps the eight remap ranges and
exits, releasing its remaining sixteen ranges. These are ordinary Linux VMA
and file references: no per-call view lookup or extra code-retention mechanism.
The regular source-file descriptor used for alias comparisons has no policy
owner and supplies no reference to a compiled graph. Parent-release records
precede every child remap record. Both compiled graph IDs remain visible at
the child-only barrier and are absent after the children exit. This observes
reference lifetime; it is neither a general lifetime proof nor physical JIT
memory reclamation.
[Lifetime states](retained-data/retained-lifetimes.csv),
[graph references](retained-data/factory-lifetimes.csv),
[children](retained-data/factory-children.csv).

Separate four-vCPU/2 GiB native and compiled KVM guests pass all checks.
Each guest completes 96 split requests,48 shared-alias checks,48 private-copy
checks and 64 real remap requests:48 moves and16 expected refusals. The32 new
retained-VMA remaps include16 after parent unmapping. All data/hole checks pass;
both graph IDs1110/1112 disappear after final child VMA release.
[Outcomes](retained-data/factory-outcomes.csv),
[retained remaps](retained-data/retained-remaps.csv),
[retained totals](retained-data/retained-outcomes.csv).

The existing 60-byte split caller prefix and27-byte remap callback block remain
identical, with zero additional per-call version-selection instructions.
Callback-plus-loop cell medians are:

| Method/state | Native, ns | Compiled, ns | Cells per guest |
|---|---:|---:|---:|
| Split | 3.037–4.854 | 2.158–3.340 |96|
| Remap before closure | 2.734–3.037 | 2.129–2.437 |32|
| Remap after closure/parent unmap | 2.734–3.633 | 2.129–3.340 |32|

Two of32 retained-remap compiled cell medians are slower than their native
counterparts; no split or earlier-remap cell median is slower in this pair.
Maximum retained-remap window averages are52.022ns native/26.924ns compiled.
Each cell has16 windows of1024 callbacks, with construction and release outside
the timer:2,621,440 timed callbacks per guest,524,288 from the new retained
remap checks. Shared-host observations establish no general speedup,
whole-system-call cost or individual-call tail.
[Callers](retained-data/call-path.csv), [costs](retained-data/retained-costs.csv),
[samples](retained-data/retained-samples.csv).

All272 retained shared RT functions, including230 scheduler functions, restore;
2,062 entry-byte checks pass and36 complete compiled BusyBox blocks match the
native output. This focused re-emission preserves all272 BPF objects, authority
tables and native sites, plus261 bitcodes; the image is identical in both arms.
No new shared-function timing or per-function execution-hit credit is claimed;
newer RT cohorts remain separate.
[Shared RT](retained-data/shared-runtime.csv), [reuse](retained-data/reuse.csv).

Raw evidence: `results/pp-retained-host-20261017-01/` retains an unexecuted
warnings-as-errors diagnostic that stops on the existing unused
`pp_aligned_result` header function. `results/pp-retained-host-20261017-02/`
retains successful single-export and component worker builds using the runner's
actual flags. `results/pp-retained-kvm-20261017-01/{native,compiled}/` retains the
separate KVM guests, selected artifacts, commands, source and relative include
closure. The unchanged native image and its constructor/compiler inputs are
retained at `results/pp-component-image-20261017-01/`; the preceding cohort is
`results/pp-component-kvm-20261017-01/`. [Attempts](retained-data/attempts.csv).

The policies are intentional C source variants compiled to verified eBPF with
Clang/LLVM 18.1.3, BPF v4. The retained verifier is RT Linux 7.1.8 build 6 with
prior L1/verifier extensions and inherited 2,048-subprogram ceiling; this is
not unmodified upstream verification. The two graphs each have two exports
and a loader root, with 12/32 processed instructions. Native C oracle program
IDs are zero placeholders, receiving no verified-graph credit. Constructor,
factory and reference helpers remain native diagnostics. Owner and final-release
contracts remain supplied; automatic release placement, general lifetime proof,
task-entry routing and larger contextful components remain open. No new
original Linux body admission or whole-image compiler batch is claimed.

After evidence commit `b241cbfcb` was pushed, all three owned build trees
were removed with no live process references: 490,782,720 allocated regular-file
bytes (468.0 MiB), counted by unique inode rather than net filesystem
reclamation. All 42 generated tables reproduce byte-for-byte after deletion.
[Build retirement](retained-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
