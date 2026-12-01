# COMPILER native-sequence handoff

COMPILER owns the combined INLINEASM and ASMJIT work. The current producer is
`/workspaces/asm-inputs/build/bpf-codegen`; its source input is
`/workspaces/asm-inputs/build/native-BPF`. The upstream LLVM patch pipeline
includes the same native-sequence rule, coordinated operand alternatives and
scalar accumulator, high-byte and legacy register classes. Empty architectural-register alternatives
are marked before BPF instruction selection.

Fixed AH/BH/CH/DH bindings retain their high-byte identity. The same producer
uses reusable LLVM per-invocation spill space and ordinary allocated carriers, recording the
whole-register effects for allocation and capturing high-byte outputs before
other result copies on every exit. The fixed high/low alias C control, normal
flag outputs and both goto paths pass the native KVM comparison in
`results/asm/fixed-high-kvm-reuse/`. The first combined native control was
unusable; its failed run and disassembly remain in the report. No JIT or wire
format change is needed.

Wide integers use LLVM's legalized register groups, with one binding row per
word. A 128-bit `A` operand uses the existing class in fixed RAX/RDX order;
scalar `A` keeps its previous alternatives. This avoids the word-role reversal
seen when the old width refusal alone was removed. Low-only/high-only unit
controls and the complete KVM comparison pass in
`results/asm/wide-pair-patch-kvm/`, including multiplication, read/write pair
goto paths and general wide registers. The JIT and binary record layout are
unchanged.

The version-1 [format](../../../runtime/link/native-sequence.md) is unchanged.
The x86 JIT and AOT exporter use the existing register mapping and shared Linux
section handling. Final native/AOT links place unmatched allocated sections
inside the native script's existing memory and BSS clear ranges; this fixes the
retained native and AOT boot failure without an executed check.

The shared-C native/JIT comparison, actual JIT exports, imported AOT module and
built-in AOT boot controls pass in KVM. Raw outputs are under `results/asm/`;
[config.json](config.json) records commands and prepared predecessor inputs.
The shared-C source is `runtime/tests/fixtures/inlineasm_cases.h` and its driver
is `tools/componentizer/whole_kernel/native_sequence_kvm.py`. The JIT/AOT driver
is `tools/aot/native_sequence_probe.py`.

Full repository tests and publication are recorded in the [PoC](analysis.md).
MEASURE alone measures the configured image. Unsupported register classes,
JIT relocation/frame forms and the dynamic section allocator's CONFIG_MODULES
requirement remain actual compiler/JIT limits; no tool screens functions ahead
of those decisions. Such failures retain the original whole function.

Native named stack/frame register intrinsics now share the existing JIT register
mapping with assembly operands; narrow reads and full-width self writes pass
the corrected shared-C KVM run in `results/asm/named-register-kvm-corrected/`.
The [named-register PoC](../c5-named-registers/analysis.md) records the native
test's nonstandard-stack annotation and IR-only reserved-register limits.

Non-GPR native clobbers now use the existing x86 MC register parser, including
empty architectural-clobber statements; ordinary empty compiler barriers remain
BPF. The saved patch rebuild, object controls and real packed-vector/full-memory
comparison pass in `results/asm/non-gpr-clobber-patch-kvm/`. The test harness
supplies Linux's FPU context for both oracles; no production helper is inserted.
Scalar floating-point and fixed-vector asm operands now use packed integer
carriers and the existing native sequence. Fixed registers, ties, early
clobbers, byte lanes and both goto paths pass unit/native KVM controls in
`results/asm/vector-operands-complete-kvm/`. Wider/MMX/extended bindings have
object checks, not execution credit. Ordinary function ABI decomposition is
unchanged; scalable vectors remain a backend limit.
The equivalent-input fix avoids needless extended registers and ISA changes;
its raw object diagnostic was not executed. New runner extracts are in
`operand-results.csv` so the earlier CSV remains within its file-size rule.

Storage references now belong to STORAGE. After inline-assembly integration,
COMPILER works remaining actual backend failure classes using MEASURE records;
no storage changes, coverage run or temporary-agent STOP are part of this workstream.

