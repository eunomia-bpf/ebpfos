# Whole scheduler storage liveness, October 16

**Whole-module functions active together: 0/827.** A matched replay of the
complete scheduler source unit reduces terminal storage refusals **328→12**:
316 advance, none are introduced. The historical partial group remains135.
This is compiler progress, not module admission, activation or a speed result.
No KVM guest or timing study ran in this step.

Raw: `results/rt-whole-scheduler-storage-20261016-02/`, with the final comparison
under `retargeted/`. [Counts](../../archive/experiments/rt-live/storage-data/counts.csv),
[every refused allocation and binding reason](../../archive/experiments/rt-live/storage-data/storage.csv),
[17 liveness controls](../../archive/experiments/rt-live/storage-data/controls.csv) and
[evidence records](../../archive/experiments/rt-live/storage-data/evidence.csv) are committed. The input is the
[previous complete source link](module-analysis.md), all827 originals plus4
generated bodies. No admitted subset or function-name exception is selected.

The old storage walk marks all unrecognized nonempty inline assembly opaque,
so any such instruction prevents retiring unrelated source initializers after
their owners bind to real native storage. The new C++ rule reuses the existing
complete MC memory-effect analysis. Every memory access must come from an
explicit LLVM pointer operand, with no unknown reads/writes, implicit per-CPU
access or stack-frame assumption. Symbolic/absolute addresses, changed or
unbound registers, unsupported instructions and module assembly remain opaque.
Known KOperations retain their existing handling. Compiler-described protected
calls retain their actual callee and argument operands, like ordinary calls.
This determines liveness only: no instruction, atomic effect, access bound,
pointer right, call contract or verifier rule is removed or relaxed.

The normal assembly pass has already retargeted this module to BPF. The first
candidate therefore leaves328 refusals unchanged: the shared MC analysis
normally accepts native x86 modules only. The final rule also accepts retained
x86 source descriptions from the existing `u.original.asm` metadata in a BPF
module. Unmarked or malformed target assembly remains opaque. All ordinary
MC-analysis callers keep their original target check by default. The same
complete decode and operand checks apply after retargeting; assembly text is
not rewritten to remove a failure.

Both strict pass runs use the exact same 8,254,800-byte scheduler assembly IR,
registered native ELF/BTF, complete outside declaration list and compiler
source snapshot. The baseline restores the previous storage header; the
candidate changes the liveness rule and its shared analysis interface. Both
stop with the real storage error/SIGABRT, before output/codegen/verification.
The final candidate also imports six actual native symbol addresses and
records381 source-only initializers. These are allocation/representation
records, not extra executed functions or381 independently proved source roots.

The twelve remaining allocations are:

| Binding obligation | Symbols |
|---|---|
| Linker-array boundaries, outside the ordinary VAR loop | `__sched_class_highest`, `__sched_class_lowest` |
| Missing/ambiguous native VAR | `trace_raw_output_sched_switch.__flags`, `sched_core_sysctls`, `sched_fair_sysctls`, `__sched_clock_stable_early`, `task_index_to_char.state_char.7835`, `init_top_pgt`, `off.24409`, `initialized` |
| Flexible allocation access | `init_mm` |
| Runtime capture contract | `__ebpfos_captured_runtime_ptr_USER_PTR_MAX` |

The ordinary importer successfully binds all five `sched_class` table objects.
Its linker-array walk currently runs before that conversion and requires
existing objects to be declarations; a complete module supplies definitions.
This ordering is a concrete next repair candidate, not a reason to fabricate
boundary VARs or relax the existing object/extent checks.

All17 C++ controls preserve their input IR. Explicit pointer and locked-pointer
MC accesses close liveness; actual global operands stay live. Hidden symbols,
unbound registers, integer addresses, GS accesses, temporary stack effects,
calls and unknown instructions stay opaque. Retargeted marked source succeeds;
unmarked and malformed BPF cases refuse. The existing MC memory-effect suite
also passes unchanged, including its native-only default and prior footprint,
per-CPU, changed/indexed-address and literal-byte controls. These host results
are not Linux execution differentials.

