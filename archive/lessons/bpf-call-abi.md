# Native call ABIs exceeded BPF registers and return forms




Use the configured production Native BTF encoder for kernel rebuilds as
well as modules. Switching from the retained v1.31 encoder to the default
v1.25 tool dropped Native VAR descriptions: a permanent-data address became
an address-only scalar and correctly failed the pointer-result lifetime check.
Restore the producer and force its BTF relink; changing only the configured
version does not regenerate an already current image. The call-boundary raw
encoder check and final guest retain this distinction; no pointer check is
relaxed.

A live variadic prefix needs its actual scalar precision and signedness;
counting consumed slots loses that distinction. Preserve the original C
`va_arg` types through the existing declaration frontend and one shared BTF
decoder. Every original call must need the prefix: returning paths alone are
insufficient when an infinite path can avoid a read or read a conflicting type.
Keep the original ellipsis and fixed-pointer contracts, and reject stronger
replacement requirements before trusted handling. The fact alone initializes
no anonymous register or overflow byte. The shared native ABI planner now
continues the named register/stack layout for complete 64-bit scalar words.
Callers must supply every declared word as an initialized scalar; entries gain
only that prefix. The backend saves only its required remaining registers and
records the overflow extent even without va_start. Narrow scalar types retain
their source facts. Low-word-only register permission now admits only actual
32-bit operations or explicit extension; native padding remains unavailable
even with privileged uninitialized-local policy. Preserve that permission
through state comparison and range widening, and preserve unavailable padding
through partial spills and liveness cleanup. A prototype change cannot replace
actual normalization before a complete-register named argument. The upstream
BPF save area uses each actual source width at its unchanged native slot.
The call-boundary report retains source/CFG controls and the real KVM cold
contract counterexample. Synthetic cold-check bodies must preserve valid BTF
line offsets, and their publication is not source-body execution evidence.

Byte and halfword results promise AL/AX, unlike promoted subword arguments.
Carry their actual initialized bits through the existing register and spill
permissions. Read real opcode widths; only an executed fitting mask or a shift
discarding all unproved bits can initialize a wider value. Share that predicate
with the ALU transfer, and clear permission there rather than during read checks
or value refinement. A compiled Boolean callee must prove its low byte is zero
or one before callers inherit that promise. The small-results guest retains
Native upper-bit probes, typed source execution and the old wider-read, padding
and invalid-Boolean admissions. Probe outputs must remain distinct from fallback
outputs, and a negative control must reach its intended callee obligation.

A native C int/enum result promises only its low return word. Keep that
permission across Native/kfunc, global and callback calls in native frames,
and let a typed int exit forward it without inventing initialization or a
normalization adapter. Wider consumers must perform a real conversion. The
result32 guest retains old wider-read/padding admissions and actual forwarding
whose Native producer and published compiled entry retain unrelated upper
RAX bits; Native, component and callx C consumers still return the right value.

Subword C parameters carry their promoted signed/unsigned or Boolean low-word
range, not arbitrary machine-register bits. Decode precision and signedness
once across entries, globals, Native/kfunc calls and callbacks. Retain the
same upper-word and stack-padding exclusions as 32-bit parameters, and check
actual promotion at every matching call. The subword ABI guest retains the old
wide-read/invalid-promotion admissions, missing entry range and stack forwarding
failures, followed by normal verified Native/component/callx source execution.

Plain named 32-bit scalar parameters need the same low-word permission as
variadic inputs. Derive that width from the actual BTF type, including aliases
and enums, and share it across independent entries, caller checks and stack
operands. Value-range propagation is not a machine write: preserve the
destination's native initialization permission when synchronizing linked
registers or spills, even when the known value came from a normalized register.
Explicit scalar maxima must use that same C-width input rule. A bounded or
even constant low-word value does not initialize upper machine bits or slot
padding; check the low-word range without demanding those unavailable bits.
Match the actual source and Native definitions' argument contracts: parameter
attributes on a separate declaration alone may not reach the Native BTF
producer. The bounded32 guest retains the initial trusted fallback and the
corrected normal verified entry, caller and callx execution.
The named32 experiment retains an intermediate-image counterexample for both
ordinary and delta-linked aliases, and a final native invocation with unrelated
upper argument bits. Keep control log names distinct from real program names;
the first named32 guest's forwarding log was overwritten by a same-named
load-only control before this was corrected and rerun.