Storage-fault recovery rebuilt the same producer from the intact pinned source
cache. The fresh native/JIT comparison is `results/asm/backend-outcomes-kvm/`.
`backend-errors.patch` uses the shared producer's ordinary body-rejection
outcome for unsupported custom operations; it adds no operation lowering.
Compiler fix `2270e4c36f` and fixture repairs `eb8b828a06` are published on main.
The own full-suite retry in
`results/asm/make-test-backend-outcomes-recovery2.log` was interrupted without a
final receipt. Under the updated October 30 operator rule, run focused unit and
KVM controls before committing and pushing; do not run or wait for the full
suite. The maintainer runs it centrally each hour and routes regressions to
their originating workstream, which fixes them first. Host controls ran during shared
pipeline consolidation; that common command module has since landed as
`08f70a567c`. Whole-image acceptance still belongs to MEASURE.

X87 stack constraints now use the same transport, with tied/popped inputs,
typed aliases and padded extended carriers. Standard SSA/CFG utilities
restore extended results across asm-goto PHIs. Focused unit and real KVM
controls pass, including complete memory, caller stack position, registers,
IRQ and unload. Final raw: `results/asm/x87-stack-kvm/`. Only the native test
module enables x87 and initializes the test context; no product ABI/helper.

The native `A` register modifier now keeps its `*` prefix for every register
family. Focused object checks cover general/vector/x87 spelling and an indirect
call's bytes and scratch masks. The same C indirect call passes native/trusted
KVM comparisons, including context access after the call and saved caller state,
in `results/asm/indirect-register-kvm-fixed/`. The original assembly already
contains the call; no compiler wrapper, runtime check or symbol importer is added.

Operand-kind fallback also matches native: c/P retain register spelling for
all families; width/family modifiers on constants keep their ordinary spelling
in either dialect. Native-accepted register arithmetic formerly failed on c;
focused object controls and shared C native/trusted KVM comparisons now pass
in `results/asm/kind-modifiers-kvm/`, with full memory and saved caller state.

The V modifier now forces the full 64-bit GPR name for every source width.
The previous producer used narrow names after removing percent; a shared C
assembler conditional returns and stores the wrong value in the real negative
KVM run. Corrected native/trusted KVM matches in full-register-name-kvm/;
raw full-register-name-before-kvm/ retains the observed miscompile. Unit
controls cover AX/R8 bindings across widths and both assembly dialects.
No imported thunk, new runtime check, helper or format change is involved.

The native/JIT test controller now gives each invocation a fresh initialized
x87/MXCSR context. An input-only x87 asm-goto control leaves caller-clobbered
stack state on its taken edge in both native Clang and the existing producer;
sequential calls sharing that state falsely disagree on their final position.
Raw x87-input-goto-before-kvm/ and native disassembly retain the diagnosis.
Corrected x87-matching-context-kvm/ passes both paths and prior controls.
No compiler cleanup rule changes. New rows use register-results.csv because
the earlier operand-results.csv is near its file-size rule.

The existing runner now builds source debug information and carries the actual
compiled.bpf.o to the guest. The loader parses its BTF once and uses its emitted
function IDs and stack-layout tags; handwritten replacement prototypes are
removed. Existing controls pass native/trusted KVM in compiler-btf-kvm/.
compiler-btf-unit.log checks a source aligned local's actual frame/alignment
tag. Aligned-frame execution is recorded below.

Aligned local frames now pass focused unit and real KVM controls. Native RBP/EBP
uses the existing incoming-frame alias; aligned frame addresses are materialized
into allocated GPRs. The existing operand decoder serves both final emission
and pre-allocation address-lifetime protection. Ordinary frame constraints stay
unchanged. The first broad protection attempt caused register-pressure failures
and was replaced before publication. Final raw aligned-frame-goto-kvm/ covers
local memory, both RBP read forms, vector outputs, R12 clobber and both goto
paths with full memory/caller state. The original JIT rejection remains in
aligned-frame-before-kvm/. Saved patch rebuild and focused units pass. No
kernel/JIT/record change, new runtime check, helper or storage mechanism.
Private-stack configurations remain unproved.

