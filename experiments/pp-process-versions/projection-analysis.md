# Compile the file-owner projection from BTF, 2026-10-16

The generic C++ LLVM [field-path compiler](../../tools/componentizer/plan/ops-projection.md)
replaces the handwritten C projection used by the original Linux mmap
constructor. The source declaration identifies `vm_area_desc`; kernel BTF
supplies `file` at offset 8 and `file.private_data` at offset 24. BTF from the
compiled owner locates its embedded 112-byte operations table at offset 8 in
the 120-byte owner. The final `void *` bridge to `policy_file` is an explicit
owner contract. The compiler generates two pointer loads and the table address;
there are no Linux function/member cases in it. The tools use Clang/LLVM
18.1.3 and libbpf's C BTF API; the verifier comes from the retained RT image. [Path](../../archive/experiments/pp-process-versions/projection-data/projection-path.csv).

The existing constructor pass inlines that projection at the original table
store. All five original blocks and the `touch_atime` call remain; 22 original
instructions become 27, adding five construction instructions. The resulting
73-byte native constructor body matches the preceding C-projection version.
Only `__fentry__` and `touch_atime` call relocations remain; no projection helper
or handwritten constructor wrapper is linked. [Lowering](../../archive/experiments/pp-process-versions/projection-data/projection-lowering.csv),
[calls](../../archive/experiments/pp-process-versions/projection-data/constructor-calls.csv).

Final host diagnostics reject nine cases: source/BTF offset drift without a
record-size change, volatile pointer storage, scalar and missing path fields,
an empty path member, an embedded record used as a pointer, wrong owner,
scalar target, and a pointer-to-pointer root. 64 comparisons preserve source
results and effects, including NULL owners on the original refusal path.
These are host diagnostics, not general constructor proofs.
[Controls](../../archive/experiments/pp-process-versions/projection-data/projection-controls.csv).

The initial compiler incorrectly accepts the pointer-to-pointer case because
its debug-type walk strips both pointer layers. That compiler, input, output
and acceptance remain at `results/pp-projection-root-20261016-01/`. The repair
consumes exactly one root pointer and refuses further indirection when a record
is required. The valid constructor, projection and probe objects remain
byte-identical between initial and corrected image builds.
[Earlier acceptance and repair](../../archive/experiments/pp-process-versions/projection-data/projection-origin-repair.csv).

Host outputs are retained separately at `results/pp-projection-host-20261016-02/`
(initial ten checks) and `results/pp-projection-host-20261016-03/` (final eleven).
Initial image `results/pp-projection-image-20261016-01/` builds but is not executed.
Corrected image `results/pp-projection-image-20261016-02/` refreshes the owner's
BTF and regenerates the Linux initcall selectors. It is the only image used by
this step's KVM run. Commands, source bitcode, compilers, configured headers,
owner BTF and images remain archived. [Attempts](../../archive/experiments/pp-process-versions/projection-data/attempts.csv).

Separate four-vCPU/2 GiB native and compiled KVM runs pass at
`results/pp-projection-kvm-20261016-01/{native,compiled}/`. Two UID/GID-1000
BusyBox groups use policies 1/2, then 2/1, on the same inode and page cache.
All 96 real split requests, 48 shared-alias checks and 48 private-copy checks
pass per guest. All 32 policy ranges attach through the generated constructor,
with zero post-mmap attachment calls. In 16 observations, all 104 untouched
bytes of the 112-byte operations table match the original. Old files retain
the old version, new files capture the new selection, and transferred files
retain the sender's version. VMA references retain all three program IDs after
selectors, file descriptors and parent mappings close; those IDs disappear
after child exit. This is not a physical JIT-memory reclamation measurement.
BusyBox `dd` reads matching peer-file bytes; C workers issue the split requests.
[Outcomes](../../archive/experiments/pp-process-versions/projection-data/factory-outcomes.csv),
[tables](../../archive/experiments/pp-process-versions/projection-data/table-preservation.csv), [lifetimes](../../archive/experiments/pp-process-versions/projection-data/factory-lifetimes.csv).

Callback-plus-loop cell medians span 2.148–3.267 ns compiled versus
3.037–4.854 ns native. None of 96 compiled medians exceeds its native partner;
maximum window averages are 64.396/46.632 ns respectively. Each guest performs
1,572,864 timed calls in 16 windows of 1024 per cell. Construction stays outside
the timer. These shared-host measurements establish no general speedup,
whole-system-call cost or individual-call tail. The allowance/field/shared
function graphs verify at 8/18/14 processed instructions, two functions each,
under unchanged limits. [Costs](../../archive/experiments/pp-process-versions/projection-data/factory-costs.csv),
[windows](../../archive/experiments/pp-process-versions/projection-data/factory-samples.csv), [programs](../../archive/experiments/pp-process-versions/projection-data/factory-programs.csv).

The original 60-byte `__split_vma` prefix is unchanged: zero added per-call
selection instructions. All 272 shared RT bindings, including 230 scheduler
functions, restore; 2,062 entry-byte checks and 35 complete compiled BusyBox
blocks match native. No new shared-function timing or per-function hit credit
is claimed. All 272 shared BPF objects and write tables remain identical after
focused rebasing of the existing ready set.
[Call path](../../archive/experiments/pp-process-versions/projection-data/call-path.csv), [RT workload](../../archive/experiments/pp-process-versions/projection-data/shared-runtime.csv),
[rebase](../../archive/experiments/pp-process-versions/projection-data/rebase.csv), [types](../../archive/experiments/pp-process-versions/projection-data/image-types.csv).

This removes the handwritten field projection for the selected constructor.
The owner type, pointer path, allocation and lifetime contract remain explicit;
automatic owner discovery and general constructor selection remain open.
The file factory and transformed constructor still execute as native diagnostics,
with no constructor/projection eBPF admission credit. The verified policy graphs
and RT's shared bindings retain the earlier [constructor experiment's scope](constructor-analysis.md).
Task-entry routing and larger/contextful components remain open. There is no
kernel-submodule, verifier, JIT or budget change and no whole-image batch.

After evidence commit `195cb9d72` was pushed, all three owned build trees
were removed with no live process references: 1,415,303,168 allocated regular-file
bytes (1349.7 MiB), counted by unique inode rather than net filesystem
reclamation. All 26 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/projection-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