An attempted full-function IR comparison through the existing non-strict
storage diagnostic CLI reaches a separate LLVM validity failure on its baseline
and emits no output: a compiler-used entry became a nonzero per-CPU GEP, and
four unrelated `__pi_*` aliases lost their definitions after native binding.
The strict pass stops earlier at missing storage. Do not claim a successful
831-function post-binding comparison or a runtime-ready diagnostic module.
These motivate the selector repair below.

Host setup failures remain raw: missing libbpf include layout, an incorrect
LLVM18 attribute-constructor spelling in the new control, and linking non-PIC
libbpf into a shared plugin. The corrected build uses the retained headers,
LLVM18's typed attribute API, and the existing shared libbpf with its runtime
path. None is a verifier rejection. The source snapshots, exact build/replay
commands and failed commands are retained under the raw run.

Reproduction uses LLVM18 and the retained matching inputs. Build
`tools/componentizer/native_set/test_kernel_storage_assembly.cpp` and
`tools/componentizer/indirect_calls/test_asm_memory_effects.cpp` with
`llvm-config-18 --cxxflags --ldflags --system-libs --libs core passes irreader
bitwriter x86asmparser x86desc x86disassembler x86info`; link the native-set
control against libbpf. Build `kernel_global_storage_pass.cpp` as a PIC shared
plugin with PIC/shared libbpf, then run the normal
`ebpfos-native-kernel-globals,verify` pass on the complete assembly IR with
`EBPFOS_TYPE_BTF` and `EBPFOS_NATIVE_SET` set to the matching native inputs.
`storage_review.py --run RAW --out EXTRACTS` reproduces the comparison CSVs.

The subsequent source-selector repair retains owned data during the cut by
temporarily making its linkage externally visible to ordinary DCE, then
restoring its exact linkage. It no longer creates synthetic data uses in
`llvm.compiler.used`; real source retention entries remain. Outside aliases
become eligible for DCE, with surviving aliases' linkage restored. Inside
aliases and actual references remain; an alias required by retained code is
not rewritten or assumed registered. No function body is changed.

The expanded real two-source native control retains its owned table, state,
per-CPU object and function alias, removes the unrelated data alias and never
inserts the data into compiler-used. All768 host return pairs still match.
The complete source cut retains827 originals/four support bodies/624 owned
objects/503 entry requirements; the source-function comparison is empty.

The borrowed WK build tree was pruned during this follow-up. Restore its exact
27 frozen plugins and original prepared source from the run's existing offline
compiler receipts, plus its retained native-inline input. No compiler rebuild,
canonical-input copy or guest is used for that recovery. The first replay from
the earlier selector's output still carried its synthetic retention entries;
the final replay starts from the exact original prepared input. This is source
stage recovery, not removal of arbitrary source retention requests.

The new whole cut still has the same12 live storage refusals. Both existing
non-strict diagnostic CLI copies now pass LLVM verification and retain every
one of the827 originals. **All860 lowered function bodies compare equal**
between baseline and repaired liveness; the earlier831 count describes the
pre-lowering source unit. These diagnostic IRs deliberately contain unresolved
storage and are not executable or admission-ready modules. The strict product
pass still refuses them. [Selector controls](../../archive/experiments/rt-live/storage-data/selector-controls.csv),
[IR counts](../../archive/experiments/rt-live/storage-data/selector-IR.csv) and
[exact recovered compiler binaries](../../archive/experiments/rt-live/storage-data/restored-tools.csv) retain the
scope. Raw final replay and comparisons are under `scope3/`.

Resolving native linker arrays again **after** storage binding removes both
scheduler-class boundaries: **12→10** refusals on the identical final assembly
input. The existing object identity, permanent storage, exact extent, layout,
source type, gap/alias and loop checks remain. The early resolution still
handles units that already contain declarations. Three actual loops now use
the five original class objects; only `__schedule`, `set_rq_online` and
`set_rq_offline` have changed IR bodies. Their pointer-span iteration becomes
the existing bounded object selection. No arbitrary native address or
fabricated boundary allocation enters the code.