Explicit alignstack now uses the existing native frame contract; absence still
rejects in the JIT. Kernel 75dc2045cd is pushed before the parent revision.
One LLVM source body is compiled natively and by BPF, preserving flag8 and its
actual BTF frame contract. The first fixture lacked a retained argument name,
so BTF rejected before the JIT; corrected baseline shows the actual old JIT
rejection. Native/JIT parity and the missing-contract negative load both pass
in alignstack-contract-kvm/run/ on rebuilt guest #10 (Oct30 14:56:54).
This is a shared dirty-checkout image, not a clean pinned snapshot. Existing
ASMJIT build reused. No runtime check, per-statement stack adjustment, hidden
storage or verifier rule. New rows use stack-results.csv. The test runner
reuses the existing raw consumer for rejection and the same retarget helper
for build and unit controls; there is no parallel producer.

The completed IMAGE source run now supplies a residual frame-intrinsic class:
frameaddress/returnaddress remain when no matching source-image KOperation is
bound. The upstream BPF backend emits these from the existing incoming-frame
alias, including native frame-chain depths and return-slot loads. The source
KOperation rule remains first. Focused units and a shared native/JIT KVM control
with a 32-byte aligned local pass in results/asm/frame-intrinsics-kvm/. The
[PoC](../../../archive/experiments/p-compiler/c5-frame-addresses/analysis.md) records execution at depth zero and
object-only nonzero-depth checks. No new helper, check, verifier capability or
coverage claim. This is a backend-only rule for a future normal image emission;
do not restart or mutate IMAGE's current prepared inputs or compiler aliases.

The current shared C/LLVM source controls now also export their actual JIT
objects through runtime/aot/export.h and run as AOT bodies installed by the
existing finish/replace_functions path in the original native object context.
Normal Kbuild owns final objtool and module linking. The same checker/controller
compares native and AOT full-width C returns, complete context memory and
caller state. Native/JIT export and native/AOT KVM pass on guest #10 in
source-aot-checked-export-kvm/ and source-aot-manifest-kvm/. The original native
module provides the oracle table; the translated function has no new helper
or runtime check. Alignment, explicit alignstack, goto, x87/vector and fault
fixups all participate through the one shared case manifest.

Original-object replacement exposed orphan .fixup jumps after __ex_table
retirement. Existing tools/aot/alternatives.py now includes exception entry
bounds and anonymous side sections reached from displaced bodies, with its
existing decoded reference closure retaining public entries, shared records,
live data/code edges and in-place fallthrough. Known annotated bounds precede
whole-section candidates. Focused units pass; original failure and initial
ordering regression retained raw. No second retirement module. AOT source
extracts use aot-results.csv; stack-results.csv is retained below its size cap.
No full make test, kernel rebuild, image census or coverage claim. IMAGE's
active full-source packaging remains untouched. PoC: analysis.md/config.json.

The wire-format native_sequence_check.c consumer now also calls the existing
runtime/aot/export.h:aot_export_fd, removing its copied default export syscall/
allocation/write implementation. The existing native_sequence_probe reads the
canonical indexed raw filename and keeps normalized host AOT input names.
Focused native metadata/format units pass. Native/JIT export and actual linked
AOT KVM comparisons pass on the same #10 guest in shared-export-runtime-kvm/
and shared-export-aot-kvm/. The rebuilt rejection-only consumer also passes
the existing source/missing-frame KVM run in shared-export-negative-kvm/.
There is no new lowering or image-gain claim. Both assembly consumers and
image export use one default export implementation; source/ABI-specific
relocation tests keep their distinct explicit relocation requests. No LLVM target or
kernel-image rebuild or parallel pipeline. PoC/config and existing CSVs updated.

The existing frame-address source control now also compares frameaddress(1)
with the saved slot at the current RBP. It never dereferences that saved value,
so it does not assume arbitrary callers have usable frame chains. Current
focused units and native/JIT export plus direct native/AOT KVM comparisons pass
in frame-chain-export-kvm/ and frame-chain-aot-kvm/. This is test evidence for
the already-landed generic backend rule, not a new compiler/JIT mechanism or
coverage gain. Deeper frame reads and nonzero-depth return addresses remain
object-only. PoC and extracts: ../c5-frame-addresses/analysis.md and results.csv.