An actual Native function address and a callback field have different
provider evidence. Retain the actual kernel BTF FUNC ID through registers and
spills, resolve the address in that BTF's owning resident image with the shared
cold resolver, and reuse direct Native resource/type checks at callx. Keep a
field-loaded value at FUNC_PROTO: shared function-pointer types do not justify
a provider's ignored-tail promise. Registered effects keep their kfunc protocol;
source-owned BTF does not become another provider's proof. The existing
call-boundary report retains exact-symbol and mixed-provider controls.
The checked fact must also survive cold publication: meet provider evidence
over every visit to a callx instruction, then over each function's retained
calls, and require it independently in every reachable callee. A later known
provider must not erase an earlier field-only visit. Pure bindings keep their
restriction. The [publication control](../archive/experiments/verifier-call-boundary/analysis.md#preserve-checked-native-callx-context-at-publication-2026-10-31)
retains Native/component/callx execution and mixed-path cold rejection. Source
fixtures with address-only callees need the existing full declaration/frontend
path; ABI-only capture can omit the extern FUNC before any verifier runs.

An unused anonymous list is a provider-body guarantee, not a property a
caller can attach to a prototype. Reuse the complete Native input-footprint
proof, including its opaque/frame/call exclusions, to emit the ignored-tail
fact. Check that fact on the actual Native FUNC before omitting ellipsis from
call arguments, and preserve it at publication in every tier. A callback type
alone supplies no provider proof. The [call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
records the direct-caller execution and verified/trusted missing-guarantee
rejections; live tails retain their type and extent obligations.

The original C ellipsis is prototype metadata, not an anonymous-argument
capability. Retained declaration witnesses must compare and keep it, just as
they keep fixed parameters and return attributes. BTF encodes it as an unnamed
trailing type-zero parameter; exclude that marker from physical arity while
requiring the LLVM variadic bit to match. Fixed and variadic function pointers
are not interchangeable. The [call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
records exact declaration/table controls and the remaining live-tail verifier
rejections; preserving this metadata alone establishes no tail memory or
lifetime contract.

The shared Native value matcher must compare the named prefix and result
before transporting variadic declarations. Preparation and strict imports use
that same proof; a narrow register-only preparation filter can otherwise keep
rejecting an ABI already supported by the backend. Keep `byval` and `sret` only
after the record-layout proof, and compare their type and alignment at fixed
call sites. The ellipsis stays in the subroutine type, never a debug parameter
variable or an argument-contract target. Clang
split scalar128 values retain their two native words; an empty record consumes
no physical argument, and a no-word result has the void return convention.
These compiler facts add no anonymous-tail
permission to the verifier.

A split 128-bit integer must keep the original native compiler's stack
alignment and register-slot convention. The pinned LLVM 18 x86 rules shadow
the sixth slot on a spill; a GCC-like candidate disagreed with the real Clang
native caller's following scalar. Reuse those calling-convention table rules
in the existing BPF target and the recorded native compiler convention in the
existing kernel planner. The [call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
retains that failed candidate, actual native/component/callx success and
shadow-register/frame rejection controls. The follow-up retains actual C
record alignment rather than inferring it from the byte size. The same-sized
natural and explicit-alignment records can occupy different stack offsets
after an earlier stack word. Record the frontend fact in BTF, preserve it
through imports and cold prototype matching, and use it in the existing native
ABI planner. Native and component callers plus typed callx now verify and
execute those layouts. Malformed, conflicting, member-scoped and mismatched
frame controls still reject; old untagged artifacts retain their previous
planner behavior. Native builds and source captures must use consistent type
producers. A source capture must replace an inherited `abi-types` frontend job
before requesting declaration witnesses: Clang combines arguments for the
same action. No runtime adapter or pointer/lifetime permission follows from
a physical alignment tag. Central run `20261031T0838Z` found the paired
retained-object case: adding fresh ABI tags only to a data-only declaration
witness made unchanged C differ from its older native object. Preserve the
retained native compile job’s metadata mode for that witness; fresh tagged
native jobs keep their tags. Replace inherited frontend actions before adding
the definition-witness job so Clang neither duplicates the witness nor loses
its original metadata options. Keep the strict nominal/type/physical-ABI
comparison unchanged. The call-boundary report retains the isolated regression,
both metadata modes, rejection controls and the companion KVM ABI execution.

Native 128-bit integers carry two scalar argument/result words, just as the
native ABI plan records. Imported and callx result typing must use that plan
rather than assuming every C integer fits R0. Keep high-word initialization
and scalar checks; the shared result checker already handles them. The
[call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
retains real KVM baseline rejections and verified native/component/callx
execution with both halves contributing to the result.

GNU empty records retain logical BTF parameters/results but have native
NO_CLASS storage. Do not initialize an argument register merely because a
logical parameter exists, or invent R0 after an empty result. Reuse the
native ABI plan for entry, call and return checking. The existing kfunc
model also needs to distinguish a classified empty record from malformed
void arguments and keep it out of fixed tracing adapters. The
[call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
records actual before/after KVM rejection controls and native/component/callx
execution; unsafe register-read bodies never execute.
The 2026-10-31 empty-union recurrence was in the compiler matcher: libbpf's
`btf_is_struct` excludes unions, whereas the kernel's `btf_type_is_struct`
includes them. Keep empty unions in the same NO_CLASS argument/result path,
with their original logical prototype and no invented register. The existing
[empty-union check](../archive/experiments/verifier-call-boundary/analysis.md#empty-union-argument-and-result-abi-2026-10-31)
retains the compiler counterexample and native/component/callx evidence.

Central run `20261031T0538Z` exposes the same declaration drift in extracted
kernel-function harnesses. Include the actual native ABI predicate through
`tests.toolchain.kernel_headers`, with installed UAPI headers, rather than
reimplementing it or placing the entire internal kernel include tree ahead
of userspace headers. Keep the harness's program sleepability and exception
callback fields consistent with the functions being exercised. The existing
[call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
records the isolated reruns and their real KVM companion.

Central run `20261031T0346Z` catches stale fixtures at this boundary. Native
function parameters must not inherit tracing-slot alignment; the existing lit
control now checks both native section variants. A mocked loader must also
supply actual source BTF when testing Core/module target resolution. The
[call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
records the assigned isolated reruns and real KVM regression, plus the
provider-root field rename caught by the focused retention-file controls.

Recorded sleepable native entries use libbpf's common section preparation;
a custom section handler can silently lose its standard sleepable bit. Loading
a function under its own BTF contract does not yet supply its eventual caller
context. Keep context matching at actual publication, and distinguish native
syscall-table roots from private members that can escape as callbacks. The
same report records bound/unbound KVM controls and actual native task/IRQ/
preemption observations. An unused root pointer also exposed the default-zero
exception-callback index: use the subprogram's callback property, retaining
the existing unread-argument proof and no pointee capability.

Native registration sleepability is an entry requirement, not proof that an
arbitrary native caller is in task context. The existing native-context
closure now supplies component entry selection directly, including original
export aliases and wide call interfaces. Keep that computation shared, retain
call-witness operand restrictions, and leave actual caller authority with cold
binding checks. The same report records a KVM source entry with its manual
sleepable marker removed; the existing registration record selects it.

The same [call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
separates a BTF ellipsis from the named ABI prefix. Ordinary function-entry
verification now accepts the prefix without initializing untyped tail values.
Actual register/overflow tail reads retain normal verifier rejections and
execute through the trusted tier in native/component/callx controls. Variadic
native-import and callx callers also retain their real rejection: a prototype
ellipsis alone does not describe the tail or the native callee's memory use.
The fixture's custom syscall load handler initially lost the sleepable bit;
restoring the standard syscall contract fixed the test setup before final KVM.

The October 31 [direct function-entry experiment](../archive/experiments/verifier-call-boundary/analysis.md)
finds that a synthetic context-reading load caller does not establish the C
entry contract. The actual compiled function is now the program root, with
its original BTF prototype; the verifier uses its existing independent global
argument and result checks for that root. Publication includes the checked
root itself. Libbpf retains original link inputs when an entry is also another
entry's direct or address-taken callee. Native C, component calls and typed
callx exercise register/stack arguments, record and pointer results and void.
The initial KVM candidates retain the real stack-alignment and packed-result
failures; the final fixes preserve native call alignment and let LLVM expand
only nonvolatile unaligned frame transfers. Variadic tail proof and sleepable
function-entry selection remain the same call-boundary task, not completed F8.

The October 29 A3 image fails during ACPI logging when a census writer is
installed directly under its native symbol. `ebpfos.cursor.result` explicitly
encodes a pointer result as an offset from an input; native callers still
expect the pointer. Equal register widths do not establish equal values.
Restore the original pointer at each exported definition and remove the
matching compiler-owned decoder at retained calls. Direct offset users keep
the original pointer difference; escaping callable interfaces still refuse. This is a compile-time ABI repair,
with no extra call or run-time check. The panic ring buffer is retained in
`results/aotall-a3/growth-logbuf.txt`; the host conversion control passes,
while the larger corrected image remains under construction.

The October 29 [native variadic setup class](../experiments/p-compiler/c5-varargs/analysis.md)
exposes a related distinction at load time: the full source variadic prototype
is retained, but its ellipsis is not a physical named argument. The native
frame planner rejected it before trusted preparation. Deriving the fixed
prefix only for trusted frame layout lets 77 newly emitted Linux roots load
and JIT; four other emitted roots retain their actual load failures. The
ordinary verifier still rejects the prototypes. Genuine C argument-list
controls pass 4,096 KVM comparisons across five fields, without a safety-proof
claim. The frozen export driver labels failed loads `native`, and failed
export requests retain default tier fields; these do not describe compiler/JIT
verdicts.

The October 29 [sixth-argument call-clobber class](../experiments/p-compiler/c5-call-clobber/analysis.md)
finds that the extended LLVM target assigned the sixth argument to native
R9 but omitted its BPF register R12 from call clobbers. Both Linux callers
emitted and loaded despite the lost value. Adding that register to direct
and indirect call definitions restores preservation. Fresh old exports
reproduce the NULL store in `mas_alloc_cyclic`; a two-body fixed image boots
and matches native workloads, retiring two native exceptions. Paired KVM
controls change 16,384 incorrect words to zero across 4,096 cases. The larger
export cohort still needs the rebuilt compiler. Successful emission and
trusted loading had not established source calling-convention preservation.

The next larger boot exposed the same boundary problem for aggregate results:
`timestamp_truncate` still wrote the census result buffer while native Linux
expected RAX/RDX. Restore the recorded `ebpfos.integer.result` storage type
before emission, return small records directly, and restore the original
hidden `sret` argument for larger results. Retained compiled callers consume
the same result. Native caller/declaration controls cover both forms; raw
boot failure is under `results/aotall-a3/native-abi-boot/`.

The following [C record-result class/CSVs](../archive/experiments/p-native-record-20261028/analysis.md)
finds 50 callers whose native result is already an integer register but whose
logical BTF result is a C record. All 2,051 observed physical signatures in
the 2,175-entry native set stay unchanged across the retained A/B preparation;
124 entries lack a source body in that inventory. Reordering those passes does
not repair the ABI. Recognizing the native INTEGER result class recovers 35
compilations; three callers reach storage failures and twelve reach a record
argument at the next native boundary. Keep the original BTF record and mark
its returned register unknown. A boolean field does not establish a checked
range, and a record cannot turn arbitrary result bits into a pointer. Five
paired KVM load expectations cover seven record shapes, with 8,192 matching
comparisons and the scalar-address, boolean-bound and pointer-record negatives
retaining their refusals. This supports the one-register result family only;
record arguments, larger results and the sixth argument remain separate.
The initial C result matcher also matched ordinary compiled BPF functions:
the full object comparison found one changed instruction stream and five
other changed objects. Restricting the rule to native imports and marked
native declarations restores all six baseline objects in the focused control,
while retaining the 35 class gains. Keep native C ABI recognition separate
from the scalar descriptions used for compiled BPF calls.
Raw `results/p-native-order-20261028/` retains the unsuccessful first fixture,
its corrected null-target source and the final paired controls.

The October28 [whole-function native C ABI replay/CSVs](../archive/experiments/p-native-whole-20261028/analysis.md)
finds 415 of 1,989 proposed native targets using LLVM fastcc. Retaining their
original addresses before native optimization preserves the original C entry
slots; all 1,989 become C entries, and 27 physical/BTF argument-count differences
disappear. The eight remaining count differences include ordinary C aggregate
and variadic representations, so arity equality is not a general ABI proof.
Retaining every header-local copy first makes `native_apic_mem_write` ambiguous;
matching the original source file and compilation unit retains the intended
definition. Native frontend plugins also cannot be inherited by generated BTF
metadata C compilations: these have no native selection job. Final KVM controls
register 2,175 entries and pass 8,192 fixture comparisons plus 64 pointer runs.
The separate 6,829-root compiler replay loses 392 names, including ten older and
twenty current frozen names; it changes image metadata and native selection
together. Those losses and retained legacy-C inputs keep routing opt-in, with
no new Linux-source admission claim. Raw `results/p-native-whole-20261028/`.

An unmodified Linux source prototype need not fit the BPF backend’s callable ABI. Backend failure must be handled in IR without native argument helpers or semantic truncation.

## What happened

The [checked C import join/CSVs](../../experiments/rt-live/c-import-analysis.md)
finds a real provider refusal with matching physical/register ABI and source
records but different LLVM calling conventions. Retained original C signatures
permit resolving direct Fast calls to the C export at compilation, with all
operands/attributes unchanged. Source/packet mismatches, escaping addresses,
musttail, bundles and extension conflicts still refuse. Twelve compiler
controls and4,097 host return/memory pairs pass; three KVM guests link185
entries together with native-equal complete BusyBox blocks and rollback.
This adds no runtime adapter or pointer fact; per-call costs remain unmeasured.

The [October 15 WK preparation recovery/CSV](../history/wk-runs/wk-killed-formal-preparation-20261015.md)
repeats the killed-location trap in `sourceNativeConstantFormals`:
`tk_setup_internals` has one debug location operand but no LLVM value, and
the frozen full preparation exits −11 at `value->getType()`. Mark the slot
unresolved before type inspection; even an earlier constant cannot survive
that kill as source evidence. The old analysis crashes in the regression
control;26 final controls, five unchanged positive bitcodes, full saved-input
preparation/inventory and actual-function extraction pass. No KVM or admission
comes from these host diagnostics; compressed original failures remain.

The [promoted-field boundary check/CSVs](../../experiments/p-asm-files/native-field-projections-20261015.md)
finds one record pointer promoted to two differently positioned scalar inputs.
Equal widths or SSA argument names cannot establish field order: require unique
whole-value source-local witnesses and the complete entry-load use graph. A
reordered equal-width control and aliased outputs pass; contracted, late,
ambiguous, escaping and non-entry observations refuse.27 host controls and one
16,384-pair KVM family pass. `path_openat` clears the ABI stop but still needs
SC's indirect target set; no compilation or admission gain is claimed. Raw:
`results/p-native-field-projections-20261015/`.

The [erased-pointer ABI check/CSVs](../../experiments/p-asm-files/native-erased-pointers-20261015.md)
distinguishes an erased logical pointer from an actual physical pointer input.
A complete mapping of every physical input plus an explicit whole entry poison
binding permits the existing C export only without source/argument/type
annotations, contracts or acquire/release flags. No missing value is supplied;
unknown, absent and late witnesses still refuse. Pointee qualifier annotations
need the same check as outer pointer annotations; debug assignment locations
are not whole entry value witnesses.38 host controls and8,192 generic C ABI KVM
pairs pass. Four final export products and the executed positive fixture remain
byte-identical after the stricter annotation/assignment readback. Raw:
`results/p-native-erased-pointers-20261015/`; five caller ABI stops clear, two
compile, and admission remains WK pending.

The [scalar-record/packet composition/CSVs](../../experiments/p-asm-files/native-record-packets-20261014.md)
finds the five-argument BPF limit incorrectly applied to an intermediate ordinary
native C export. Permit the existing packet exporter's16-source-input domain;
register only its five-slot result, retaining both matching-image prototypes.
The first16-input control used a debug-only `DW_OP_constu`/shift fragment
unsupported by the record mapper. It remains refused; a one-cell scalar record
separates the arity boundary from that unsupported expression. The failed
control is retained under `results/p-native-record-packets-20261014/`;44 host
controls pass and8,192 generic C ABI KVM pairs match. Caller admission is pending.

The [retained scalar-formal bulk/CSVs](../../experiments/p-asm-files/native-live-inputs-20261014.md)
finds a killed debug location with a single metadata operand but no LLVM value:
`va_alloc` crashed in `dyn_cast<Argument>`. Check the actual value before
collecting an argument or register fragment; a killed live formal cannot supply
a mapping. Two generic controls distinguish an erased killed value from a
missing live input. Raw: `results/p-native-live-inputs-20261014/`;29 host controls
pass. The existing export rule registers3 entries, gains2 of3 scoped compilations,
and leaves caller admission to WK.

The [completed WK preparation/CSV](../history/wk-runs/wk-load-preparation-20261013.md)
records the sole remaining linked preparation stop: the independently emitted
`ebpfos_kprog_component_filter` reaches real six-argument KOperation emitter
callees, and llc refuses their stack arguments. Its own unit's compilation
does not establish a callable complete closure or named admission. Keep the
real callee diagnostics and leave the root unchecked; no argument truncation,
placeholder body or KOperation change follows from this host readback.

The [five-register dispatch check/CSVs](../archive/experiments/sc-static-calls/FIVE-REGISTER-DISPATCH-20261013.md)
finds a closed five-argument callback refused because its dispatcher adds a
sixth identity formal. Inlining only that generated switch preserves every
actual argument, target prototype and target body; 8,704 separate-native
observations match and canonical stock admission passes at 463 instructions.
The six-argument refusal control must generate source BTF from host DWARF:
BPF code generation rejects its intentional stack argument before SC runs.
Pahole's missing global VARs then poison a stateful control's effects; the
existing argument-only control avoids that incomplete metadata. Both failed
attempts remain in the compressed raw directory. Open original fwnode effects
remain open; this is no original admission claim or verifier-budget change.

The [unchecked MSR follow-up/CSVs](../../experiments/p-asm-files/native-msr-apic-20261012.md)
catches a missing integration check in the prior safe-reader handoff: native
registration/direct-call support did not imply argument-bearing inline-frame
support. The old restorer aborts on the canonical safe SMP callback before
existing lowering can run. Unsupported argument/multi-block frames now record
a refusal and remain unchanged; ambiguous/missing templates and direct-call
ABI checks still fail. Both selected canonical inputs match no-op output byte
for byte, and 54 host groups pass. Raw `prior-argument-frame-refusal.log.gz`
and repaired outputs remain under `results/p-native-msr-apic-20261012/`.
No new frame match, original admission or hidden prototype mismatch is claimed.

The [safe MSR boundary/CSVs](../../experiments/p-asm-files/native-msr-20261012.md)
finds that `noinline` does not preserve an original source call's ABI: LLVM
specializes a constant NULL output and deletes its pointer formal. The matching
BTF importer correctly refuses that one-argument function. Retaining selected
typed addresses in `llvm.compiler.used` prevents signature specialization;
the unchanged two-argument call then reaches the verifier and rejects NULL.
Sixteen O2/Os/LTO host controls cover signature retention, untouched bodies,
absent selection and idempotence. Raw `unretained-null-import.log.gz` and the
corrected three KVM output-contract failures remain under
`results/p-native-msr-20261012/`; no guessed prototype or weaker import follows. The October24 [object callback trial](../archive/experiments/rt-linking/verified-object-batches-20261024/analysis.md) repeats this boundary: ordinary O2 removes ignored register-argument setup and the stock verifier rejects uninitialized R2. The shared fixture runner preserves complete calls with ordinary local LLVM passes; a separate nullable-pointer refusal requires the native checker’s non-null argument contract. Compare effects before BPF lowering with identical native frontend/configuration for both source versions: target, inferred attributes and anonymous type ordinals otherwise differ. Raw `results/rt-verified-objects-20261024-04/`–`08/` retains the refusals and corrected execution.

The [October 12 allocator component differential](../archive/experiments/rt-component-runtime/pcpu-analysis.md)
finds another public/private boundary: selected Linux `pcpu_block_update` uses
LLVM `fastcc`, while a C component caller declares the ordinary convention.
The product exporter creates a C entry that directly calls the unchanged Fast
implementation; the import check still refuses incompatible conventions and
source layouts. Its first export lacked formal debug descriptions before memory
contract derivation, causing an actual L1 KVM `mem_or_null` rejection. Retaining
the original argument types/annotations in that entry before lowering lets the
existing closed writer analysis derive its checked extent. No trust, nonnull
optimizer assumption or runtime NULL guard is added by the exporter. Eight
publications and 368 source calls with generated 32-to-40-byte migration and
rollback match separate native/eBPF KVM on private owned records. A correct
source prototype and correct call instruction are necessary but insufficient:
the new export must carry the formal descriptions used by later contract passes.

The [October 11 bounded-memory candidate/CSV](../../experiments/v-verifier/BOUNDED-BTF-MEMORY-20261011.md)
records a BTF argument-kind trap: `btf.c` recognizes a dynptr pointee before
the ordinary trusted/untrusted memory branches and refuses any argument tag.
Changing nonnull byte-contract emission does not repair the originals'
untrusted first argument. The matching mutable control is a different ABI;
managed dynptr lifetime and the const opaque interface remain unresolved.

Earlier on September 1 [e8cbdcc5](https://github.com/eunomia-bpf/ebpfos/commit/e8cbdcc5747223a6e4586b5d5398a26a000072c2) replaced the retired terminal-operation projection's bare `BPF_EXIT` with a jump to a local `R0 = 0; EXIT` body. The host fixtures preserve the other instructions and check component extent, canonical call encoding and signed jump range; this patch reports no named KVM result or observed R0 rejection. It establishes the source representation repair only. Unlike the later ordinary void-return normalization, this terminal path still declared native restoration: defining a physical exit result did not make an exit equivalent to the source trap or wait. [Complete repair and controls](https://github.com/eunomia-bpf/ebpfos/commit/e8cbdcc5747223a6e4586b5d5398a26a000072c2), [actual control-flow distinction](verified-executed-program-divergence.md).

On 2026-09-01 [a38e3591](https://github.com/eunomia-bpf/ebpfos/commit/a38e3591cc9282877487cf93c597814adbf2ae76) added a separate historical void-result normalization. The Python request packer described LLVM definitions and resolved alias chains, excluding declarations and refusing cycles, duplicate definitions and mixed/missing aliases when a void definition was selected. For each selected void component with an exit, it appended one local two-instruction `R0 = 0; EXIT` body and redirected the original exits there. The retained fixtures cover aliases, multiple exits, a two-slot immediate, a no-exit loop, malformed instructions and out-of-range jumps. The patch has no raw guest witness or measured admission gain; these are inspected host assertions, not newly executed tests. [Whole patch and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/a38e3591cc9282877487cf93c597814adbf2ae76).

The repair deferred those exit rewrites until earlier analyses over the canonical function extent had completed, and kept the older nonreturning stub immediately after that extent. Its binding claimed the normalized bytes would remain executable, with no native restoration, but that declaration alone established no source/stock execution result. The [whole contemporary verifier note](https://github.com/eunomia-bpf/ebpfos/blob/a38e3591cc9282877487cf93c597814adbf2ae76/docs/verifier-model.md) still recorded required KVM evidence and unresolved retry semantics on the BusyBox route. This void-return patch records an ABI representation choice, not the separate later [stale physical BTF result defect](physical-void-result-btf.md), where correcting metadata removed an unnecessary result requirement.

[2c4df822](https://github.com/eunomia-bpf/ebpfos/commit/2c4df822) records LLVM’s “stack arguments are not supported” and unsupported aggregate returns. The [U round archive](../history/2026-10-10-u-imports-rounds.md), timespec and return handling, and [V ABI archive](../history/2026-10-10-v-verifier-rounds.md) preserve failures and compiler type propagation. Native wide-ABI retry experiments remain in [historical U records](../history/toolchain-before-end-state/u-imports-native/WIDE-ABI-RETRY.md).

The [2026-10-01–02 whole-kernel record](../history/toolchain-before-end-state/whole-kernel/STATUS.md) audits all 399 ABI-labelled compiler failures: 352 first stack-argument errors, 38 first too-many-argument errors and nine earlier unrelated errors. A same-revision direct-only argument-frame trial emitted 209 of those 399 and admitted 136 in matching-image KVM; the other 50,186 functions were not rerun, so the global total was unchanged. Raw: `results/m2-global-call-abi-20261002/`, `results/m2-defined-abi-20261002/`. The [I Step 10 and Step 22 records](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) further require preserving fastcc, extension attributes and the public versus private call boundary through O2; source-name or argument-count agreement alone did not prevent a miscompile. Their native entry transport is retired, while the compiler ABI obligations remain.

The separate October 2 03:18 UTC [fixed round-16 IR audit](https://github.com/eunomia-bpf/ebpfos/blob/ae53653419e7c1a11f8182df8ce8127e0b58a3bf/archive/experiments/p-planner/call-abi-frontier/summary.md) examined all 26 components whose first codegen stop was this argument-limit error. It found 79 over-limit calls: 63 loaded indirect targets and 16 direct callees. First-error sites comprised 21 directory-actor callbacks, four direct `show_vma_header_prefix` calls and one hugetlbfs tracepoint callback. The [C++ auditor](https://github.com/eunomia-bpf/ebpfos/blob/ae53653419e7c1a11f8182df8ce8127e0b58a3bf/tools/componentizer/plan/call_abi_audit.cpp) classifies actual IR call operands; this is not a count of every ABI failure in the whole-image trial above. The October 10 [recovered analysis](../history/data/p-call-abi-20261002.tar.gz.md) and [small data extract](../history/data/p-call-abi-20261002.tar.gz.diagnostics.csv) retain matching ordinary/strict counts. Neither audit changed code or ran a guest; raw `results/p-call-abi-20261002/` records compiler diagnosis, with no new admission or execution.


The 2026-10-10 bound-public-call finding is recorded separately in [public aggregate call binding](public-aggregate-call-binding.md).

On 2026-09-21 [57c2acfd](https://github.com/eunomia-bpf/ebpfos/commit/57c2acfd) extracted copy_strings with its ordinary (i32, ptr, ptr) ABI while the component kernel entry supplied only R1 pointing to a 304-byte frame. The first instruction failed R3 !read_ok. A frame adapter and actual pseudo-call-derived func_info moved the four-vCPU diagnostic to a later 507,983-instruction loop-complexity rejection. This was correction of an entry ABI mismatch, not stock admission of copy_strings or authorization for a native bridge. The final 09-29/30 chain remained nine frames against eight; [e40a3a1](https://github.com/eunomia-bpf/ebpfos/commit/e40a3a1) rewrote call/jump structure but had only a host EPERM attempt, not a passing stock KVM gate.

The September 22 follow-through showed that correct argument slots were insufficient. [d88dba28](https://github.com/eunomia-bpf/ebpfos/commit/d88dba28f5b379a740b2e262b4a19f385f8f4b54) made the old adapter establish the arena kind of offset arguments, requiring the arena slot and casting after each corresponding load. [9544e89d](https://github.com/eunomia-bpf/ebpfos/commit/9544e89d676f9100026f871281d72ce0c9001c10) retained the instruction-zero adapter and arena declarations in separately emitted role requests. [6a273551](https://github.com/eunomia-bpf/ebpfos/commit/6a273551e477d9e8f4709932ae88b5ae3918b698) then carried that same template through atomic artifact publication, whose prefix-only reconstruction could otherwise drop the environment already used for independent compilation. Its committed fixture compared the regenerated request and arena count; unsupported extra relocation metadata remained refused because its coordinates needed separate role remapping. These are host source controls without a new matching KVM result in those commits. Preserving the actual entry environment costs linking/type-analysis work, whereas carrying only address bits loses the stock register contract. The arena/native portal is retired: today generic C++ compilation must retain actual typed entry/callee capabilities, source values and closed dependencies rather than recreate this old representation. [Design Compilation and Verification](../../docs/design.md).

On 2026-09-22 [070435d5](https://github.com/eunomia-bpf/ebpfos/commit/070435d5776d57808c4bf2dd0f1ad93f70069c62) fixed the old entry-contract derivation, which classified every non-void return as integer even when a pointer-return profile supplied `return_bits=None`. The repair accepted only integer widths 1–64 or void and committed a pointer-return negative fixture. It records no new KVM result. Rejecting an unsupported physical ABI early is more honest than publishing an integer contract for a pointer, but leaves that source function uncompiled until generic C++ lowering preserves the real value, layout and ownership. Silently coercing it to an integer may simplify the call interface while losing the stock pointer kind and Linux caller observations. The fixture checks that classification error; it does not prove aggregate/pointer-return lowering or authorize native adapters.

The 2026-10-05 [7ecf86da M3 wrapper record](https://github.com/eunomia-bpf/ebpfos/blob/7ecf86da/experiments/m3-components/UNIFIED-BTF.md) repaired one-element scalar-array wrappers and callback prototypes hidden by typedefs/qualifiers. Full size/offset and the real configured LLVM prototype still had to agree; empty, multi-element, misplaced and bare arrays stayed rejected. Four newly resolved signatures moved 1,012→1,016, but only `do_splice_direct_actor` emitted an object; three stopped later at return ABI, instrumentation or missing indirect-target address. Raw: `results/m3-unified-btf-20261005/`. These are host emission diagnostics, not KVM admissions. The separate [bitfield-span lesson](btf-bitfield-spans-versus-storage-width.md) records the next aggregate parse defect. Preserve source layout while describing the actual physical call, rather than declaring every same-size wrapper compatible.

On October 1 [the E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md) specifies that the clean pipe's standalone 4-KiB test context did not match the kernel's canonical 304-byte component-call frame. The adapter used the frame's existing 128-byte input/output regions: an eight-byte request plus at most 120 write bytes, up to 128 read bytes, status zero or negative errno, and program return zero. Larger user operations needed repeated VFS calls. Its frozen-state load at `results/e3-provider-20261001T085302Z/` supplied no package publication or live-object invocation. Kernel frame fix cedc5b87c, parent c2b5237 and `results/e3-repair-20261001/canonical-build.log` are identified in the [whole status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).

The October 4 LK initial `pinned-compact` diagnostic accepted an int-versus-u64 return-width mismatch through stock freplace. The loader then compared the actual object and target BTF and refused the mismatch with EPROTOTYPE; host contract controls also refused unknown or unequal shared type versions. The report establishes acceptance of the mismatch and the added compatibility check, without claiming a measured wrong source result for that initial case. These returning-call contracts are separate from verifier memory safety and the later typed-export selection defect. Raw `results/lk-component-linker-20261004/`. [Whole LK initial and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md).

The distinct 2026-10-10 [native SRet lesson](native-sret-is-still-an-aggregate-result.md) records why a void IR return can still request an unsupported native record-result convention, with the private output-storage repair, actual `build_open_how` comparison and pending containing-WK gain.

The [October 5 C++ import-ABI controls](../history/data/lk-cpp-import-abi-20261005.tar.gz.md) retain actual Clang signed-char and byval calling conventions. Compatible imports preserve return/argument extension and storage alignment; recreated declarations take the call's ABI attributes, and named imports are checked too. The [intended refusals](../history/data/lk-cpp-import-abi-20261005.tar.gz.abi-refusals.csv) reject changed extension/alignment despite compatible-looking LLVM pointer/value types. Prototype and BTF type compatibility alone cannot replace the physical call ABI. Native purity is not invented for a pending component call. These are host diagnostics, with no new admission or invocation.

The same run's [failed attempts](../history/data/lk-cpp-import-abi-20261005.tar.gz.attempts.csv) preserve a hand-edited declaration with signext in an invalid position before declaration metadata. LLVM reports `expected type` before the intended ABI comparison, so that attempt cannot count as a correct contract rejection. A later actual-Clang fixture also failed for missing native-binding inputs before reaching its intended check. Completed corrected controls remain separate from both preparation failures.

The 2026-10-11 [five-register constant rule](../../experiments/v-verifier/FIVE-REGISTER-CONSTANTS-20261011.md) distinguishes a
five-input body from four inputs plus a scalar packet. Binding literal
integer inputs, or a sixth constant pointer, can leave exactly five ordinary
pointer inputs and no packet. The original source body and interface remain;
only calls with those actual constants use the partially bound body. In the
WK frozen recipe, `acpi_ds_eval_buffer_field_operands` stops failing at its
six-argument call after binding its original `i16` opcode. Linux admission
credit remains pending WK; this is scoped compilation, not a whole-image
verdict. Existing dynamic, binding, musttail and source-type exclusions remain.

## Root cause

The October 10 [assembly checks/CSV](../../experiments/p-asm-files/BATCH.md)
retain the same backend boundary for nonstandard register-result tuples:
`rep_movs_alternative` returns `{i64, ptr, ptr}` and `rep_stos_alternative`
returns `{i64, ptr}`. Both MC bodies lift, then fail aggregate-return code
generation. Eight other selected definitions compile; two MSR globals admit
and six remain unmeasured at pointer sizing. Raw
`results/p-file-admission-20261010.tar.gz` keeps all ten scoped units and
actual compiler/KVM failures; no whole-image run or new differential execution.

The distinct [unused-pointer prototype lesson](unused-pointer-prototype-checks.md) records [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a)'s 2026-10-10 smaller-arity case. It preserves argument-producing effects and logical BTF types without requiring an unobserved physical pointer's size; it supplies no whole-image gain.

BPF calls pass at most five register arguments on the studied backend; Linux’s native calling convention can use more and return aggregates. Inference: representing the IR prototype as if native ABI support transferred directly to BPF created the mismatch.

The October 5 defect is narrower than an argument-count limit: identical-looking LLVM value/pointer types did not establish compatible return/argument extension or byval storage alignment. Recreated declarations also needed the actual call attributes. Inference: reconstructing only a function type discarded part of the physical interface. The [actual Clang fixture at bf682ddf](https://github.com/eunomia-bpf/ebpfos/blob/bf682ddf3102cea9be92b1d92defa378f4a4b185/tools/componentizer/component_link/test-import-abi.py) checks existing, recreated and named imports, with five completed extension/alignment refusals in the [extract](../history/data/lk-cpp-import-abi-20261005.tar.gz.abi-refusals.csv).

## Options and trade-offs

For a source void function, defining an unused physical result can satisfy a selected return convention without inventing a source-visible return value, provided real callers cannot observe it and the actual physical contract requires it. The historical shared epilogue added two BPF instructions per affected component and an extra branch at each rewritten exit; no runtime cost was measured. Retaining a genuine void physical signature can avoid those instructions when the actual BTF/call contract supports it. Applying zero returns to non-void functions, or treating a missing definition as void, would change source observations. Today's C++ LLVM/BTF lowering must distinguish logical source results, optimized physical results and published entry requirements before selecting either representation; the Python bytecode epilogue route is retired. [September choice](https://github.com/eunomia-bpf/ebpfos/commit/a38e3591cc9282877487cf93c597814adbf2ae76), [current physical-result rule](physical-void-result-btf.md), [design Compilation/P2–P4/P6](../../docs/design.md).

Inlining avoids some ABI boundaries but enlarges bodies and couples verification. Generic typed packets or output storage can preserve argument/result values, with extra loads and lifetime obligations. Native slot helpers are convenient but excluded. Compiler lowering must preserve widths, pointers, layout and ordering, then demonstrate stock acceptance and differential behavior; this costs effort but fits P2/P4/P6.

Packing only named direct callees is a smaller compiler change, but it leaves the measured indirect majority unresolved. A loaded callback needs its actual target set, source argument/result contract and data lifetime preserved across the compiled component boundary as well as a legal physical call. Generic typed exports and argument storage cost binding analysis and loads; replacing the callback with a native slot or truncating its sixth argument loses the current compiled-source contract. No runtime cost or verifier gain was measured by this audit. Today's [design Components and Compilation](../../docs/design.md) owns typed exports and complete dependencies; the historical suggestion of a callback binding is evidence of the missing obligation, not an implemented solution. [Contemporary diagnosis and alternatives](https://github.com/eunomia-bpf/ebpfos/blob/ae53653419e7c1a11f8182df8ce8127e0b58a3bf/archive/experiments/p-planner/call-abi-frontier/summary.md).

A typed bounded adapter was small enough for that historical entry contract but introduced chunking and distinct program-return/status channels. Passing the standalone structure unchanged would violate the real entry extent; silently dropping bytes or errno changes Linux behavior. Today generic C++ call lowering must preserve the original caller/callee data flow rather than revive a native VFS adapter. Extra packet copies and repeated calls may cost time, but no speed or general pipe-equivalence result was measured by this load. [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md).

Accepting any load-compatible scalar return minimizes loader work but fails the compiler's exact source-ABI contract. Comparing real return widths and shared type versions adds small interface-checking effort and catches this observed mismatch without changing the verifier. A deliberate adapter would need to preserve the source's signedness, extension and truncation behavior rather than merely make both types look alike. Native/freplace transport is retired; today's compiled calls retain those real ABI obligations. This diagnostic reports no runtime-speed benefit. [Whole LK initial and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md).

Comparing actual calling convention, extension and storage attributes across every import adds C++ interface-analysis work while preserving signed-char results and aggregate storage. Copying the real call attributes when recreating a declaration is small compiler work; inventing purity on a pending component call could instead erase source effects. Type-only comparison is simpler but misses the observed mismatch. An explicit adapter would need to preserve the real values, alignment and ordering under the stock verifier; none was measured here. BTF/type versions and actual provider resolution remain separate obligations, and native binding is retired under [the current design](../../docs/design.md). [Recovered host scope](../history/data/lk-cpp-import-abi-20261005.tar.gz.md).

## Decision and rule location

[Design Compilation](../../docs/design.md) requires generic C++ rules; Not part of the design excludes native argument/result bridges. Pointer-return globals have a separate stock restriction.

## Notice it early

Compare each actual definition, alias, caller and binary BTF result, including optimized discarded results and every exit path. Separate a published entry's mandatory return from a private callee's physical void signature; an unreadable R0 does not by itself justify adding a source return. The historical alias and two-slot-instruction fixtures catch packer mistakes but supply no full-kernel runtime proof. [September controls](https://github.com/eunomia-bpf/ebpfos/commit/a38e3591cc9282877487cf93c597814adbf2ae76), [physical void metadata](physical-void-result-btf.md), [entry probe return](probe-defined-return-register.md).

Inventory argument count and aggregate/pointer returns before codegen. Test signedness, packed layouts and actual caller/callee data flow.

Classify each over-limit call by its actual IR target, and join the first backend error to its caller and source location before choosing direct-only packing. Keep unresolved loaded callbacks in the count; a successful direct-call repair cannot stand in for their lowering or stock admission. [Historical auditor and first-error join](https://github.com/eunomia-bpf/ebpfos/blob/ae53653419e7c1a11f8182df8ce8127e0b58a3bf/tools/componentizer/plan/call_abi_frontier.py).

Compare the physical entry frame, input/output extents and status convention at both ends before loading. Include short transfers and negative errors; a matching method ID does not check any of these. [E3 README](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md).

Include integer return-width mismatches in binding controls and inspect actual emitted BTF, alongside the source logical type. Distinguish verifier load compatibility from the stronger source call contract the compiler and linker must preserve. [Whole LK initial and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md).

For import controls, exercise existing, recreated and named declarations with actual Clang signed-char/byval output. A parser error or missing native-binding input precedes the intended comparison; the retained pending-import libbpf extern-BTF failure is object opening on the host, not stock loading. Confirm the specific extension/alignment refusal before assigning contract-check credit. [Attempt stages](../history/data/lk-cpp-import-abi-20261005.tar.gz.attempts.csv), [completed host controls](../history/data/lk-cpp-import-abi-20261005.tar.gz.host-observations.csv).

## Source order versus lowered packet order

The 2026-10-10 [a265c896](https://github.com/eunomia-bpf/ebpfos/commit/a265c896)
SHA source diagnostic initially called the physical
`(state pointer, block count, scalar tail pointer)` prototype as if its second
argument still held the logical input address. The real tail carries that
address. Canonical KVM correctly rejected address 1/2 at the read helper:
`R1 invalid mem access 'scalar'`. Reading the prepared definition/call sites
and passing `(state, count, packet-with-input-address)` preserves the source
ABI; final one/two-block controls admit and match 256 native results.
[Analysis/CSV](../archive/experiments/u-imports/sha-source-control-20261010.md),
raw `results/u-sha-source-control-20261010.tar.gz`: `setup-payloads/`,
`canonical/` versus `stock-btf/`. This is harness correction, not a new ABI
rule or independent global admission.

The final controls execute the original canonical SHA source with a prepared
read helper in separate native/BPF KVM runs: 128 one-block and 128 two-block
cases compare all 32 state bytes and leave all 160 request bytes unchanged.
Static caller contexts process 7,211/14,287 instructions at stock admission;
the independently checked global still returns E2BIG after 1,000,001.
Correct physical argument ordering costs fixture/compiler inspection and
preserves Linux's values; accepting the wrong scalar order or replacing the
source with expected outputs would not. These controls measure no latency,
arbitrary block count or whole-image gain. [Original-source scope and actual
objects](../archive/experiments/u-imports/sha-source-control-20261010.md).

## Scalarized records and allocator size attributes

The 2026-10-10 [ab5f03a2 repair](https://github.com/eunomia-bpf/ebpfos/commit/ab5f03a211d4eda79aafee452e81ccf7b6faa658) has two distinct lessons: [allocator-size attributes after packing](allocator-size-attribute-after-packing.md) and [already scalarized source records](scalarized-integer-record-arguments.md). Each records its own cause, alternatives and evidence. The [allocation ABI analysis/CSV](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md) separates two still-blocked Linux callers from matching generic KVM controls; removing an argument-count failure remains no Linux-function admission.

The 2026-10-10 [a028b3bf repair](https://github.com/eunomia-bpf/ebpfos/commit/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b) has its own [variadic argument/pointer-result lesson](variadic-argument-lowering-pointer-results.md). Argument storage and logical source prototypes are repaired; pointer dereference authority and whole-image admission remain separate obligations. Its [analysis/CSV](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md) retains two real compile gains and the failed/final generic controls.

## Related lessons

The 2026-10-10 [integer-result experiments analysis](../history/data/v-integer-results-20261010.tar.gz.md)
and its [stock-load CSV](../history/data/v-integer-results-20261010.tar.gz.stock.csv)
record a later physical output-buffer ABI: actual `ns_to_timespec64` and
`tnum_const` bodies compile and independently admit as globals, without being
executed. The separate generic representative compares native/BPF results and
callee state; failed fragment/debug/build attempts stay in the archive. Exact
integer layouts and private-padding initialization are required; unsupported
pointer/float or incomplete-layout cases retain their prior ABI. This is
evidence for the output-storage option above, with extra caller storage and
load/lifetime obligations, not a universal aggregate-return fix. The
[early WK leaf checkpoint](../history/wk-runs/wk-20261010T132432Z-early-integer-results.md)
confirms those two selected admissions; the full-image per-rule gain remains
pending at that snapshot. Neither fixture execution nor a successful leaf
load establishes an all-eBPF kernel boot.

[pointer return globals](pointer-return-globals.md), [native caller bridges](native-caller-bridges.md), [debug type recovery](debug-type-recovery.md).

The October 11 [finite-symbol result control/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
restricts result-ABI rewriting to LLVM `fastcc` interfaces. An empty LLVM use
list does not establish that assembly never calls a C symbol. The host control
keeps the public C result unchanged and tests graph exclusions with `fastcc`
separately. Changing the physical result also requires an exact decoder-order
attribute at the existing separate-unit ABI comparison: missing or different
orders reject, while matching units link. The rule lives in
`tools/componentizer/idioms/finite_symbol_results.h`; it grants no pointer
authority and inserts no integer-to-address conversion.

The same [finite-symbol control/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
now distinguishes a constant address from constant contents. Core
`ns_tree_from_type` returns nine fixed choices even though its eight global
objects are mutable; requiring `GlobalVariable::isConstant()` excluded that
actual WK return-ABI failure. Removing that content restriction leaves the
global definitions identical and retains all existing storage/origin exclusions.
The mutable representative matches 8,192 separate native/eBPF KVM pairs,
including writes through the decoded address. Separate-unit checks first
reject duplicate mutable definitions, then pass with one storage owner and
reject mismatched decoder orders. Raw:
`results/v-mutable-symbol-results-20261011.tar.gz`; WK gain is pending.

The [argument-selector extension/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
records original argument indices in that same exact decoder ABI. A caller must
reuse its actual argument, not reconstruct a pointer from selector bits. LLVM
accepts a `byval` call-site attribute even when the formal lacks it: the verified
negative IR demonstrates why both formal and call-site copied storage must
exclude this extension. Complete prepared host execution agrees across 8,192
inputs; nine separately extracted decoder checks pass. The representative
separate native/eBPF KVM comparison matches 8,192 pairs with NULL, aliases,
offset arguments and decoded writes. Raw:
`results/v-argument-symbol-results-20261011.tar.gz`; actual Linux admission is
still WK's pending measurement.

## Native assembly boundaries retain the real call ABI, 2026-10-12

The [P/SC native-boundary inventory/CSV](../../experiments/p-asm-files/native-boundaries-20261012.md)
records the distinction in `asm/uaccess_64.h`: `rep_movs_alternative` has a
C declaration, but `copy_user_generic` invokes it through original inline
assembly with RCX holding and returning the remaining count. Registering the
.S name from its declaration alone would omit that source call contract.
The proposed boundary is the original complete body behind the user-typed
`raw_copy_from_user`/`raw_copy_to_user` entry, retaining STAC, alternatives,
fixups and CLAC. Page helpers, user scalar accesses and special context entries
are separately marked for their real call-site ABI. This is a source review,
not a new registration, KOperation or KVM result.

The [P BusyBox boundary review/CSV](../../experiments/p-asm-files/native-priority-20261012.md)
extends that source finding: `__rdgsbase_inactive` is deliberately `noinstr`
with IRQs disabled while GS is swapped (`process_64.c:157–204`), and
`hlt_play_dead` is `__noreturn` (`smpboot.c:1478–1485`). A scalar/void BTF
prototype alone cannot express those entry and continuation requirements.
Keep the whole original GS window and the terminal CPU-offline context;
do not register separated SWAPGS calls or add a reachable return after offline
halt. Source review only; neither interface was newly registered or
executed.

The [172-name native readback/CSV](../../experiments/p-asm-files/native-symbols-20261012.md)
distinguishes 19 executable bodies lacking BTF prototypes from 91 names with
neither in each retained image. A missing BTF function is not a missing body.
Three memory alias pairs have matching extents and original declarations;
local `memcpy_orig/memset_orig` instead belong behind the public CPU-alternative
dispatchers. Keep the original prototype and destination-return identity;
equal addresses alone do not prove either. No registration or KVM result.

The [live memory selection correction/CSV](../../experiments/p-asm-files/native-memory-selection-20261012.md)
applies that finding to the declared set, reducing 174 entries to 169 while
retaining the three public dispatchers. The old selection counted source
aliases and local fallbacks separately despite the corrected inventory;
their source declarations and `SYM_FUNC_ALIAS_MEMFUNC`/`SYM_FUNC_START_LOCAL`
sites, rather than equal addresses alone, justify the change. The first six
registered imports are unchanged; matching prototypes and return identity
still need SC/WK validation.

The [original-declaration capture/CSV](../../experiments/p-asm-files/native-prototypes-20261012.md)
retains those interfaces through `typeof(&name)` variables. Clang's builtin
memory declarations encode an `unsigned long` count while the source aliases
retain the equivalent `size_t` typedef chain; comparing raw type descriptions
first failed. Effective qualifiers, widths and signedness agree. A source
array parameter such as `u32 regs[8]` decays to a pointer in its function type;
metadata capture alone cannot supply the required 32-byte span contract.

The [86-function source-emission control/CSV](../../experiments/p-asm-files/native-bodies-20261012.md)
shows that taking original inline-function addresses retains out-of-line
bodies and FUNC prototypes without rewriting their source. FUNC/VAR/LLVM
shapes and ordinary C conventions agree across all 86; three user TYPE_TAGs
and original alternative/exception sections remain. None of these names is a
standalone entry in saved WK `115821Z`, or a body/prototype in the retained SC
image. Emission therefore needs caller imports before source inlining; merely
adding native symbols cannot change already-inlined canonical callers. The
initial diagnostic also confused BTF Boolean byte storage with LLVM's logical
`i1`; respecting BOOL encoding fixes that comparison, not the source body.

The [remaining private/macro emission control/CSV](../../experiments/p-asm-files/native-private-20261012.md)
covers the last five source selections. The SHA FUNC and retained address VAR
have distinct prototype IDs (803/688) because parameter names differ; an
initial ID-equality check failed while source qualifiers, widths and register
shapes agree. Compare actual types, not prototype IDs. Private-unit inclusion
is diagnostic: production retention must use the original TU and static state,
not a second linked copy. Macro fence functions retain the original sequence
in `noinstr` text; their macro names are not original callable FUNCs. Six SHA
arguments remain a physical-call constraint even after its body is emitted.

The [early source-boundary control/CSV](../../experiments/p-asm-files/native-source-20261012.md)
adds a frontend LLVM hook that retains selected calls without rewriting bodies,
prototypes or instructions. No-list output is byte-identical and configured
frontend LTO preserves the same boundary calls. Running an attribute pass after
inlining recovers no calls. A scoped link of the two original Linux modules
renames internal IRQ functions to `.2/.3`: apply matching-image checked imports
while original module-local names remain, before merging. The pipeline-start
hook is a source/frontend extension point, not an LTO backend repair. Seventy-three
host controls pass; no source kfunc registration or KVM admission is measured.

The [BusyBox accounting publication/CSVs](../archive/experiments/rt-component-runtime/vm-analysis.md)
exposes the same source/physical distinction at compiled imports. The original
`vm_stat_account` body uses a checked byte-extent argument while its separate
caller retains the complete source record. Typed ELF linking refuses that
mismatch. The C++ import tool first checks original source types, qualifiers,
field order, complete records and register ABI, then copies the provider's
physical declaration with its actual ELF symbol. Its first copied encoded
debug name is retained as a real link failure. Instructions stay unchanged;
`.ksyms` keeps the kernel prototype. Seven compiler controls and eight paired
KVM publications pass; no new WK admission gain is claimed.

## Inlined frames can share locations across caller blocks, 2026-10-13

The [IRQ family repair/CSVs](../../experiments/p-asm-files/irq-family-20261013.md)
finds LLVM's caller branch carrying the same inline location as CLI in the
APIC calibrator, and complete CLI frames cloned into two blocks in
`perf_lock_task_context`. Grouping solely by source location falsely joins
those instructions. Match each block's complete retained body; leave the
caller branch and reject split partial bodies. The same check distinguishes
ordinary inline-asm tail hints from C transfers: changing only CLI/STI hints
leaves all 1,546 native APIC bytes equal. Attributes, operands, clobbers,
explicit tail constraints, source identity and ABI still matter. Raw
`results/p-irq-family-20261013/` retains the isolated plugins, complete producer
chain and 28 controls; five originals newly compile, with WK admission pending.

The [original I/O-delay boundary/CSVs](../../experiments/p-asm-files/native-io-delay-20261013.md)
retains Linux's `void(void)` interface despite the port instruction reading AL.
The original boot-selected native body supplies that state; an invented C input
would change its interface. All 14 callers import against the actual BTF, and
four strategies complete separate native/eBPF KVM. The first host readback
assertion wrongly expected contiguous declaration text without retained debug
and native-entry metadata; its failed output remains before the corrected check.

The [user-read ABI repair/CSVs](../../experiments/p-asm-files/native-user-read-20261013.md)
finds nine syscall/exec callers with custom `__get_user_{1,2,4,8}` register
calls. Linux's `int(void)` declarations only name those symbols: the actual
call takes RAX and returns status/value in RAX/RDX. Emit the original checked
`do_get_user_call` macro as a C-callable status/sized-output boundary; do not
register the `.S` entries with invented ordinary C parameters. The source
status constraint defines 32 bits even when the old projection ties it to a
pointer. Masked/truncated consumers bind; wide status, pointer dereferences,
wrong widths and address spaces refuse. Nine scoped codegen checks, nine ABI
controls and 1,408 separate-native observations pass. The initial replay of
all unrelated inline imports hits a target mismatch in two already-lowered
units; selecting only the getter family fixes the diagnostic scope. Raw:
`results/p-native-user-read-20261013/`.

## Complete scalar-argument frames, 2026-10-13

The [scalar native-frame repair/CSVs](../../experiments/p-asm-files/scalar-native-frames-20261013.md)
recovers formals from every matching operand, rather than assuming caller
argument order. Repeated uses must agree; unused/unrecoverable formals refuse.
Chained replacements require LLVM value handles so a later frame follows an
earlier result's replacement. The host controls cover that chain, inconsistent
uses and unchanged multi-block/computational bodies. Native function BTF still
checks the actual call. Native compiler `-pg`/`-mfentry` flags initially emit an
unsupported BPF MC instruction in the fixture; omit that native profiling as in
the existing IRQ diagnostic. LLVM 18 `DITypeRefArray` uses `size()`, not `empty()`.
Both host build failures remain in `results/p-native-scalar-frames-20261013/`.
The 702 restored frames are source imports; caller admission remains WK work.


The [constant-frame follow-up/CSVs](../../experiments/p-asm-files/constant-native-frames-20261013.md)
finds optimized callers missing constant arithmetic or an unused scalar tail,
while their volatile assembly effects remain. Debug constants only propose
specialization: the executable graph must match after LLVM folds pure integer
operations, and undefined folds refuse. Preserve an identical unfolded graph
before attempting folding. Discard only a non-trapping pure suffix with no
escaping intermediate; false constants, changed operands, missing bindings,
trapping suffixes and escaped values refuse in host controls. The initial
shared-family discarded-read refusal and old unused-result expectation remain
under `results/p-native-constant-frames-20261013/`. The 94 additional imports
are not new original admissions; WK measures those separately.

The [constant-caller measurement/CSV](../archive/experiments/u-imports/finite-loop-calls-20261013.md)
shows the same boundary in a partial diagnostic recipe. Ordinary optimization
eliminates the internal fixture helper's pointer argument, while its retained
source scope still describes a global function. The verbose load reports the
named body safe but runs out of log space; the identical quiet object loads,
then test-run returns EINVAL before the first case. Restoring the product's
existing `ebpfos-abi-debug` stage reports the helper's static linkage and makes
all 2,048 entries execute. Both executable sections are byte-identical across
that debug repair. The kernel's precise EINVAL branch was not instrumented;
no larger context, new verifier contract or admission claim follows from it.
Raw keeps every failure and the final separate-native comparisons. The fixture
now includes that actual ABI stage rather than testing only the loop pass.


The [caller scalar-slot repair/CSVs](../../experiments/p-asm-files/pointer-native-frames-20261013.md)
finds that pointer-argument matching alone restores zero of 132 CPUID frames:
LLVM has promoted their private slots to register values. Match the original
single assembly call, direct scalar loads/stores and every output field before
recovering owned, initialized locals and their lifetimes. Additional effects,
changed pointee encoding and memory facts refuse; 80 chained calls compile
within the existing stack limit. The pointer-only attempt and old diagnostic
expectation remain in `results/p-native-pointer-frames-20261013/`. Its 110
imports are caller transformations, with original admission still for WK.
Native entries themselves need no further per-entry study or differential.

## Exporting a private timer helper, 2026-10-13

The [runtime timer-wheel check/CSVs](../archive/experiments/rt-component-runtime/wheel-component-analysis.md)
then supplies matching targets but the original private `calc_wheel_index`
retains LLVM `fastcc`, while the C entry declares the source C interface.
Host import refuses `incompatible logical source prototype` before KVM in
`results/rt-wheel-component-20261013-02/`. The existing C++ `export_abi.cpp`
creates a C entry calling the unchanged internal implementation with its actual
convention; both eBPF preparation and the separate native oracle use that pass.
No check or original operation is removed. The next host attempt needs explicit
C++ `struct` tags where extern objects hide the type names; all five emitted
eBPF executables stay byte-identical after that controller-only correction.
`results/rt-wheel-component-20261013-03/` retains this failure, and `-04/`
retains 144 matching original calls per guest across eight quiescent switches.
Compiler-generated ABI entries preserve original bodies; source-call prototypes,
calling conventions and attributes still require checks at the actual stage.

## Native private C ABI and duplicate header FUNCs, 2026-10-14

The [bulk original-source retention/CSVs](../../experiments/p-asm-files/native-body-retention-20261014.md)
finds real private code with `DW_CC_nocall`: noinline and a direct
`llvm.compiler.used` function do not always preserve the original native C
interface. An allocated, used typed address record does, in four O2/Os/LTO
controls. Linux's `optimized_func,consistent_func` pahole flags are necessary
in those controls; default pahole alone accepts specialized signatures.
The first final native link then drops a duplicate header FUNC when tagging
kfuncs. Capture `__typeof__(&function)` in the original translation unit's
single-pointer record; the existing resolver consumes that exact source type
when FUNC is absent, while ambiguous FUNCs remain errors. Do not duplicate
private bodies into separate units with separate statics, infer signatures
from DWARF, or invent missing formals. Rebuilding the complete original unit
retains shared state; the generic control checks it. All 25 final prototype
graphs match captured source records. Four retain more than five BPF arguments;
registration does not remove that call limit. Initial missing-bpftool and
omitted-VAR control failures remain alongside the final libbpf/VAR readback.

## Equal source types are not equal debug nodes, 2026-10-14

The [native helper alias bulk/CSVs](../../experiments/p-asm-files/native-equivalent-aliases-20261014.md)
finds two complete helper bodies equal, including all globals and callees,
but their `DISubroutineType` node identities differ. Reuse the existing
logical source graph comparison instead of accepting opaque LLVM pointers
or rejecting every distinct debug node. A deliberate swap between the two
nominal pointer prototypes passes the host NativeSet physical ABI guard;
there is no stock load or admission in that diagnostic. Alias selection also
requires the source graph, complete body, attributes and one original named
provider; the actual image/stock checks remain separate. Eleven generic
controls cover changed logical types, callee/data identity, effects, attributes,
source, address exposure and provider ambiguity. Thirteen original non-matches
remain refused. V retains the physical-versus-logical import diagnostic;
this step changes no verifier rule or budget.

## Export the actual optimized native ABI, 2026-10-14

The [native body ABI export/CSVs](../../experiments/p-asm-files/native-physical-abi-20261014.md)
finds `__mutex_unlock_slowpath` taking one actual pointer while retained source
BTF describes a second, erased instruction-pointer scalar. All 22 scoped
BusyBox callers refuse that source prototype. A generated C entry calls the
unchanged actual implementation with its real convention and retained live
formal descriptions; BTF comes from that entry. No missing scalar value is
invented. Erased pointer capabilities, erased contracted formals, missing or
ambiguous argument records and differing physical return types refuse; live
contracts are reindexed. Thirteen generic controls and 4,096 host comparisons
pass; KVM registers the image, with no native Linux entry test required.
Twelve caller bodies newly compile; six indirect and four other prototype
stops remain, with stock body admission still WK's measurement.

Complete caller type compatibility is a separate obligation: the diagnostic
finds WK's `file.f_ebpfos_route` extension (168 bytes) absent from the retained
native type (160). The exporter keeps native descriptions and certifies no
cross-image heap-layout equivalence; V retains that diagnostic. An initial
unchanged-code audit parses several modules into one LLVMContext and gets
renamed identified struct types despite identical instructions. Separate
contexts for printed code, and a shared context for the retained debug-graph
comparison, confirm all 78 original functions/declarations unchanged. Raw
retains both false comparisons and the final audit.

## Count repair can expose a promoted private slot, 2026-10-14

The [remaining count-interface bulk/CSVs](../../experiments/p-asm-files/native-count-bulk-20261014.md)
exports twelve actual native interfaces together. `can_align_down` retains a
prototype refusal after count repair: its first source argument is `i8`, while
the original native implementation takes a pointer. The existing V census
records that promotion; bulk BTF readback confirms the pointer, three formals
and a byte-sized Boolean result. The result already matches in V's census;
it is not evidence of a Boolean-return defect. Do not invent a pointer from
the byte or count a matching arity as a complete ABI repair. V retains the
private-slot obligation, alongside seven affected roots' remaining ABI stops.
Twelve other roots newly compile, with admission still WK's measurement.
Original native entry bodies need no per-entry execution or differential;
the bulk preserves 1,430 original functions/declarations across ten modules.

## Retained private formals versus optimized caller ABI (2026-10-14)

WK’s [checkpoint](../history/wk-runs/wk-busybox-open-scope-20261014T065004Z-compiler-checkpoint.md)
loses20 BusyBox compilations after original private C prototype retention:
retaining an address prevents argument elimination even when the argument has
no executable use. `slab_alloc_node` retains6 formals while source callers
use3; eight roots share that first stop. The
[bulk recovery/CSV](../../experiments/p-asm-files/native-unused-formals-20261014.md)
projects only wholly unused native formals into ordinary C entries. It copies
instructions, keeps live argument/return descriptions and attributes, and
refuses removed LLVM/source or explicit contracts. It never supplies a guessed
missing operand. Four exports recover12 frozen host compilations; five refuse,
including live-pointer specialization and unmapped converted formals. Original
1,086 functions/declarations and four BTF live arities check; registration-only
KVM succeeds. Caller layout/extent and stock admission remain separate.

The [same-rule follow-up/CSVs](../../experiments/p-asm-files/native-unused-followup-20261014.md)
recovers five more BusyBox compilations in one image. `shmem_get_folio_gfp`
retains an unused readonly pointer; readonly describes an absence of writes,
so the proved absence of every executable use also satisfies that effect.
It is distinct from nonnull/dereferenceable or source/explicit preconditions,
which still refuse when removed. `__free_slab` describes its live C Boolean
through `DW_OP_LLVM_convert` unsigned1→8 plus stack-value; an empty-expression
formal census misses it. Accept only the exact conversion on an i1 argument
with an eight-bit Boolean source type; keep the executable bit and zeroext
attribute. Signed/different-width controls refuse. Both actual image BTF
prototypes check, including `_Bool`;397 existing functions/declarations remain
intact. Eighteen controls and8192 new host Boolean result/store comparisons
pass; KVM registers1549 IDs. Admission stays with WK, and three live
specialization stops remain. The raw incomplete-image readback failure is
retained alongside final post-link BTF success.

The [source-frontier bulk/CSVs](../../experiments/p-asm-files/native-source-frontier-20261014.md)
exposes four original C providers whose full prototypes differ from canonical
live specialization (`__do_trace_contention_begin.5500`,
`__do_trace_contention_end.5501`, `__do_trace_ipi_send_cpu.7212`,
`llist_add.15339`). Native registration is not an optimized source binding.
The initial aliases lose3 compilations; excluding those four source aliases
and projecting two wholly unused formals restores8/15 affected callers, with
zero net compile gain/loss. All1549 old BTF graphs remain identical. Fourteen
original providers register, ten source bindings become usable; stock caller
admission and remaining live specialization stay open. No missing live value
is invented to make a prototype match.

## Same arity does not preserve a live source pointer, 2026-10-14

The [constant-formal ABI check/CSVs](../../experiments/p-asm-files/native-constant-formals-20261014.md)
finds concrete source inputs lost when parameter normalization renumbers removed
formals to locals. Capture complete entry maps beforehand; transport their actual
globals after unit DCE and preserve matching-image argument checks. The legacy
extractor loses the map/global; the actual consumer control restores both, and
existing initializer-witness logic restores emitting storage only after a real use.
Private C debug prototypes use `DW_CC_nocall`; accept that source description
without treating it as a machine ABI. Poison, missing/conflicting values and
callback addresses stay refused.24 controls and24,576 generic KVM ABI pairs pass;
17 canonical caller pairs compile0→7, with WK prepared/admission checks pending.
Raw: `results/p-native-constant-formals-20261014/`.

The [native scalar-load projection/CSVs](../../experiments/p-asm-files/native-projected-loads-20261014.md)
finds another same-arity mismatch: a retained native pointer becomes an integer
load value in optimized callers. A logical BTF pointer prototype does not justify
a scalar-to-pointer cast. Export a separate C body with the proven scalar loads
projected and original other instructions/contracts intact. Readonly alone is
insufficient: an aliased store before the load gives10 versus513 in the host
counterexample. Require entry-block loads before side effects;11 controls refuse
that case. The generic KVM family includes4,096 aliased output pairs;16,384 total
pairs agree. Four actual caller pairs compile0→4, with admission left to WK.
Compressed raw: `results/p-native-projected-loads-20261014/`.

The [SC argument-identity check/CSV](../archive/experiments/sc-static-calls/LIVE-ARGUMENT-IDENTITIES-20261014.md)
finds canonical `__uart_start`'s source `uart_state *` formal described as poison,
while the actual same-position opaque LLVM pointer is the promoted `uart_port *`.
Arity equality supplied a stale object identity and misread its callback field.
When a live pointer's own source formal is explicitly described but no whole
bare argument description survives, refuse the ordinal mapping. A retained local
source declaration can still describe its actual SSA value; it supplies no entry
allocation, extent or write authority. Explicit compiler mappings take precedence;
unused inputs supply no object access to misclassify. Across 122 indirect roots
and 93 admitted source controls only this stale identity changes. Eight controls
and the existing object-type suite pass; one callback field/prototype recovers,
with no closed target set or admission claim. Raw is compressed in
`results/sc-live-argument-identities-20261014/`.

The [BusyBox wait component](../archive/experiments/rt-component-runtime/native-entry/wait-analysis.md)
repeats the C++ tag hiding error in `results/rt-busybox-wait-20261014-01/`:
`rt_native_state` names both a struct and its extern object. Explicit
`struct rt_native_state` repairs the controller after all component objects
were emitted; that attempt ran no KVM guest. The actual source entry still
passes the existing logical/physical ABI and BTF checks.

The [resumable BusyBox publication check/CSVs](../archive/experiments/rt-component-runtime/native-entry/stepped-analysis.md)
retains another independent-function boundary refusal. In raw
`results/rt-stepped-publication-20261014-01/`, the synchronous wrapper calls
validated begin and then dereferences its journal. A successful integer
return does not refine the wrapper's independently checked nullable formal;
L1 rejects `R9 invalid mem access 'mem_or_null'` after 1,000 instructions.
An explicit wrapper NULL check supplies its own source precondition. No
interprocedural trust promise, verifier extension or budget change is added.

## Ignored native pointer results, 2026-10-15

The [pointer-result ABI pair/CSVs](../../experiments/p-asm-files/native-ignored-pointer-20261015.md)
finds `finish_task_switch` physically void in optimized source while its C
prototype and matching-image FUNC return a pointer. Extraction previously
retained only discarded integer results, losing the pointer evidence. Retain
that source signature and restore only the unused native C return register;
no pointer value or pointee fact enters the caller. Reference-acquiring entries,
annotated results and unsupported calls remain refused. `schedule_tail` on244
overlapping BusyBox paths compiles0→1;24 controls and8,192 KVM ABI result/full-store
pairs pass. No original load or execution is claimed; WK admission is pending.
Raw: `results/p-native-ignored-pointer-20261015/`.

The [WK ignored-result reader refresh/CSV](../history/wk-runs/wk-ignored-pointer-handoff-20261015.md) confirms the extraction side on the borrowed prepared module: all 21,625 inventory rows stay identical, while `schedule_tail` gains the original pointer-result metadata for physical-void `finish_task_switch`. Its initial diagnostic treats `ebpfos.source.value-abi` as a direct `DISubroutineType` and stops before pinning or queue mutation. The attachment is an ordinary one-operand metadata wrapper; following that operand finds the 64-bit pointer result. The failed/corrected readbacks are compressed under `results/wk-busybox-open-scope-20261015T003254Z/next-ignored-pointer/`. This is extractor/metadata evidence, not an original load, pointer-value fact or admission.

## Scalar arrays inside native register records, 2026-10-15

The [native ABI bulk/CSVs](../../experiments/p-asm-files/native-abi-bulk-20261015.md)
finds `shmem_get_inode`'s value flags represented by a one-word array inside a
64-bit record. The exporter handled scalar fields but refused fixed arrays.
Resolve typedef element sizes through their base types; require a complete,
constant, zero-based contiguous scalar extent and retain annotation refusals.
Twelve focused controls plus 32 existing export controls pass; one 8,192-pair generic
KVM ABI family matches results/stores. The four-entry bulk gains 3 compilations;
original admission stays with WK. `do_brk_flags` remains refused because its
incoming register has no whole debug binding; a later modified stack variable
cannot replace that evidence. Native forwarding also preserves the measured
seventh stack argument; BTF alone does not encode a calling convention. Raw:
`results/p-native-abi-bulk-20261015/`.

## Native nullable result decoders, 2026-10-15

The [native nullable-result comparison/CSVs](../../experiments/p-asm-files/native-nullable-results-20261015.md)
finds four argument-or-NULL selector calls at two registered boundaries. Reverse
only the complete generated pointer decoder after matching the actual native
prototype. Comparing the native pointer to guess a selector would be ambiguous
when the actual argument is NULL; replace the decoded pointer view directly.
Source debug formal counts can exceed physical formals after IPO; the retained
result description and checked physical prototype have different roles. Three
callers advance/compile, zero losses; KVM matches 8,192 generic pairs including
2,048 NULL inputs and 3,072 aliases. Raw: `results/p-native-nullable-results-20261015/`.

## BTF record-adapter generation and carrier identity, 2026-10-15

The [whole-boundary generator PoC/CSVs](../../experiments/p-asm-files/native-record-adapters-20261015.md)
emits 5,569 complete typed C adapters in one module. BTF INT records may have
arbitrary identifier names: the C dumper emits their names without definitions.
Reify those identifiers from their widths/encodings and assert each complete
value size; the initial five missing-name errors remain raw. Anonymous records
need one shared alias per BTF ID across the callee and packet; pointer pointees
may require explicitly dumping their complete record before use. Native physical
ABI still needs independent checking because BTF does not reverse IPO.
A real KVM carrier first mistakes a target ID for the local ID expected by
`bpf_obj_new` (2 instructions); with the local ID it rejects at `path_get`
(7 instructions): identical `path` spelling does not give program-local memory
an image BTF identity. No cast or relaxed matcher is a substitute for checked
record construction/field contracts. Generic native differential matches 16,384
pairs; no generated adapter or original body is admitted/executed as eBPF. Raw:
`results/p-native-record-adapters-20261015/`.

## Image-owned record frames and native-return field declarations, 2026-10-15

The [owned-frame PoC/CSVs](../../experiments/p-asm-files/native-owned-frames-20261015.md)
replaces the earlier program-local carrier with generated native acquire/release
entries returning the exact image record type. Four unchanged BPF objects
reject with missing field authority using the before table, then admit and
execute 16,384 native-oracle comparisons with the new layout-only native-return
declarations. Stored-value typing and reference tracking still reject scalar
pointer stores, wrong records, leaks and use after release; omitting authority
also rejects. A field table is not pointer provenance or a lifetime proof.

The initial kernel C build expands Linux's `noinline` macro inside an attribute;
use `__noinline__`/`__used__` attribute spellings. The V owned-heap preparation
repeats this in `results/v-l5-ownership/prepare.log`; Linux also defines
`__alloc_size__` as a macro, so the portable fixture uses bare `alloc_size`
inside its attribute list (`prepare02.log`). Both are compiler preparation
failures, not verifier or KVM failures; final portable declarations keep the
allocator contract. Image BTF marks registered functions with `bpf_kfunc`:
that marker alone is not an argument contract.
Preserve semantic declaration/type tags and acquire/release effects rather than
moving them into unchecked fields. All 80 module APIs are processed, 60 generated
and 20 conservatively retained/refused; caller wiring and original native ABI
validation are not established by generation. Raw: `results/p-native-owned-frames-20261015/`,
including initial macro, marker and old-loader diagnostics and actual KVM receipts.

The same 80-name diagnostic finds `register_boundary.cpp` checked a conflicting
source mapping only for an already registered target. Requesting the original
`__mutex_unlock_slowpath` while its ABI bridge is bound emits a second source
mapping: C capture accepts it, but the strict compiler parser aborts. Check source
ownership before either target branch. The fixed definition parses (39 additions,
40 existing, one preserved bridge refusal); 5,009-row selector controls pass.
The before failure and after parse are in the same compressed raw.

## A packed argument pointer is not the source object, October 15

The [generic entry framework](../../experiments/rt-live/analysis.md) first
compared the retained logical signature and LLVM register kinds, then passed a
native object pointer directly to a lowered scalar-packet parameter. Both are
opaque LLVM ptr values, but the callee reads an argument word from the packet
before accessing the object. pid_delete_dentry consequently received the wrong
argument even though the bounded BusyBox stdout differential passed. Its
whole-call count also differed from native; this is not valid execution credit.

Decode the compiler's existing scalar-tail ABI: map each register and packet
field to its original native argument index, build the caller-owned packet,
and keep native pointer stores typed. Check actual physical pointer layouts
separately from the saved logical signature. Unsupported projections still
refuse; no pointer permission or verifier rule changes. The unchanged source
body then consumes the correct argument representation. Synthetic native ABI
execution reproduces the old adapter's failure and passes with the common
repair, including reordered register/packet inputs. Fresh scoped KVM checks
and separate native/compiled workload guests are retained under
`results/rt-live-20261015-01/` and the numbered roots linked in the analysis.

## Entry inlining can discard a checked pointer boundary, October 15

The [RT entry-cost follow-up](../../experiments/rt-live/inline-analysis.md)
inlines the source root into the generated native-entry adapter. Unconditional
inlining admits three previously rejected entries but makes swake_up_one fail
at its native spin-lock call: the context pointer does not satisfy that
consumer's trusted-input requirement. Keeping the verifier rejection is correct;
inlining cannot invent a lifetime or trust promise. The generic adapter retains
the compiled call boundary when a pointer formal, including a constant-offset
derivative, is forwarded to an external pointer consumer. The original source
definition and all argument checks remain intact. Other roots use ordinary
LLVM inlining, carrying source-write identity onto copied writes. Host controls
cover both call shapes and unchanged source definitions; fresh KVM admission
checks the resulting entries. The raw unconditional rejection is retained in
results/rt-live-entry-inline-preflight-20261015-01/. This is an optimization
restriction, not a new pointer permission or a verifier change.

## Constant reconstruction must precede native argument packing, October 15

The [constant/packet composition check and CSVs](../../experiments/p-asm-files/constant-packets-20261015.md)
finds complete entry witnesses for va_alloc's seven original arguments, but
the reconstruction pass capped capture at five and compared against the
already packed export. Neither pass could bridge the shortened five-register
source. Capture the supported full source signature, validate its original
image FUNC, then let the existing packet pass check the registered record ABI.
Missing, killed and poisoned values and incompatible prototypes still refuse.
One real import advances; admission and whole-module execution remain pending.
The retained KVM family compares8,192 complete result/store pairs, including
5,461 aliased-global cases. Old prepared source cannot recreate erased witnesses;
rebuild capture and preparation together. Raw: results/p-constant-packet-20261015/.

## Callback-valued fields at native entry preparation, October15

The [L1 callback-layout repair/CSVs](../../experiments/p-asm-files/entry-callback-layout-20261015.md)
finds the cold record comparator rejecting matching function-pointer fields
because FUNC_PROTO had no case. Compare return type, arity and each parameter
with the existing recursive qualifier/layout rules. Twelve actual-comparator
host controls preserve incompatible signatures; paired KVM preparation moves
87→110 of111 with23 advances/0 losses. The scalar/array mismatch remains.
No source entry executes and no hot-path check is added. The first image used
a live VAR-alias transform and rejected before this boundary; its numeric IDs
were unchanged. Freeze the metadata tools too. Raw: results/p-entry-callbacks-20261015/.

The [October15 complete native scalar-packet class/CSVs](../../experiments/p-asm-files/native-packet-class-20261015.md)
finds188 declared native definitions exceeding five physical arguments; the
existing checked mechanism exports136 and explicitly refuses52. Select each
native entry once, preserving aliases through the definition merger, rather
than selecting a named caller list. Matching register ABIs keep their original
direct entry. All7029 prior graphs/tags and136 original LLVM bodies stay exact.
The raw scheduler representative initially retained its six-formal entry:
`ebpfos-scalar-arg-packets` intentionally skips an x86-target module. Retarget
before that existing pass; then only the old arm retains the six-argument
native call rejection, and the new arm emits BPF. This is one advanced caller,
not a scheduler admission. Four bulk controls and13 ABI controls
pass;12,288 native C result/store pairs match in KVM. Raw:
`results/p-native-packet-class-20261015/`, including both diagnostic sequences.

## Native register reconstruction, 2026-10-16

The [on-demand register compiler/CSVs](../../experiments/rt-live/register-analysis.md)
uses `WeakVH` to check that a private packet allocation was deleted.
`WeakTrackingVH` follows replacement by an SSA input and can remain non-null
after the allocation disappeared, causing a false retained-packet refusal.
Tracking is appropriate for the chained result replacements above; checking
the old allocation's lifetime needs the deleting handle instead. Preserve the
original source write owner before temporarily renaming a packed body, so
inlining does not relabel copied stores as a nonexistent `.packed` owner.
The host writer/control cases retain that metadata and complete return/state
comparisons; kernel admission/execution are separately scoped.

RT's [private-call compaction/CSVs](../../experiments/rt-live/private-arguments-analysis.md)
uses the same distinction on October16: generated readers carry four dead
scalar formals beyond their used pointer. Direct native-entry binding removed
framework dispatch, but all35 reader sites still materialized those unused
arguments. The C++ pass removes only unused scalar tails of closed linkonce-ODR
helpers and updates both physical calls and debug prototypes; selected exports,
source/authority metadata, pointer tails and escaping addresses stay protected.
Simply applying LLVM deadargelim leaves the original five-argument debug type
marked DW_CC_nocall, so it is insufficient for a globally callable checked BTF
interface without matching prototype handling. The diagnostic IR is retained.

Actual KVM JITs remove140 static zeroings across10 roots while17 helper bodies
stay byte-identical. Both181-entry sets switch and restore, including eight
normal-path objects with equal code/fields but different BTF/debug metadata.
Rechecking those actual objects in KVM preserves the metadata distinction.
Eight compiler controls and4,097 host return/state pairs are diagnostics;
all-function execution, Linux per-function differentials and nanosecond savings
remain unmeasured. This repairs private argument setup without inlining reads
whose loaded-pointer provenance remains unproved.


The October16 [complete scalar-load boundary replay](../experiments/p-asm-files/native-field-bulk-20261016/analysis.md) applies the existing projection to every physical mismatch in one pass, retaining every refusal. Matching ABIs retain direct calls. The scheduler cut excludes the inside `sched_use_asym_prio` export and keeps its original policy body eBPF. `sched_rt_handler` is unchanged here because the preceding fixed-callback projection already handles its call; generated registration counts must not be reported as scheduler admissions.


The October16 [complete fixed-callback replay](../experiments/p-asm-files/native-callback-bulk-20261016/analysis.md) finds that a six-argument-only inventory missed the same callback boundary at smaller arities. The existing exporter accepts all1–6 inputs; full prototype readback distinguishes an already registered projection from a catalog-only name. Six exports advance23 checked calls on21 source callers, with WK admission pending. Plain `llvm-extract` removes the callback declarations’ debug subprograms and yields zero rewrites in both arms. Including the unchanged actual API/callback definitions from the same prepared source restores the intended diagnostic: scheduler1→21 callback rewrites, BusyBox0→3. Preserve the source descriptions needed by the rule before interpreting a no-op as its behavior. The [diagnostic CSV](../experiments/p-asm-files/native-callback-bulk-20261016/diagnostics.csv) retains that invalid comparison.


The October16 [erased native callback class](../experiments/p-asm-files/native-erased-callbacks-20261016/analysis.md) finds IPO already removed a fixed callback and an ignored integer return. Capture the exact whole entry map before source normalization, retain its callback through actual unit extraction, and bind only the encoded identity against complete old/new BTF prototypes. Preserve physical argument attributes, refuse positional lifetime/explicit contracts, and keep the ordinary constant importer's function-address refusal. The first-position callback control also requires saved logical indices when describing the new native entry; normalized original native prototypes that change BTF still refuse. One bulk export advances one caller;49 host controls and16,384 KVM userspace pairs pass. A separate timekeeping refusal is a genuine nested `file` layout difference (168/160 bytes), not missing constant evidence.


The October16 [pointer-field projection/CSVs](../experiments/p-asm-files/native-pointer-fields-20261016/analysis.md) finds two promoted pointer inputs with no direct local debug witnesses. Equal pointer types cannot identify their fields. Reuse every actual caller’s load, complete enclosing source graph and exact byte offset; the native argument must have only unconditional entry loads before effects. Keep the field’s actual pointer description and refuse unsupported load-result promises. All199 mismatches are screened; one caller/two strict imports advance, while WK admission remains pending.


The October16 [public word-record class/CSVs](../experiments/p-asm-files/native-public-records-20261016/analysis.md) finds a by-value parameter described only by a stack home whose first stored bits are already modified. That store cannot reconstruct the incoming value. The original fixed public SysV C ABI can instead identify its one-word integer record, with complete formals, ordinary calling conventions, exact storage and naturally aligned integer-only layout. Private/IPO interfaces still require their existing value witnesses. All6796 boundaries are screened; one export advances both brk callers at strict import. KVM16,384 family pairs match, with74 host controls and unchanged187-instruction/808-byte native code plus19 relocations; admission remains WK pending.


## Retaining code does not retain its dependencies, 2026-10-16

The [remaining scheduler init-boundary check/CSVs](../experiments/p-asm-files/native-retained-init-20261016/analysis.md) processes all3 APIs behind4 outside-binding stops. One original init body only calls live APIs and reads live data; a direct permanent C export has identical21 instructions/66 bytes/5 relocations. Both memblock APIs remain refused for expired/unknown dependencies. Dependency constants include nested live-data initializers; nonlocal writes refuse because boot-time storage permissions may change. Original types/parameter contracts and caller lifetime obligations stay. Twenty host controls and16,384 complete userspace pairs in KVM pass;7,374 IDs register, with7,373 previous prototype/contracts unchanged. Two actual source boundaries advance; admission remains WK pending. Raw `results/p-retained-init-code-20261016/`.


The October16 [consumer-native export replay/CSVs](../experiments/p-asm-files/native-current-exports-20261016/analysis.md) composes all pending field, public-record and retained-code exports in one invocation. A compiler source catalog is only a subset of registration: a newly available API must extend that subset without dropping registration-only providers, original targets, aliases, flags or argument contracts. Both C++ catalog tools now handle that extension, with23 positive/refusal controls. A scheduler-only source lacks the outside per-CPU caller’s field witnesses and yields zero field exports; the existing BusyBox prepared source contains them and yields the proved export. This input-scope diagnostic is not a new rule or admission loss.


The [October16 destructive-dispatch composition](../../experiments/p-asm-files/native-destructive-dispatch-20261016/analysis.md) refreshes real L1 functions from their owning compilation unit while keeping old callers, global identity and initcall assembly. Matching physical pointer ABI alone missed a changed source layout; the generic refresh now compares source prototypes too and refuses unrefreshed mutable-state readers. Seven host controls pass; the KVM family matches16,384 return/state pairs. Native disassembly exposes a constant-mode forwarder and an extra saved register: always_inline removes that path. Packing the bounded BTF ID/effect restores16-byte index records without weakening checks or claiming a timing gain.

The [entry-slot class/CSVs](../archive/experiments/sc-static-calls/NATIVE-ENTRY-SLOTS-20261017.md) repeats the attribute-macro and loader-size traps. `__noinline__`/`__used__` repair the native control build. The old linked libbpf stops at prepare-load EOPNOTSUPP before verification; building it from the matching kernel tools source gives the current load-options size and the final three verified source objects. Clang 18's sanitizer runtime is absent, so the 26 displacement controls actually use GCC 13.3 UBSan; production/native/BPF objects use Clang 18.1.3. Raw failures and exact identities remain in `results/sc-slot-consumer-20261017/`.


## Optimized native prototypes require the original formal map, 2026-10-17

The [cpu_util class PoC/CSVs](../experiments/p-asm-files/cpu-util-physical-abi-20261017/analysis.md) finds all four saved callers have legacy extracted declarations without `ebpfos.native.constant-formals`. Canonical fastcc3 retains a whole-entry debug witness for the missing original `dst_cpu=-1`; image BTF describes C4. Re-extract before packet normalization and reuse the existing importer. Equal function/file/source signatures alone cannot recover a missing optimizer constant, so a late recovery experiment was withdrawn rather than guessed. Native signature repair then exposes an independent NULL/trust obligation: reuse the generic NULL-formal body export, preserving all previous registrations, flags and types. One shared five-body component loads/publishes/restores together in KVM; the reused family matches8192 complete return/store pairs. Shared-object forced failure deliberately records workload errors2/exit1 while its journal confirms successful whole-set rollback; independent-object pilots must not be called a single loaded component.

The October17 [WK8518 setup/selection repair](../history/wk-runs/wk-sched-compiler-refresh-20261017T035501Z/analysis.md) catches the reverse catalog mistake:feeding the complete registration superset tostrict compiler source lookup aborts atfree_slab's old/checked-export alternatives. Preserve the last explicit source→ABI choices,extend unambiguous new sources,andemit metadata fromthe parsed strict output;do notselect bycatalog order ordiscard registered flags/contracts. The C++selector retains8194 prior targets,adds96,leaves228 alternatives registry-only andpasses8controls. Actual image8518 registration isunchanged;fresh function/KVM results remainpending.

The [immediate complete-source replay](../history/wk-runs/wk-sched-compiler-refresh-20261017T043405Z/analysis.md) finds a second distinction:five registry inline kinds differed from the prior compiler selection. Adopting them makes ldmxcsr's incomplete retained frame abort preparation. Preserve the explicit compiler inline/function choice too;registration effects/contracts remain matched separately. The strengthened eight controls and the actual full canonical native-preparation/LLVM verify pass(rc0). This is host preparation progress,with zero KVM/function admission credit.


The [October18 direct-varargs class/CSVs](../experiments/p-asm-files/direct-varargs-20261018/analysis.md) finds that open-boundary extraction preserves ordinary variadic C calls,while the existing fixed-export importer reads only prepared GP frames. Decode both shapes against the same complete source signature,literal format and existing typed export;default-promoted i32 words preserve their low32 bits in the i64 interface. All38 matching calls/30 originals are processed together:20 advance,4 verify,3 link together;12288 separate-native/transformed KVM return/store pairs match and10 invalid formats refuse. Missing exports,dynamic strings,pointer formats and floating operands retain their failures. An initial llvm-extract fixture erases the declaration prototype and correctly rewrites0;retain its actual source description through rewriting,then extract callers. No signature is inferred from equal register shapes.


The [October18 bulk variadic export/CSVs](../experiments/p-asm-files/variadic-bulk-20261018/analysis.md) recurs on catalog composition:the full registration intentionally retains alternative ABIs for sources such as free_slab,so parsing it as a unique compiler source map refuses before linking. Extension now preserves all alternatives and redirects only unambiguous sources;ambiguous updates still refuse. Nineteen catalog controls pass. One pass exports1,687 actual native typed bodies while retaining original flags/fixed-argument contracts;12,288 KVM native/transformed return/store pairs match,10 invalid formats refuse. This family is separate from pending BPF caller admissions.


The [October18 enum-result class/CSVs](../experiments/p-asm-files/enum-entry-20261018/analysis.md) finds346 native enum results rejected by an integer-only L1 ABI gate although callable contracts and stock global returns already support enums. Keep the same scalar width/prototype obligations for enum/enum64;use BTF kflag for their signedness and never call btf_int_encoding on enum payloads. Eight width/sign native-C comparisons and116 host controls pass;the shared KVM pipeline links17 new functions together and observes32 compiled siginfo_layout calls. These fresh source/image loads are not a matched admission comparison with older optimized WK objects. INT64_MIN in the C control must be written as -INT64_MAX-1;the bare positive magnitude is unsigned before unary minus.


The [October19 native-entry address-word replay/CSVs](../archive/experiments/u-imports/entry-address-words-20261019/analysis.md) finds that scalar packet construction erased an already checked integer address representation. Reconstructing a bounded pointer from the logical native prototype then changes loop verifier state: lruvec_lru_size rejects after68,281 processed instructions despite its existing loop guard. Preserve the producer's address-word slot indices,validate their native pointer type/width/flags,and retain integer inputs through entry restoration; the logical prototype audit and all ordinary access checks still run. The cold verifier then accepts after212 instructions. All10 class bodies/authority tables and all7 prior entry/authority pairs remain identical;shared8→0→8→0 adds1 link,lost0,with zero observed calls. Nine missing native patch sites remain explicit;this is neither a bound proof nor a new pointer permission.

The [October19 complete entry-signature cut/CSVs](../experiments/p-asm-files/entry-rest-20261019/analysis.md)
finds that a saved compiler catalog can select an IPO scalar-load projection
while fresh C still passes a typed pointer. The image also registers the
original ABI. With an explicit full registry, retain an already matching
selection; otherwise choose the original only on an exact emitted-call match,
identical effects and no declaration contracts requiring translation. Run
existing packet/result adapters first. Eighteen controls pass; the same
compiler changes retarget_shared_pending import −6→0, then the real KVM load
rejects its caller's task_struct requirement. An ABI repair supplies no missing
object/lifetime permission. The separate bulk cut adds 17 links, with zero
observed calls across four counted new functions and 13 unmeasured names.

### 2026-10-19: close the image ABI and then check the native entry context

The [complete record-entry refusal class/CSVs](../experiments/p-asm-files/entry-record-rollout-20261019/analysis.md) advances all6 former cold ABI stops by composing the existing C++ original-body exporter in the shared image builder, by owning native TU. Three native exports, compiler catalog and inline definitions must describe the same derived image; reusing the older native133 image produces0/7 compiles and is an incompatible-recipe diagnostic.65 generator controls preserve directly matching ABIs and original body instructions. Seven real source/driver/final entry loads pass; four link together and restore exactly. The other two roots and the prior linked control refuse execution_context on kernel7bd: implicit RCU duty cannot transfer from a BPF runner to a bare native entry. Consequently this run cannot claim lost0. Removing the get_current boundary instead hits the existing current_task initializer/storage obligation for all3; neither obligation is bypassed. A historical union of linked names is not a simultaneously usable whole-image set, and zero sampled calls are not original-body equivalence.


October 19 [Boolean native-import rollout](../experiments/p-asm-files/scalar-rollout-20261019/analysis.md) finds that the scalar contract gate excluded LLVM i1 even though the existing source ABI checker already recognizes Clang's eight-bit C Boolean type and keeps its zeroext convention. Admit that physical representation through the source checker; an unsigned-byte description of the same i1 still refuses. The single family has 31 host cases; 65 existing ABI controls pass. Both real selected C bodies compare unchanged, and their two callers advance from missing bindings to complete KVM admission and linking. Existing memory-read subprogram calls remain in each caller JIT; direct native helper calls alone do not establish negligible total overhead or an executed function differential ([call extract](../experiments/p-asm-files/scalar-rollout-20261019/direct-calls.csv)).


October 19 [scalar-record native contracts](../experiments/p-asm-files/record-imports-20261019/analysis.md) observes real tnum_const IR constructing its two-word result from poison. Allowing aggregate instructions alone would admit an incompletely defined result. The shared record layout check now composes with a per-word definedness proof across insertvalue, PHI and select, including extracted words; partial paths and undefined inserted scalars refuse. Existing ABI checks still require the real source argument descriptions. All35 result controls and16,384 host ABI pairs pass; six real callers move past the missing binding but retain later verifier/import stops. No new complete admission or linked name is credited.


October19 [fresh value-word import rebuild](../experiments/p-asm-files/value-imports-20261019/analysis.md) finds that a registered pure-adapter name can outlive its generated implementation when the next image starts from original native units. Skipping every registered import drops the result provider: the old-runtime control emits zero replacement modules instead of one. Reprove contract-free pure projections from the original source, regenerate missing bodies, and reuse an already supplied real projection without collision. Explicit parameter/context/reference contracts and all prior registrations remain. Fresh/reused real-ELF controls pass; value-word layouts reuse the complete existing ABI layout proof, and unused pointer formals retain ordinary BTF checks.


October19 [source-proved ignored native arguments](../experiments/p-asm-files/ignored-imports-20261019/analysis.md) follows the real pte_mkwrite NULL refusal: optimized code passes NULL because the native body never uses that formal, but its ordinary pointer prototype introduces an unnecessary trusted-nonnull obligation. After the existing total pure-body proof, publish the stock kfunc __ign parameter name only for a pointer with no executable users. Clone the checked interface; preserve original bodies, declared exports and explicit nonnull/context requirements. Actual BTF differs only in that parameter name, with all structural types unchanged. The matched22 KVM check admits/links1 new function,loses0,retains15 controls and observes1,882 compiled calls;42 host cases include unchanged declared-pointer obligations. No verifier semantics change.


October19 [bounded scalar-input native boundaries](../experiments/p-asm-files/readonly-imports-20261019/analysis.md) finds zero-sized Clang typedef nodes inside the real bpf_insn source layout; effective storage comes from the underlying type, including bitfield widths. Resolve that layout before proving constant-offset loads within the complete scalar-only input object. Keep ordinary kfunc pointer type/non-NULL/extent/lifetime checks; reject volatile/atomic reads, pointer-bearing objects, loaded-value promises, stores/calls/assembly and unproved arithmetic. The existing BTF node alone did not supply a callable import: the source-proved registration/inline interface clears the actual libbpf refusal without changing the native prototype or20 machine instructions. Applied to222 saved objects/68 imports,one provider clears one caller;53 input/38 result/65 ABI controls pass. Matched23 KVM links17 including the new atomic_ptr_type_ok,loses0 and restores all17 with85 byte checks/six equal BusyBox windows. Zero sampled calls to the new function;its individual differential and cost remain unmeasured.


October19 [named-contract follow-up](../experiments/p-asm-files/readonly-imports-20261019/name-contract-negatives.csv) catches an omitted source duty: the prior bounded-input proof accepted real formals named p__ign,p__nullable,p__uninit and n__sz. Those names themselves alter stock kfunc checks or memory effects;an unchanged native prototype is insufficient to prove ordinary pointer obligations. Refuse reserved double-underscore source formal names during inference,as the existing null-formal exporter already does. Preserve declared interfaces and add generated __ign only after the existing unused-formal proof. Five old-tool negatives now refuse;57 input/39 result/65 ABI controls pass. The bulk68-import audit and all42 emitted objects/catalog are byte-identical to pushed b1dc5caa9,so its matched23 KVM evidence is reused honestly without another guest or admission claim.


The October19 [complete remaining root-call entry class/CSVs](../experiments/v-verifier/ENTRY-ADDRESS-CLASS-20261019/analysis.md) applies the landed address-word packet metadata to all73 still-unlinked first-global-call refusals. The compiler bodies and writer tables match byte for byte; restoring a physical integer address as an unsized or special pointer made46 cold loads refuse. Retaining its checked scalar transport links41;five retain genuine pointer requirements. Both shared named runs restore all41 and match separate-native BusyBox output;the second sample records665 actual copy_from_kernel_nofault_allowed calls,not individual return comparisons. Generated-entry NULL guards26→42(net16;18 added/two removed),cycle cost unmeasured. Raw: `results/v-entry-callers-20261019/`.

October19 [frozen address identity/CSVs](../experiments/p-asm-files/entry-layout-bulk-20261019/analysis.md) finds packet cleanup retaining freeze i64 before NULL comparisons in bpf_prog_load_check_attach. The restoration proof mistook that representation-preserving step for address access. Follow64-bit/ordinary-pointer freezes through the existing cast/equality use graph,keeping the instruction;reads,writes,escapes,calls,arithmetic,ordering,merges and narrow freezes still refuse.13 host controls distinguish the cases. Applied to all54 remaining layout refusals,one entry newly links through the shared service with4,094 compiled calls andsix equal2,048-case program-load API windows;internal per-call returns and cost remain unmeasured.

## Narrow native return registers, October 19

The [RQ2 sysfs counterexample and controls](../experiments/eval/overhead/native-result-width/analysis.md) exposes a physical return-width mismatch: native kernfs_active sets AL but retains parent-pointer bits in the rest of RAX; the compiled caller tests EAX, treats false as true and leaves newly created sysfs nodes inactive. Native rebind passes, two compiled trials fail, and both restore their entry. The generic late C++ lowering materializes the defined low bits of typed native bool/byte/short calls without changing their prototypes or adding facts. Both BPF instruction selection and component ELF preparation use it. Twenty compiler controls and a four-boot original-source differential pass; containing WK acceptance is pending. The selected 227-graph scan finds eight affected graphs/nine call sites, including seven with earlier prices: keep those older compiler measurements distinct from fresh corrected timings. Raw `results/u-overhead-serio-20261019/` retains failed and corrected runs; no verifier budget or source annotation change.


October19 [split-record ABI application/CSVs](../experiments/p-asm-files/split-records-20261019/analysis.md): optimized by-value records describe adjacent physical words with complete64-bit debug fragments at offsets0/64. Reuse the complete source-layout/fragment proof before total-body inference;missing,partial,reordered,ambiguous orannotated descriptions remain refused. Real tnum exports rise1→13 of22 with unchanged originals;five caller codegen failures disappear andtwo complete loads pass. The one real-family KVM differential compares319,488 records. An uninitialized-spelling control loaded,andthe first C-subobject offset still addressed a valid16-byte BPF frame region (fp-16): neither is a valid negative. The corrected out-of-frame pointer is refused. Keep both failed controls;do not infer C allocation-bound tracking from stock stack checking.


## Packed pointer fields at native entry, 2026-10-19

The [57-name entry replay](../experiments/p-asm-files/entry-middle-20261019/analysis.md) found that select_idle_core retained its task pointer in a scalar packet, so no ordinary pointer formal existed for the early field audit. Reconstruct address bits first, then apply the existing complete use/offset audit after inlining; do not invent a typed pointer. The same57 prepared names yield37→38 entries with all37 previous object/authority pairs identical;KVM links the scheduler entry,2 entries restore,and25,542 independent native/restored ABI pairs match. Replacement-root calls remain0 andindividual equivalence/cost unmeasured. Raw:`results/p-entry-middle-20261019/`.

2026-10-24: x86 C's sixth input is native R9, while BPF's r9 is a different register; the x86 JIT also uses native R9 for private stacks, and C calls may overwrite it. The [sixth-scalar entry trial](../experiments/p-asm-files/native-sixth-entry-20261024/analysis.md) captures its raw bits without a memory capability, excludes private/reused frames, and preserves the original six-argument logical signature. Inserting the capture first in LLVM IR does not keep it ahead of pure arithmetic or branches: the initial guard rejected `mktime64` after the verifier accepted its body. Permit those register-preserving instructions, retain prior-call/re-entry exclusions, and test the emitted code. Three real entries then load and switch 3→0→3→0; 2,048 active-window date outputs match a separate native guest. The other two bindings have no per-function counters. KVM separately rejects prior calls/repeated captures at JIT time and raw scalar dereferencing in the verifier; no input pointer permission or verifier budget changes.

The [October26 A/B compiler retries and CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/A-registers/analysis.md) repeat the physical-interface constraint: adding an inferred object-pointer contract can turn an existing address-word interface into an unsupported pointer packet. Reuse the compiler's register/scalar-tail layout rule before adding that contract. Across complete changed-input comparisons, all 19 A and seven B argument-register losses disappear; one separate A stack-limit loss remains explicit. Both frozen name lists retain their compiler outputs. These are compiler results, not admissions.


The October26 [scope-C module-result control/CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/native-return-width/analysis.md) repeats the narrow native return bug at a module kfunc: requiring a vmlinux entry-ID metadata record skipped the existing width conversion for generated field interfaces. The real KVM Boolean control executes 2,048 callbacks with 1,024 wrong results before the repair and zero afterward; long results match and owner/context rejections remain. Treat typed `.ksyms` declarations as native return boundaries even when their BTF IDs are assigned at module load, preserving logical prototypes and the existing late conversion. All 17,026 baseline compiled units have identical before/after normalization outputs; six newly compiled C units change and still emit objects, with zero losses on both frozen compiler lists. Two fixture typedef-description mismatches reject before execution, and an obsolete global-control expectation aborts; those raw diagnostics remain separate from the successful execution. Whole-image C admission gain and actual frozen bindings remain pending.

2026-10-29 [verifier-first W2/CSV](../../experiments/wk-whole-kernel/w2-tiers/analysis.md): source contracts can refine an opaque pointer into a record pointer or describe its containing record and interior offset. Requiring those verifier profiles to match native pointee declarations prevented trusted source publication even when the argument and return calling convention was unchanged. Trusted binding now compares that value convention under its stated source/compiler trust; verified binding keeps the pointer and argument checks. The KVM control publishes, executes and restores the matching source interface, while a mismatched argument count refuses publication. Raw: `results/tier-abi-regression-04/`.

2026-10-29 A3 found that split BPF functions borrowed their root's native-call
descriptor table after `bpf_prog_jit_attempt_done()` had freed it. AOT export
reuses the upstream JIT and still needs those KOperation payloads and native
call models. Keep the root-owned table until final program release, where
it is already freed; no translated call-path check is added. The same KVM
probe exports all 115 functions after the repair, versus 61 successful and
54 `ENOENT` exports before it. Raw: `results/aotall-a3/jit-call-lifetime/`;
[control extract](../../experiments/aot/a3/controls.csv). Regenerate earlier
exports as well, since dangling descriptors could affect successful output.

2026-10-31: partially occupied record returns must use the shared native ABI
planner's physical INTEGER word map, including NO_CLASS holes, to retain only
the complete object's result extent. A raw MOV can carry a partial value but
cannot initialize its unavailable upper bits; a right shift reduces the known
prefix. Preserve that permission through existing numerical transfers until an
actual normalization defines the wider value. Reject wide observations and
padding loads, while checking typed forwarding exits at the same ABI extent.
The [call-boundary record-result PoC](../archive/experiments/verifier-call-boundary/analysis.md#partially-occupied-integer-record-results-2026-10-31)
retains the baseline counterexamples, an intermediate trusted-consumer result,
and final normally verified Native/component/callx execution. This does not
prove internal record padding or field-definedness. Raw:
`results/verifier-record-results/`.

2026-10-31: the same complete-object extent applies to record input registers
and incoming stack slots; the last slot's padding is not initialized input.
Use the existing record-word checker for matching calls and preserve pointer
word contracts. Outgoing by-value copies also have stack pseudo-source values:
the existing nonvolatile frame-memory lowering must recognize them so an
11-byte copy cannot recombine into a misaligned store at offset 15. Native
volatile/unknown word accesses keep their width. The [record-argument PoC](../archive/experiments/verifier-call-boundary/analysis.md#record-argument-extents-and-outgoing-copies-2026-10-31)
retains baseline controls and the real Native/component/callx execution.
Its producer rebuild also caught a stale explicitly supplied target missing
committed int128 rules. Recreate production sources from the complete pinned
patch set; a new binary built from old patched sources can regress unchanged
calling conventions. Use the retained native encoder when rebuilding this
image, since omitted VAR records invalidate existing permanent-data evidence.
The final requested locked function check and focused host checks pass. Raw:
`results/verifier-record-arguments/`, `results/test-record-abi-rerun/native_abi/`.

2026-10-31: unnamed bitfields can leave a whole NO_CLASS word in an otherwise
INTEGER-class record. Register exhaustion does not make that word initialized
at a checked stack entry. Reuse the existing word mask to withhold it and to
check matching global callers. Keep full initialization for Native memory
consumers, whose bodies may inspect padding. Clang may represent the unnamed
storage as an integer LLVM element: the common storage matcher can accept that
only outside every matched native member, with exact total size and no pointer
padding. The [NO_CLASS PoC](../archive/experiments/verifier-call-boundary/analysis.md#whole-no_class-argument-words-2026-10-31)
retains corrected alignment-bound baseline controls and actual normally
verified Native/component/callx execution. This does not establish general
internal field-definedness. Raw: `results/verifier-noclass/`.

2026-10-31: scalar-only C unions use the existing INTEGER alternative and word
proof, not a struct-only word walk or an active-alternative guess. Reuse that
proof while preserving pointer, floating, bitfield, contract and alignment
restrictions. Clang also keeps a single-eightbyte aggregate as a value argument
when it moves to the stack; requiring byval for that shape falsely rejects its
real C prototype. Larger spilled records still require byval. The [union ABI
PoC](../archive/experiments/verifier-call-boundary/analysis.md#integer-union-arguments-and-results-2026-10-31)
retains source-import diagnostics and actual Native/component/callx union
arguments and results. The existing host control is extended, not duplicated.
Raw: `results/verifier-union/`.

2026-10-31: typed named bitfields occupy their declared bit interval, not the
whole underlying scalar storage. Reuse the INTEGER aggregate proof and word
projection for typed argument/result matching, preserving bounds, overlap,
alignment and pointer/contract restrictions. The older reduced-scalar bridge
must retain its matching kernel restrictions. Wide execution observations must
cast narrow fields before arithmetic: kernel `-fno-strict-overflow` can wrap a
promoted multiplication before conversion to a word sum. The retained diagnostic
and final [bitfield ABI check](../archive/experiments/verifier-call-boundary/analysis.md#typed-integer-bitfield-records-2026-10-31)
distinguish this fixture error from native ABI transport. Raw:
`results/verifier-bitfield-abi/`.

2026-10-31: a direct Source program entry needs the production backend's native
frame BTF records even for an ordinary scalar prototype. Stock LLVM can emit
the object successfully while the kernel still treats its entry register as a
tracing context; a trusted retry cannot repair the publication prototype. The
[direct-entry PoC](../../experiments/v-linking/l9/direct-entry/analysis.md)
compares stock and modified upstream LLVM on the same mapping guest. Default
Source compilation now selects the existing `bpf-codegen`; host-only packaging
diagnostics choose stock LLVM explicitly. Keep the actual source function as
the entry and use a matching guest/module build, rather than reintroducing a
context adapter or manufacturing frame metadata. Raw failure and successful
publication/rollback receipts remain in `results/autobind-l9/direct-entry/`.

2026-10-31: an unaligned ordinary integer member makes a packed record MEMORY,
even with argument registers available. Apply that alignment before projecting
record words; retain the separate bitfield interval rule. The Native encoder
also needs the same complete layout through its later filters: a logical
parameter index cannot decide whether a packed stack argument is uncertain.
Reuse the existing INTEGER/MEMORY classifier, retaining wrong-register,
conflicting-prototype and unknown-layout checks. Build module BTF with the
declared encoder, and distinguish insmod failure from verifier/body execution.
The [packed argument PoC](../archive/experiments/verifier-call-boundary/analysis.md#packed-memory-arguments-and-the-native-encoder-2026-10-31)
retains the assigned coherent callx rerun, missing FUNC diagnostics and final
normally verified native/component/callx execution. Raw:
`results/verifier-packed-arguments/`.

2026-10-31: variadic list placement follows the complete named ABI, including a
MEMORY record's incoming area and a hidden result pointer's register. The
existing ABI handles both; keep their native C/component/callx observations
in the shared function check. Field-loaded variadic callx still lacks the
provider tail proof and remains trusted. The [variadic record check](../archive/experiments/verifier-call-boundary/analysis.md#variadic-records-and-one-collected-fixture-2026-10-31)
retains that distinction and repairs the fixture's late live-source reads.

2026-10-31: private scalar storage is part of a Native provider's own frame,
not an additional caller-memory interface. The existing footprint proof now
checks static allocation extent, nonescape and every scalar load/store, while
retaining caller-write and opaque-access restrictions. LLVM capture tracking
conservatively captures volatile address uses; reuse its traversal and check
those accesses in the same footprint rather than treating a volatile private
cell as a publication. Negative C controls must retain the bad instruction:
Clang folded one out-of-range access into a poison return, so its final
`optnone` control checks an actual bad load. The [private Native provider
PoC](../archive/experiments/verifier-call-boundary/analysis.md#native-providers-with-private-scalar-storage-2026-10-31)
retains the assigned coherent fixture rerun, metadata/machine equality controls
and normally verified Native/component/callx execution. A pending provider
fixture captured before its contract producer repair is not a regression of
the published fixture-capture change.

2026-10-31: named bitfields do not make every word of a record scalar. Keep a
separate pointer word's BTF ID and physical pointer carrier while reusing the
existing INTEGER layout/bounds/overlap proof and bit-interval projection.
Scalar-result and legacy reduced-scalar callers retain their pointer exclusion;
classification supplies no pointer authority. The [mixed record ABI PoC](../archive/experiments/verifier-call-boundary/analysis.md#pointer-words-beside-named-bitfields-2026-10-31)
retains the causal host matcher refusal, Native/component/callx register/stack
execution and actual scalar-address/NULL callx rejections. Its guest bitfield
word is fully occupied; no new internal-padding permission is claimed.

A sole entry taking its own address or calling itself still needs the stock
subprogram JIT fixups. Rung 1 loaded `do_restart_poll` as trusted but its AOT
export returned ENOENT. The retained `__release_child_resources` export was
more subtle: it returned success while its recursive call named an unrelated
Native helper. Check both function-address and direct-call operands before
the singleton shortcut, retaining normal cycle rejection and using the existing
splitter/index/address fixup. The [focused repair](../../experiments/aot/a3d/rung1/self-reference/analysis.md)
retains the bad exports without executing them and executes the corrected
bounded recursion in KVM. A newer kernel cannot silently replace a frozen
cohort with private symbol bindings; matching full-rung export and AOT boot
remain separate unfinished checks.


2026-11-01: LLVM local-object alignment does not describe the JIT's effective
native frame. The full rung-1 AOT image reached its first compiled startup
helper, stored a GDT descriptor through R12 and loaded zero bytes through RBP.
The native-entry prologue now realigns every native frame, while the existing
inline-assembly selector protected only alignments above eight. Materialize
frame-index addresses for functions carrying the BTF native-frame contract,
including packed and ordinary locals; preserve the stock binding of untyped
raw fragments. Keep address carriers live through hidden captures with LLVM
liveness, rather than blanket early-clobber constraints: fixed high/low source
registers can intentionally overlap. The [call-boundary report](../archive/experiments/verifier-call-boundary/analysis.md)
retains the real boot breakpoint, the failing controls and final fresh KVM
export; complete repaired rung boot remains a separate acceptance check.

Rung3 repeats the stale-export-engine case after Native36 bodies load
successfully: an IRQ-domain self call exports as bpf_jit_alloc_exec_limit+5
and returns a memory-limit value during AOT47 boot. The already published
singleton-call JIT repair2145f9d7f must be present in the actual export
guest. Rebuilding its native engine and exporting the unchanged program
produces the correct self PLT32 -4; the complete export must then be
refreshed before another B verdict. [Rung3 evidence](../../experiments/aot/a3d/rung3/analysis.md).

The rung3 Native48 refresh also demonstrates why private bindings matter:
retained Native36 string externs disappear in the newer kernel, so its
successful focused recursive export cannot qualify the full cohort.
Rebuilding the frozen source with its original plugins and only the
published singleton JIT repair retains those symbols. The unchanged
recursive and private-string objects then export in real KVM; full A/B
remain separate. See the same rung3 report and matched-current receipts.