All23 array controls pass, with512 host comparisons and15 conservative
refusals. New definition-owning cases cover late binding and a missing native
VAR. The initial positive fixture did not retain its otherwise-unused table
definitions, so they became source witnesses instead of native bindings; the
corrected fixture uses explicit source retention. Its deliberately different
initializers do not replace real native state. The late diagnostic unit is
LLVM-valid and still retains all827 originals; strict compilation still
refuses the [ten remaining allocations](../../archive/experiments/rt-live/storage-data/remaining-storage.csv).
[Phase counts](../../archive/experiments/rt-live/storage-data/phase-counts.csv), [all cases](../../archive/experiments/rt-live/storage-data/array-controls.csv)
and [changed functions](../../archive/experiments/rt-live/storage-data/array-functions.csv) retain the result.
Raw: `late-arrays/`, including the failed fixture. No codegen, KVM admission,
activation, function execution or new timing is claimed.

After `ea2835453` was pushed, [retirement records](../../archive/experiments/rt-live/storage-data/retired.csv)
record removal of seven published, analysis-cited output paths:1,441 files
and1,811,984,384 allocated bytes whose links were all removed. This includes
five retired scheduler/BusyBox union build directories, the recovered full
prepared input and the stale selector replay. No active mapping or open file
was found under those paths. Keep the complete final module3 inputs, latest
storage plugin/frozen tool links and matching native inputs; P's borrowed
native provider and the historical executed-object baseline remain. RT has
two build roots. The active tool directory now selects the verified late
linker-array storage plugin.


The flexible-allocation follow-up reduces **10→8** terminal storage refusals
on the same complete assembly input and native image. Its bounds walk had
recognized ordinary loads/stores, but refused the source's `atomicrmw add`
on the prefix of `init_mm`. Constant-offset atomic read/modify/write and
compare/exchange now use the same complete access-width and allocation-bound
check. Dynamic offsets, overruns and non-address uses remain refused. No
atomic instruction, volatility, ordering, source write or verifier check is
changed. This is a compiler binding repair, not a new memory permission.

`init_mm` now binds to its real 1,224-byte native allocation (1,216-byte nominal
C record plus an eight-byte flexible tail). Its source initializer becomes
unnecessary, so that initializer's `init_top_pgt` reference also leaves the
live refusal set. The compiler does not fabricate or bind that missing VAR.
All827 originals remain; **all860 lowered function bodies compare equal** to
the preceding diagnostic, and both diagnostics pass LLVM verification.
The strict pass still refuses eight allocations before code generation.

The expanded flexible-storage fixture passes26 host cases, including eight
new atomic cases: prefix/tail read-modify-write and compare/exchange bind;
overrun/dynamic-offset counterparts refuse. All11 direct-access function
comparisons preserve their complete operations. Existing section, type,
lifetime, alias and allocation-extent refusals still pass. The projector's
initial missing-libdw link failure is retained; the corrected build links the
existing dependency explicitly. [Counts](../../archive/experiments/rt-live/storage-data/atomic-counts.csv),
[controls](../../archive/experiments/rt-live/storage-data/atomic-controls.csv) and the updated
[eight remaining storage bindings](../../archive/experiments/rt-live/storage-data/remaining-storage.csv) are
committed; raw commands/source/identities are under `atomic-access/`.
Whole-module active remains0/827; no new KVM, execution differential or timing
study ran. The inputs are not ready for admission or activation.


The follow-up native metadata audit inspects the same ELF/DWARF and complete
assembly input without another compiler or guest experiment. The
[eight source/native allocation observations](../../archive/experiments/rt-live/storage-data/native-identities.csv)
record exact physical forms, native symbols/extents, debug expressions and
existing VAR IDs. They are diagnostic candidates, **zero automatic bindings**.
Source file suffixes in this report are observations, not a source-identity
or type-checking rule. Native debug files absent from a DIE stay absent.

