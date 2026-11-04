# Whole scheduler direct storage descriptions, October 16

**Whole-module functions active together: 0/827.** The complete source link
still refuses before code generation. Its live storage failures decrease
**8→7**, with no source function changed. This step runs no new timing study
and makes no activation or Linux execution claim.

Raw: `results/rt-whole-scheduler-storage-20261016-03/`.
[Counts](../../archive/experiments/rt-live/direct-storage-data/counts.csv), [all 736 added native allocation
records](direct-storage-data/native-allocations.csv), [remaining bindings](../../archive/experiments/rt-live/direct-storage-data/remaining.csv)
and [50 host controls](../../archive/experiments/rt-live/direct-storage-data/controls.csv) are extracted by
`direct_storage_review.py --run RAW --out EXTRACTS`.

The native metadata encoder previously recovered computed identity scalars
but omitted direct DWARF locations when the retained BTF lacked a VAR. It now
also matches complete direct-location C types to the **existing native BTF
type graph**. Each candidate still requires an exact, unique local ELF object,
persistent section, positive allocation extent and no overlapping aliases.
Existing explicit VAR descriptions take precedence. No kernel object is
allocated, copied into a private map or given a fabricated extent.

Matching preserves integer width, signedness, boolean encoding and C name;
qualifiers; pointer address size; array dimensions and zero lower bounds;
and complete named record field names, offsets, types and size. The optional
BTF character display bit may be absent. Bitfields, unsupported type forms,
contracts and ambiguous nominal record identities retain their refusal.
Recursive matching uses comparison-local state; a failed candidate cannot
leave a successful cycle cached for another candidate.

The real native image is relinked from the same retained machine object,
with the frozen compiler's metadata producer. All 73,306 preceding non-void
BTF records retain IDs and meaning, except that three existing DATASEC
records gain allocation entries while preserving every preceding entry.
This includes 24,514 FUNC and 10,139 VAR records. There are 736 added static
VARs; each final description's section offset, extent and resolved storage
size match its actual final native ELF allocation. This is metadata readback,
not verification of 736 source functions. Native bodies are not recompiled.
The image retains its historical substrate limits; no upstream-budget
admission claim or new verifier rule is involved.

`trace_raw_output_sched_switch.__flags` now binds to its real 128-byte native
array. The same original scheduler assembly input, outside boundary list and
storage plugin retain all 827 original bodies. The diagnostic module remains
LLVM-valid, and all 860 lowered function bodies compare equal to the preceding
eight-failure diagnostic. The strict product pass still aborts with the seven
real binding errors and produces no output. A diagnostic module is not a
runtime-ready replacement.

The added native task-state string and integer local retain their actual ELF
names (`task_index_to_char.state_char.7898`, `off.24588`); the source names
remain `.7835` and `.24409`. No numeric suffix is guessed or stripped. Other
remaining obligations are zero-extent sysctl tables, physically encoded
one-byte scalar descriptions and the boot-time `USER_PTR_MAX` scalar capture.
U/P: these seven source/native contracts still block complete-module emission;
see the committed remaining-binding table and the preceding
[ELF/DWARF audit](storage-analysis.md).

All 18 direct-storage controls pass, including record layout, qualifiers,
signedness, array bounds, contracts, duplicate record identities, aliases,
init storage and zero extent. Each compares both complete fixture functions
unchanged, checks exact strict refusal and checks byte-identical repeated
metadata encoding. Eleven computed-scalar and 21 retained-graph controls also
pass. The computed suite uses a coherent encoder/plugin from before that
feature as its baseline. Early diagnostic attempts (including the initially
incorrect mandatory character display bit) remain raw. These are host compiler
controls, not source-function differentials.

## KVM readback and interrupted allocation diagnostic

Two separate four-CPU KVM guests subsequently boot the original and updated
native images. Both complete the same BusyBox workload, CPU3 offline/online,
eight RR scheduler workers and nine interval checks, exit zero and produce
identical workload output. Each exports its actual running BTF, byte-identical
to its respective host image. Both retain TSC and neither reports a kernel
fault. These are native workload regression checks for a metadata image;
there is no compiled scheduler execution or timing comparison.
[Guest summary](../../archive/experiments/rt-live/direct-storage-data/initial-kvm-workload.csv).

The generated read-only allocation diagnostics **all refuse before execution**.
Eight in-bounds reads and one one-past candidate encounter the same earlier
`eBPFOS component context range crosses a forbidden or differently-permissioned region`
error when their generic test root stores the result to context word5. The
scalar test root uses a six-word context, whereas the component interface
requires its fixed call-frame ABI and permits writes only in its output
region. Its word5 store falls in the read-only input region. Thus zero reads
execute, and the one-past case has not reached the expected allocation-bound
check. The real refusal and all nine cases are retained in
[initial probe outcomes](../../archive/experiments/rt-live/direct-storage-data/initial-kvm-reads.csv),
`direct-updated/read-*.verifier.gz` and the failed console receipt.
This does not establish a flag-array verifier rejection or successful read.

Preparing these diagnostics exposed an independent LLVM validity error:
cloning a leaf and its global from different source compile units omitted a
referenced CU from `llvm.dbg.cu`. The generic scalar test driver now registers
all referenced source units before LLVM verification, retaining debug/type
metadata and every instruction. The internal-global read fixture also permits
lookup of actual internal objects. All1,572 host diagnostic pairs pass,
including five mixed-CU scalar-global observations; unsupported result/global
shapes still refuse. The first failed source-clone log is retained. The
allocation runner is diagnostic transport only, with no source-entry binding.

Operator changed the activation policy to on-demand linking after this run.
The seven remaining full-source bindings stay recorded compiler obligations;
they no longer serve as prerequisites for linking independently verified
functions. No whole-module waiting or new timing study is required.
