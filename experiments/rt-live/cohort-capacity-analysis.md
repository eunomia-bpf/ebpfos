# Build the cold runtime from the complete ready snapshots

**354 functions linked in place together, including 251 scheduler functions
and 103 elsewhere, now under one journal.** The count and canonical BusyBox
membership (134/1,012) stay unchanged. The previous 354-function run used a
281-entry runtime and split publication across 281 + 73. No new function
admission or execution hit is claimed.

`ondemand_run.py --build-inputs` now invokes the existing generic entry builder
before launching guests. It sizes both protocol endpoints from distinct emitted
names across all ready snapshots, ignoring refused rows and repeated residents.
The input file names common SDK, static libraries and source dependencies;
there are no function names or manual capacity values in it. Relative paths
resolve beside that file. The existing explicit controller/manager pair remains
available. The run stores actual builder inputs, capacity and commands alongside
its KVM results. [Capacity controls](../../archive/experiments/rt-live/cohort-capacity-data/capacity-controls.csv),
[exact selected inputs](../../archive/experiments/rt-live/cohort-capacity-data/inputs.csv).

Three fresh four-vCPU, 2-GiB KVM guests run native Linux separately, normal
activation and forced workload failure on the same retained image. Every
boot reports 8,517 native registrations and zero registration/replacement
errors. Both compiled arms freshly admit, link and restore all 354 functions
under one descriptor/journal, with one following stop-machine publication
point per transition. Both loaded generations are checked and selected in
turn. No load, cold-link or runtime errors occur. All 3,540 entry-byte
checks pass, including direct destinations and restored original bytes.
[Arms](../../archive/experiments/rt-live/cohort-capacity-data/arms.csv),
[journal](../../archive/experiments/rt-live/cohort-capacity-data/journals.csv),
[publication progress](../../archive/experiments/rt-live/cohort-capacity-data/progress.csv),
[entry bytes](../../archive/experiments/rt-live/cohort-capacity-data/entry-bytes.csv).

Native completes 2 BusyBox blocks; normal completes
57, including 2 with all 354 installed; forced failure
completes 53 plus 119 partial-tail bytes. All complete bodies equal
native. The intentional workload failure triggers successful rollback and
receives no successful-workload credit. Partial bytes receive no complete-block
credit. [Workload](../../archive/experiments/rt-live/cohort-capacity-data/workload.csv),
[actual image readbacks](../../archive/experiments/rt-live/cohort-capacity-data/images.csv).


The cold manager still has 147 decoded BPF instructions. Comparing every
instruction with the preceding 281-entry binary finds exactly two changes:
the two count-bound immediates become 353 instead of 280 (the compiler's
count-minus-one form). No manager instruction is added or removed. Its map
request value grows with the entry array; this is cold transport storage,
not a verifier instruction/state/subprogram budget. The manager never runs
on ordinary source calls. [Counts](../../archive/experiments/rt-live/cohort-capacity-data/manager-code.csv),
[all instruction pairs](../../archive/experiments/rt-live/cohort-capacity-data/manager-instructions.csv).

All 354 object, IR and field-authority inputs retain their exact canonical
paths and hashes. The ELF/bzImage also remain exact. The compiler emits no
new source functions. Ordinary source bindings still execute the existing direct
jump into verified JIT machine code, with no new lookup, lock, atomic, runtime
selection or `bpf_prog_run`. This step removes no source-body instruction;
the preceding [full arrival code readback](native-arrivals-analysis.md) and
its remaining guards/probe/ABI overhead keep their original scope. There are
zero timing samples, and individual hits, state differentials and per-call
median/tail costs remain unmeasured. Equal BusyBox output is a bounded workload
check, not proof that every installed function ran or had equivalent effects.

The existing native text-poke/ftrace synchronization prepares entry text,
followed by a stop-machine publication point per journal transition. This
is not a claim that every text write occurs while all CPUs are stopped, or
that suspended/in-flight frames share an atomic version snapshot. Loaded
old code remains pinned; complete scheduler-frame drain, physical reclamation,
source-effect undo and layout migration remain open. Task and runqueue state
stay in place because their data layout is unchanged. Rollback restores
bindings without reversing prior I/O effects.

Actual image: LLVM/Clang 18.1.3, source BPF v4, cold manager BPF v3, Linux
7.1.8 build 6 with existing L1/verifier extensions and inherited 2,048-subprogram
ceiling. This is not pristine upstream 256-budget evidence. No kernel or
verifier change, JIT/cache/interpreter, KOperation or whole-image compilation
batch is introduced. Seven host capacity/orchestration controls, runner syntax and CLI help
pass; execution claims come only from the three KVM guests.

Raw: `results/rt-cohort-capacity-20261017-01/`, with final guest output under
`kvm/` and both cold-manager disassemblies under `code/`. `runtime-inputs.zip`
retains exact runtime executables, frozen driver/controller/manager source,
relative SDK headers, static libraries, loader and scripts. Canonical selected
triples and image remain at the paths in `inputs.csv`; the retained selection
is `current-functions.json.gz`. Published raw and the owned step build retire
only after this analysis and CSVs are pushed.

After `74a9739eb` and its extracts were pushed, RT retired the owned step
build and guest/code outputs: 4 paths, 7945 regular files,
355037184 unique allocated file bytes. Deep raw citations now name
retired output; the committed extracts preserve observations. All 1067 retained
input hashes remain exact, the source/runtime ZIP passes CRC checks, and the
354-name selection plus canonical image/function triples stay retained.
Two reusable RT build roots remain. [Inventory](../../archive/experiments/rt-live/cohort-capacity-data/retirement.csv).