The two sysctl tables have actual zero-byte ELF objects and zero-length source
arrays; their addresses reach zero-count registration calls. Positive-extent
storage rules cannot silently assign either one byte of invented storage.
The trace flag table has a real128-byte native object with no typed VAR.
The ten-byte task-state string resolves in native debug data to
`task_index_to_char.state_char.7898`, while the source suffix is7835.
The cpuidle integer at source `off.24409` corresponds to the observed native
`off.24588`; another native `off.24277` also exists. Numeric suffix removal
alone would therefore be an unsafe binding rule.

Native clock debug information describes `1 - stored_byte`, confirming U's
[published encoding refusal](../../archive/experiments/u-imports/computed-scalar-storage-20261015/analysis.md).
The current prepared source carries an artificial physical eight-bit debug
view and an i1 global. The cpuidle `initialized` object is also one byte while
native debug reports an int computed by an identity byte read. The original
C view, physical allocation and value encoding need to compose explicitly;
matching byte widths alone does not supply that composition.

`USER_PTR_MAX` already has a real eight-byte typed native VAR, but the captured
source cell is i64 and its binding rule currently requires a pointer capture.
The native symbol is ordinary `.bss`, outside the read-only-after-init region;
simply accepting i64 would then reach the separate immutable-after-boot
obligation. The kernel source initializes it before `runtime_const_init` and
explicitly exposes it for modules, whereas built-in callers use patched
constants. Preserving that capture contract remains necessary. These actual
remaining forms and commands are committed for U/P, with no private storage
substitution or inferred kernel execution.

The audit diagnostic's initial missing standard header, borrowed libdw string
lifetime fault and unavailable ASan runtime are retained in raw. The corrected
read-only diagnostic owns its strings before closing the DWARF handle and
finishes with135 raw native DIE candidates, reduced to eight allocation
observations. It changes no compiler, runtime, native ELF or source IR.
Raw: `native-identities/`; the C++ diagnostic source is archived there and
`storage_identities_review.py` reproduces the CSV using its JSON and the same
native image. No execution, admission or timing claim follows.

Removed8 superseded RT build paths,3878 regular files and110788608 allocated
bytes after their analyses/extracts were pushed: old whole-catalog/storage
snapshots, late-binding tools/IR, old selector and finished fixture projector.
[Retirement](../../archive/experiments/rt-live/storage-data/atomic-retired.csv) records each path. The active
compiler symlink now selects `atomic-globals.so`; the complete827-original
assembly input, latest diagnostic/tool sources, SDK, borrowed P provider and
native baseline remain. Two RT build roots remain; no foreign path or raw
output was removed in this follow-up.


After both current repairs and the metadata audit were pushed, removed
**82 historical RT raw archives and four finished raw directories** backed
by already-pushed analyses and CSVs: **3397689344 allocated bytes**.
[Every deletion and its published analysis/extracts](../../archive/experiments/rt-live/storage-data/published-raw-retired.csv)
is retained. This supersedes earlier raw-availability statements for those
paths, including historical inventory entries; the committed analyses and
extracts remain. Three archives without an exact committed analysis citation
are retained under the maintainer's no-uncited-deletion instruction. The current
whole-storage run remains active; no borrowed, canonical or foreign output is
removed. Together with this round's build cleanup, 3508477952 allocated
bytes were removed.

The active frozen-tool symlink is checked again after cleanup on the complete
scheduler assembly input: strict compilation still returns its real storage
failure/SIGABRT at the same eight allocations, emits no partial output, and
source inspection still retains827 originals. Cleanup introduces no recovered
admission, KVM workload, activation or timing sample. The two active RT build
roots and current source/plugin/SDK/native inputs remain. Raw recheck commands
are `post-cleanup-compile.log.gz` and `post-cleanup-originals.json.gz` in the
current run. Cleanup scripts/receipts are retained alongside them.