The earlier October 30 full-source metadata export reached an unresolved source
data relocation, before verifier/JIT processing of `native_safe_halt`. Raw
`results/rung1-minimal/full-source-metadata-fixed-kvm/run/export.stderr.gz`
reports strong extern `x86_clear_cpu_buffers.ds.11130` unresolved. That run's
prepared `0_9973/load.bc` retains that external `i16` and the original `verw`
memory operand. `llvm-nm-18` confirms the symbol exists in the original
`/workspaces/IMAGE-inputs/01-minimal/native.o`, while the export guest
`/workspaces/IMAGE-inputs/export-guest/native.vmlinux` has
`x86_clear_cpu_buffers.ds.11131` instead. The source is the function-local
`static const u16 ds` in `arch/x86/include/asm/nospec-branch.h`. Ordinals alone
do not establish a binding between those allocations.

This is storage-name drift between the original source/native object and the
modified export guest, not an assembly-backend refusal. The compiler has
emitted the source reference; the loader has not yet supplied a verifier/JIT
verdict for that object. IMAGE owns this full-image integration after the
STORAGE mechanism handoff. Keep the original relocation and do not substitute
a private constant, infer an ordinal rename, or mark the function native.
No compiler or JIT change follows from this diagnostic. Configured-image
acceptance of C6 remains open.

That storage mismatch is historical: IMAGE recaptured native24 source, native
object and export guest together. MEASURE published the completed configured
compiler stage in `969b354843`; its [report](../../../archive/experiments/measure/rungs/01-minimal-matched-source/2026-10-30/stages/compilation/analysis.md) is the authoritative
compiler-stage result. The frozen compiler includes the published native
sequence and residual frame-intrinsic rules. No guessed ordinal binding or
private constant was introduced. This handoff does not establish verifier/JIT
acceptance, AOT workload completion or native parity; those remain the next
integration steps. No additional COMPILER measurement or population run was
performed for this update.

IMAGE9a9ae59832 fixes the next actual native-sequence JIT class: an assembly
operand printed a compiler function-address alias instead of the existing
native binding. The upstream emitter now reuses native_import_names.h for
functions and address imports, retaining symbol addends. COMPILER rebuilt the
normal pinned patch pipeline; tagged/untagged symbol units and existing shared
source native/JIT export plus direct native/AOT KVM comparisons pass. Raw
results/asm/native-symbol-integration-{unit.log,kvm,aot-kvm}; extract
driver-results.csv. The same established #10 guest is used; shared compiler
headers are not a clean snapshot. Tagged aliases/addends have object coverage;
this integration does not execute the original interrupt path. IMAGE's primary
PoC records its real JIT emission/export. Current full-image inputs must use
this shared fix before full export; no alternate name mapper or runtime check.
Full AOT/native workload acceptance remains open.

The refreshed configured-source export exposes a separate weak-storage binding
failure. `results/section/configured-native-bindings-export/batch-000/run/export.stderr.gz` reports strong extern `ebpfos_native_entry_function_count`
unresolved, loading `object-262.o` before verifier/JIT processing. The plan
selects `configured_10232`, whose `load.bc` declares that symbol and the related
entry-table pointers as strong external `.ksyms` imports. The original header
`kernel/kernel/ebpfos/function_entry_slots.h` declares them `__weak`, and
`llvm-nm-18` on both `/workspaces/SECTION-inputs/native.vmlinux` and
`export-guest.vmlinux` reports them as undefined weak symbols. Their absence
is intentional source behavior, not a missing strong native definition.

This is source weak-linkage loss in the storage-binding pipeline, not an
assembly backend/JIT rejection. The existing typed storage binder in
`tools/componentizer/native_set/typed_kernel_globals.h` unconditionally sets
external linkage; that is a candidate transformation to check against the
original weak input. Preserve the original weak semantics generically rather
than inventing storage, supplying a guessed value, filtering this function or
labeling it native. Storage references remain delegated; IMAGE/SECTION own
this export integration. No storage/compiler/kernel change or execution gain
is claimed by this diagnosis.

The shared AOT replacement module's native jump-table retirement (IMAGE
d131865909) now also passes C6 integration. Focused table and existing
alternative/side-code units PASS jump-table-integration-unit.log; fresh
original-object replacement of the prior native-symbol-integration-kvm exports
and actual linked native/AOT KVM comparison PASS jump-table-integration-aot-kvm.
Same shared source, producer, #10 guest and one existing AOT module build; no
new pipeline or source/JIT rule. Extract driver-results.csv. This is a finite
C6 source regression check; IMAGE's primary native-jump-tables PoC owns the
actual dispatcher boot result. Full configured-image native/AOT acceptance
remains open. Live/protected tables keep the existing link-time checks.

SECTION's completed matching-source KVM export is published in `1acab26b2b`.
Its retained `#272` source/native/export cohort uses the modified LLVM 18.1.3
BPF target with the shared native-assembly binding fix. Actual outcomes are
trusted/verified, with no native JIT refusal or transport failure; raw
`results/section/dynamic-callee-source-export/` and
`results/section/dynamic-callee-export-outcomes.log`. This is SECTION's supplied
integration evidence, not a new COMPILER population run. The next full link
fails on unresolved `__aot_pool_configured_*` symbols; storage/link integration
remains with its assigned workstream. Full native/AOT image workload parity is still
open. Existing focused unit and native/JIT/AOT KVM controls retain their scope.

Approved AUDIT-001 is repaired in the existing backend and binding modules.
Target KOperation binding now re-emits retained `load.bc` through
`bpf-codegen --koperation-bindings=CSV`, using the shared LLVM emitter;
Python no longer edits executable bytes. Image preparation accepts `--codegen`
or uses the backend beside its constant-name tool. Future frozen snapshots
must include this driver option; historical binaries stay intact. Focused unit
and actual control-guest JIT/export plus linked native/AOT execution pass.
PoC: ../koperation-image-binding/analysis.md. Python pool BTF synthesis remains
AUDIT-002. This adds no new configured-image execution or coverage claim.

Approved AUDIT-002 is repaired by the existing LLVM BTF emitter and target ELF
section selection. `--aot-pool-namespace=NAME` carries source copy permissions,
complete allocation descriptions and binding tags into compiler output. Python
now only links the native constant data sidecar; the BPF object stays identical.
Packaging reads the compiler's actual component entry, supporting direct and
legacy entries without a hardcoded build-only caller name. Focused units and
real #10 KVM trusted JIT/export plus linked native/AOT execution pass; the
KOperation-binding guest regression also passes. New frozen backend snapshots
need this option and `constant-pools.patch`. PoC:
../constant-pool-btf/analysis.md. This supersedes the remaining AUDIT-002 note
above; configured-image workload parity remains outside this focused result.

The central `20261031T0538Z` native-sequence context fixture failure is repaired
in `cb6282ff93`. Its triage still labels the missing native ABI header as
failing, but the focused current-tree recheck passes:
`results/asm/native-entry-context-triage-recheck.log`. The fixture includes the
real kernel native-entry predicate and checks legacy/direct trust restrictions.
The companion KVM control also passed before publication, retained at
`results/asm/native-entry-context-fixture-kvm/`; direct-entry checking remains
a host control, as the C6 report records. No production checker change or new
full-suite result is implied.

SECTION's matching full-configuration integration is now published in
`411677a596`. Its native #280 and AOT #281 use a captured native object, LLVM
and unchanged export guest together. Source and assembly KVM exports, the
normal Kbuild link and paired native/AOT BusyBox comparison pass. The earlier
constant-pool/section link stops above remain historical; they are superseded
by this completed matching link and boot. This is SECTION's supplied run,
not a new COMPILER population or measurement. Its
[report](../../aot/section/analysis.md) retains finite-workload limits, objtool
advisories and actual upstream JIT EOPNOTSUPP for original register-entry
conventions. Those functions remain native as a whole. Broader workload and
verification acceptance remain with MEASURE; minimal-rung evidence is separate.


The source-preservation step in `2ceb0948a2` is superseded: compilation.md
explicitly keeps functions written in assembly source files native. The extra
unprojected IR copies and unused register-location attributes have been removed
from both shared lifters. Existing C-view projection and AOT entry/view handling
remain. The production-batch register-copy fixture passes focused batch,
standalone and packaging controls plus real KVM export/link/execution. Its
original RCX-convention entry keeps the actual upstream JIT errno 95 and stays
native in place; the trusted C caller/view match native fixture memory and
results. This native entry is not a JIT follow-up item. Continue with actual
inline-assembly or other backend failure classes within the current design.
[PoC and historical limits](../../../archive/experiments/p-compiler/register-entry-preservation/analysis.md).
