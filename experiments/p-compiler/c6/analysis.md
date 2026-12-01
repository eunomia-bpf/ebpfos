# Inline assembly through the trusted compiler, JIT and AOT link

## Question

Can the BPF backend carry source x86 inline assembly without a per-instruction
lowering, while the existing x86 JIT and AOT exporter preserve its bytes,
register bindings, goto edges, sections and relocations?
Do the native and JIT comparisons also start from equivalent initialized
x87/MXCSR contexts when an asm-goto edge leaves caller-clobbered state?
Does the load retain the compiler's actual function and stack-layout records?
Can native register bindings and memory operands survive an aligned local frame?
Can an explicit `alignstack` statement use the existing native frame contract?
Can the same current source controls run as exported AOT bodies in their
original native object context, including frame alignment and exception paths?
Can the wire-format and shared-source controls use the same existing JIT-object
export implementation?
Do symbolic assembly operands retain the native binding and relocation addend
when the LLVM value is a compiler import alias?

## Setup

COMPILER takes over the INLINEASM and ASMJIT implementations. The producer is the
modified upstream LLVM 18.1.3 BPF target and upstream x86 MC assembler, built at
`/workspaces/asm-inputs/build/bpf-codegen`. The default LLVM patch pipeline
reproduces the producer. The [wire format](../../../runtime/link/native-sequence.md)
was published before the implementation, in `3c891add44`.

The [shared C fixture](../../../runtime/tests/fixtures/inlineasm_cases.h) is
compiled natively and through that BPF backend. Its input adapter retains the
bodies, changes the target's scalar layout and removes x86 tuning attributes.
The actual compiler frame sizes go to the privileged trusted loader. The
runtime guest is Linux `7.1.8+ #3 SMP PREEMPT`, built October 30 at 01:25:40 UTC.

The explicit-alignment control is one [LLVM source body](../../../runtime/tests/fixtures/inlineasm_alignstack.ll),
compiled natively by Clang 18.1.3 and linked into that same test module, and
linked into the shared source module for the BPF backend. Both paths retain
the statement's `alignstack` flag. Its local requires alignment; the statement
observes RSP and updates that local. The current positive guest is Linux
`7.1.8+ #10 SMP PREEMPT`, built October 30 at 14:56:54 UTC in the existing
ASMJIT build directory. Its image is
`/workspaces/asm-inputs/transport/alignstack.bzImage`. This focused image comes
from the shared kernel checkout with other workstreams' pending edits; it is not a
clean source snapshot. Kernel commit `75dc2045cd` contains only this workstream's
JIT change. The earlier guest remains the rejection baseline.

The AOT control exports the JIT's objects, finishes their ELF records and links
those bodies into a module and then into the retained native kernel object.
The boot guest reports Linux `7.1.8+ #9 SMP PREEMPT`, built October 30 at
06:23:41 UTC with Ubuntu Clang/LLD 18.1.3. This is the predecessor's prepared
kernel plus the focused built-in control, not a clean snapshot of kernel HEAD.
Its seed configuration and retained build are under `/workspaces/asmjit-inputs`.
KVM uses the host CPU, a BusyBox initramfs and `noapic`.

The current source AOT control uses the same shared C and LLVM inputs as the
native/JIT comparison. Its userspace checker calls the existing
`runtime/aot/export.h` exporter for each actual JIT body. The existing AOT
`finish` and `replace_functions` modules install those bodies into the compiled
test module's original object context. Normal Kbuild runs final objtool and
links the module, including its original alternatives, jump labels, exception
records and native storage bindings. The original native module supplies the
oracle's function table. The same comparison harness calls the linked AOT
bodies directly, with complete unsigned-long return values, context memory,
callee-saved GPR, IRQ and x87-stack checks. These calls and test-context helpers
belong to the test harness; no helper or check is added to a translated function.
This uses the same October 30 guest `#10` as the explicit-alignment control;
no kernel build or configuration change is made in this milestone.

[config.json](config.json) records the inputs and commands. Shared-C observations
append to [results.csv](results.csv); JIT/AOT observations append to
[the consumer CSV](../../asmjit/c6/runs.csv). Raw outputs remain under
`results/asm/` and the predecessor runs under `results/inlineasm/` and
`results/asmjit/`. Positive loads request `BPF_F_TRUSTED_KERNEL` and explicitly
skip the safety proof. Negative controls use ordinary verification.

MEASURE published the completed matching native24 compiler stage in
`969b354843`, covering the configured full-LTO and non-LTO source inputs in
its [compiler-stage report](../../../archive/experiments/measure/rungs/01-minimal-matched-source/2026-10-30/stages/compilation/analysis.md). Source, original native object and export
guest now use the same captured cohort. This replaces the earlier mixed
source8/guest23 setup whose private storage suffixes differed. This workstream adds
no measurement or coverage numbers; the linked report owns those results.
Verifier/JIT export and a complete matching AOT image remain separate, unfinished
stages. The focused KVM controls above retain their recorded guest identities.

## Change

After LLVM register allocation, x86 MC assembles each remaining statement into
one native-sequence record. It retains bindings, mapped and scratch clobbers,
final BPF goto deltas and every emitted ELF section and relocation. Scratch and
flag outputs are captured on every exit. Existing KOperation and BPF-assembly
producers keep their existing forms; empty compiler barriers need no bytes.

COMPILER adds coordinated constraint-column selection using actual immediate ranges,
and LLVM register classes for scalar accumulator choices, x86 high-byte and
legacy registers. Scalar `A` permits RAX or RDX while retaining ties and the
original width. Empty asm
with architectural-register alternatives also reaches native preparation.
There is no function list or instruction-pattern table.

Explicit high-byte bindings now keep AH, BH, CH and DH distinct from their low
aliases. The old producer assembled the valid native `addb %al,%ah` as
`addb %al,%al`. The existing native-sequence producer now transfers high-byte
values through ordinary LLVM spill space and allocated BPF registers. Statements
within a function reuse that private per-invocation storage. This also works when every legacy register group is occupied. Register allocation
sees the affected whole-register writes; all high-byte results are saved before
flag, scratch or result copies can overwrite another byte in the same register.
The call's values, metadata, operand bundles and goto successors are retained.
The JIT and record format are unchanged, with no added helper call or check.

Wide integer operands now use LLVM's ordinary legalized register groups instead
of the producer's scalar-width refusal. Every register part has a binding row,
in low-to-high order. A 128-bit x86 `A` operand binds the existing accumulator
class to RAX followed by RDX; scalar `A` still permits either register. Merely
removing the old width refusal is insufficient: a diagnostic build can assign
the words in reverse order, so a high-word-only result reads the low product.
The fixed pair uses LLVM's existing physical-register constraint machinery;
there is no runtime word swap, helper or added call.

Native stack/frame register intrinsics now use the existing JIT register
mapping, alongside inline assembly that reads those same registers. Native C
relations, low-word reads and full-width self writes pass the shared KVM
comparison. The [named-register PoC](../c5-named-registers/analysis.md) records
the native source scope, corrected objtool test annotation and remaining limits.

Non-GPR clobber declarations now go to the same upstream x86 MC register parser
that assembles the statement. The BPF backend has no values allocated in those
registers, so it retains the source bytes without manufacturing a BPF register
binding or a save operation. General-register aliases still produce their
ordinary allocation effects, including mixed-case aliases. Empty statements
with architectural clobbers take this path; ordinary empty compiler barriers
stay ordinary BPF. Unknown native register names remain real compiler failures.

The shared C vector control loads a full-width integer, performs packed
arithmetic in XMM0 and stores both words. The native oracle and JIT invocation
run inside Linux's FPU context helpers in the test harness. Those helpers are
test setup; no helper is added to a compiled program or its production caller.

Scalar floating-point and fixed-vector operands now travel through the same
producer as raw bits in ordinary integer carriers. The BPF target's existing
split/join hooks pack vector lanes into contiguous words for inline assembly;
ordinary function ABI decomposition keeps its existing path. Native register
selection honors fixed registers, ties, early clobbers, clobber aliases and
coordinated alternatives. Narrow generic bindings use the baseline register
bank; wider values and explicitly named extended registers retain their source
instruction requirements. Scalar transfers use native register moves. Wider
transfers use ordinary private LLVM spill storage, reused across statements.
All outputs are captured before leaving on either fallthrough or goto edges.
The JIT, record layout and AOT exporter are unchanged.

Repeated values share a native register and input transfer. LLVM's instruction
simplifier and transparent bit casts also identify equivalent bit patterns.
This fixes an observed intermediate object that needlessly used extended
registers, introducing AVX-512 moves into a source that native LLVM compiled
with ordinary SSE (`vector-operands-equivalent-disasm-before.log`). That
intermediate object was not executed. The repaired equivalent-input control
has the same ordinary move and source NOP as the repeated-input control.

The shared C operand controls keep integer entry/return signatures and enable
SSE2 for native compilation. They exercise NaN payload bit patterns, packed
word and byte lanes, a fixed vector register, early clobbers and both goto
paths. The existing FPU test context covers both native and JIT execution.
Advanced vector and MMX forms receive object checks, with native Clang source
acceptance recorded separately; they receive no instruction-execution credit.

Expected native-assembly rejections now use LLVM normal fatal-error reporting.
The existing codegen driver retains their full diagnostic and returns its
body-emission status to the shared emitter. The caller removes partial
objects and can continue with other functions. Internal crashes and output
failures retain their distinct outcomes. This repairs the observed SIGABRT
that the shared pipeline correctly treated as a pipeline error.

The inherited x86 JIT emits the bytes and preserves its scratch registers in
reserved frame slots. Runtime section handling uses Linux's shared module
allocation, architecture finalization, patch subscribers and retirement. AOT
exports the original records and the final JIT locations for ordinary ELF
relocation. It preserves data-only statements and NOBITS memory extents. Original
non-allocated payloads, including objtool assembly annotations, retain their
bytes and relocations for the normal AOT checks without runtime addresses.

COMPILER also fixes final image placement. Allocated input sections absent from the
native linker script join its existing text, read-only data, writable data or
BSS ranges according to their ELF flags and type. Existing script selectors
remain authoritative. Input bytes and relocations do not change. Bitcode stays
with the native linker; section placement can read stripped BTF ELF inputs
without requiring a symbol table. This rule covers native and compiled inputs.

The transport now handles x87 stack operands. It loads declared inputs in
stack order, accounts for tied results and implicitly popped inputs, saves
each distinct result at extended precision, drops unused inputs and converts
typed aliases independently. Extended floating values use padded integer
carriers with their original width retained. Standard CFG and SSA utilities
restore extended results on every asm-goto edge, including PHI uses. The same
normalization fixes the escaped BPF-asm extended carrier that crashed LLVM;
repeated extended inputs share their conversion.

The native test module enables x87 with `-m80387`. Its existing FPU test
context initializes x87 and MXCSR. Caller-state comparisons now include the
x87 stack position. Finite arithmetic, sine/cosine, status reads, aliased
outputs and extended values on both goto paths match native, including bytes
outside the extended payload. No product helper, wrapper or ABI is added.

The x86 `A` operand modifier now prefixes the selected register with `*`, as
the upstream native printer does, for general, vector and x87 registers.
Native Clang accepts the indirect-call source that previously failed in this
backend with `unsupported register modifier A`. The rule extends the existing
register printer; it does not recognize call patterns or add a call.
Object controls compare the emitted register strings with native output.
The shared C control calls a native integer leaf through a pointer supplied
in its input object, declares the original caller clobbers, then stores the
result and reads the context again. The existing native test module supplies
that leaf; the compiler and JIT add no wrapper or import mechanism.

Operand modifiers also retain native fallback behavior across operand kinds.
The `c` and `P` modifiers leave register operands unchanged, including native
vector and x87 bindings. Register-width and vector-family modifiers on constants
retain the ordinary immediate form in either assembly dialect. This uses the
same printer, without changing constraint selection or recognizing instruction
patterns. Native-accepted register arithmetic previously failed with
`unsupported register modifier c`; the shared C version now reaches the JIT.

The `V` modifier now selects the full 64-bit GPR name even for a narrow
operand. Previously it only removed `%`, keeping the narrow register name.
Native Clang prints `rax` for the same narrow AX binding, while the old
producer prints `eax`. Linux uses this modifier to construct register-named
indirect-call symbols in `asm/nospec-branch.h`. The focused shared C source
uses an assembler conditional to expose the spelling difference without
depending on an imported thunk. Before the fix, its return value and context
memory differ in real KVM; after the generic width-selection fix, both match
native. The original assembly retains its own instructions and compile-time
conditional. No product runtime check, call, JIT change or record change is added.

The differential controller now initializes the same x87/MXCSR context
separately for each oracle. The input-only x87 asm-goto control exposed an
incorrect test assumption: native Clang leaves its x87 input on the taken edge,
as does the existing BPF producer. Running the JIT after native in one shared
context compares different starting stack positions. The resulting mismatch
does not establish a backend error. The native module's disassembly confirms
its edge behavior; the corrected independent contexts give matching native/JIT
returns, complete memory and caller-state observations on both paths.
The first unit assertion required a pop on both exits; the native disassembly
disproved that expectation and it was removed. The final unit checks the input
binding, source instruction and goto target transport. No producer or JIT
cleanup rule is changed. The context helpers remain test setup.

The same test runner now compiles with debug information and loads the BTF
from the resulting object. It uses the emitted function IDs and stack-layout
tags instead of manufacturing a replacement prototype. This makes the existing
native-frame contract reach the verifier and JIT for every control. The object
is sent through the same guest transport as the instructions and native records.
A host control confirms that a source local requiring alignment retains that
requirement and the actual compiler frame size in BTF.

Native RBP/EBP bindings now use the existing incoming-frame register alias,
separate from LLVM's local-frame base. For aligned frames, the instruction
selector materializes each frame address into an allocated GPR. The existing
native-sequence operand decoder is shared with a pre-allocation step that keeps
output carriers from overwriting address inputs before result captures finish.
The same frame-address rule covers source operands and generated transfer
storage. Ordinary frames retain their previous allocation constraints.
The compiler emits ordinary address calculations; no new call, runtime check,
storage mechanism, native-record format or JIT rewrite is added.

The shared C control requires an aligned local, reads RBP through both a named
register and an asm binding, updates local memory, computes a vector result,
clobbers R12 and takes either asm-goto edge. The old producer reaches the JIT
and fails with `native sequence RBP binding cannot address a realigned BPF frame`.
The corrected producer passes the native comparison, including complete context
memory and caller state. An initial allocation change protected outputs in
ordinary frames too and caused unit register-pressure failures. The final
pre-allocation step uses the actual aligned-frame requirement; the ordinary
controls pass again.

The JIT now honors an explicit `alignstack` request when the program already
has the native frame contract. Its ordinary prologue establishes the alignment
that the compiler records in BTF. The native-sequence bytes and original flag
are retained. The JIT still rejects the request without a frame contract.
The existing raw-input consumer exercises that negative load without invoking
the program; its rejection mode no longer needs the execution device. Both
checks use the existing guest runner. There is no per-statement stack adapter,
runtime check, hidden storage, new wire format or new verifier rule.

The original source-object AOT link exposed orphan native side code: removing
an exception-table record left `.fixup` bytes jumping into a displaced function.
The existing alternative-code retirement module now also uses exception entry
points and follows anonymous side sections reached by displaced code. Its
existing decoded-reference closure preserves shared entries, public symbols,
retained data pointers, local branches and in-place fallthrough. Known Linux
entry annotations take precedence over whole-section candidates. Unreachable
old bytes become NOPs at their original offsets and lose their old relocations;
the newly exported source bytes and records use their existing import path.

The first preparation also ran objtool on the joined object before normal
Kbuild ran it again, producing an already-present ORC-section error. The runner
now leaves final validation to normal Kbuild. This setup error ran no guest.
The LLVM native object is reused from the existing source build, and both JIT
and AOT use the same checker and comparison implementation.

The older wire-format checker also now calls `aot_export_fd` from
`runtime/aot/export.h`, replacing its copied size/query/write implementation.
The same production helper therefore serves image exports and both native
assembly consumers. It retains its usual function information, error records
and indexed object filenames. The existing host probe reads that canonical
filename and keeps its normalized AOT input names. Rejection-only mode does
not open an export stream or require the execution device. This consolidation
changes the test tool, not the translated function or kernel implementation.

The producer also incorporates IMAGE's published `9a9ae59832` repair for
symbolic assembly operands. The native emitter now uses the existing shared
native-import name reader for functions and address imports. It retains the
original native name and relocation addend instead of emitting the compiler's
alias. The [original failure and focused repair PoC](../../aot/a3d/rung1/native-asm-bindings/analysis.md)
records actual trusted-JIT rejection of an unresolved alias, followed by JIT
emission/export after repair. No second symbol-binding implementation is added.

COMPILER rebuilt the producer through the normal pinned-LLVM patch pipeline in
the same build directory. Tagged function/address and untagged symbol units
pass with zero, positive and negative relocation addends. The existing shared
source then passes both native/JIT export and direct native/AOT KVM comparison
on the recorded guest `#10`. These rebuilds use current shared compiler
headers; they are not a clean compiler snapshot. Observations append to
[driver-results.csv](driver-results.csv). The native/JIT and AOT module load,
execution, missing-frame rejection and retirement statuses are successful.

The shared AOT replacement rule subsequently gained native jump-table
retirement in IMAGE's `d131865909`. Its [primary PoC](../../aot/a3d/rung1/native-jump-tables/analysis.md)
records the dispatcher link failure and repaired dispatcher AOT boot. The
existing replacement module retires anonymous read-only code-address tables
whose allocated readers are all displaced; live readers and protected data
retain their existing link checks. This adds no second replacement pipeline.

The focused table-retirement and existing alternative/side-code units pass.
COMPILER also reuses the prior `native-symbol-integration-kvm` JIT exports for
a fresh original-object replacement and native/AOT KVM comparison. The shared
C/LLVM controls pass, including alternatives, jump labels, exceptions, aligned
frames and operand captures. Module load, execution, rejection and retirement
statuses are successful on the recorded `#10` guest. No producer, fixture,
kernel or compiler/JIT rule changes in this follow-up. The extract appends to
[driver-results.csv](driver-results.csv).

SECTION subsequently completed matching-source admission and JIT export in
real KVM, published as `1acab26b2b`. The retained setup is in its
[config](../../aot/section/config.json): the modified upstream LLVM 18.1.3
BPF target includes the shared native-symbol binding repair; source, native
object and export guest use the same prepared `#272` cohort. Its actual load
outcome classes are trusted and verified, with no native JIT refusal or
transport failure. This is supplied integration evidence from SECTION's run,
not another COMPILER population run or a coverage measurement.

The subsequent full link fails on unresolved `__aot_pool_configured_*`
symbols (`results/section/full-link-dynamic-callee.log`). That storage/link
integration remains assigned elsewhere. JIT export does not establish a
completed AOT image or native/AOT workload parity; the focused C6 execution
controls above retain their separate scope.

## Results

| Focused control | Result | Raw evidence |
|---|---|---|
| Matching-source admission/JIT export supplied by SECTION | Complete; trusted/verified outcomes, no native JIT refusal; final image link fails separately | `results/section/dynamic-callee-source-export/`, `results/section/dynamic-callee-export-outcomes.log`; [setup](../../aot/section/config.json) |
| Native jump-table retirement and existing side-code controls | Pass; live/protected cases retain their link checks | `jump-table-integration-unit.log` |
| Shared source native/AOT after jump-table retirement integration | Pass; original-object replacement and actual linked execution | `jump-table-integration-aot-kvm/run/` |
| Native symbol-binding units after normal producer rebuild | Pass; native target names and signed addends retained | `native-symbol-integration-unit.log` |
| Shared source native/JIT export after symbol-binding integration | Pass; existing rejection controls retained | `native-symbol-integration-kvm/run/` |
| Shared source native/AOT after symbol-binding integration | Pass; linked bodies execute and modules retire | `native-symbol-integration-aot-kvm/run/` |
| Matching configured-source compiler stage | Published by MEASURE; compiler stage only | [MEASURE report](../../../archive/experiments/measure/rungs/01-minimal-matched-source/2026-10-30/stages/compilation/analysis.md) |
| Shared exporter and native-sequence ELF/format controls | Focused units pass | `results/asm/shared-export-unit.log` |
| Wire-format checker using the production exporter, including runtime patching and fault recovery | Native/JIT parity, exports and unload pass | `results/asm/shared-export-runtime-kvm/run/` |
| Those canonical exports linked as AOT through the existing probe | Native/AOT comparison and module lifecycle pass | `results/asm/shared-export-aot-kvm/run/` |
| Updated rejection-only consumer with the shared-source controls | Native/JIT comparison passes; missing-frame JIT rejection still completes without the execution device | `results/asm/shared-export-negative-kvm/run/` |
| Current source JIT objects exported by the existing exporter | Pass; actual trusted JIT output retained | `results/asm/source-aot-checked-export-kvm/run/` |
| Original native-object replacement | Stops at a retained `.fixup` jump into displaced code | `results/asm/complete-source-aot-kvm.log` |
| Side-code retirement, shared/live entries, decoder absence and existing compiler/AOT controls | Focused units pass | `results/asm/source-aot-commit-unit.log`, `source-aot-final-unit.log` |
| Initial candidate ordering | Existing annotated-entry unit fails; corrected before publication | `results/asm/side-code-unit.log`, `side-code-final-unit.log` |
| Duplicate objtool invocation during preparation | Existing ORC section rejects the setup; final runner uses normal Kbuild validation | `results/asm/complete-source-aot-fixed-kvm.log` |
| Current shared source linked as AOT, including alignment, goto, vector/x87 and exception controls | Native/AOT parity with full C return values, complete context memory and caller state | `results/asm/source-aot-manifest-kvm/run/` |
| Explicit alignment request with the compiler's native frame contract on the old guest | Actual JIT rejection | `results/asm/alignstack-contract-before-kvm/run/` |
| Alignment flag, actual stack-layout BTF and existing backend/format controls | Focused unit controls pass | `results/asm/alignstack-unit.log` |
| Shared LLVM body with explicit alignment and local-memory update on the rebuilt guest | Native matches trusted JIT; ordinary verifier rejects; full memory, caller state and unload pass | `results/asm/alignstack-contract-kvm/run/` |
| Same bytecode loaded without a native frame declaration | Trusted JIT rejects with the missing-contract diagnostic | `results/asm/alignstack-contract-kvm/run/stack-reject.stdout.gz`, `kernel.log.gz` |
| Initial LLVM fixture metadata | BTF rejects missing formal argument name before JIT; retained debug argument added | `results/asm/alignstack-before-kvm/run/` |
| Original aligned-frame emission | Actual trusted JIT rejection, `fd=-524` | `results/asm/aligned-frame-before-kvm/run/` |
| Initial broad output protection | Unit register-pressure failure; superseded by aligned-frame selection | `results/asm/aligned-frame-unit.log` |
| Saved patch rebuild and frame/register/operand controls | Pass | `results/asm/aligned-frame-patch-{configure,build,unit}.log` |
| Aligned address carriers, physical frame aliases and goto capture constraints | Focused unit controls pass | `results/asm/aligned-frame-goto-unit.log` |
| Shared C aligned local, RBP bindings, vector captures, R12 clobber and both goto paths | Native matches trusted JIT; ordinary verifier rejects; full memory, caller registers, IRQ and unload pass | `results/asm/aligned-frame-goto-kvm/run/` |
| Emitted function and stack-layout BTF, including an aligned source local | Focused unit controls pass | `results/asm/compiler-btf-unit.log` |
| Existing shared C controls loaded with the compiler's BTF | Native matches trusted JIT; ordinary verifier rejects; full memory, caller state and unload pass | `results/asm/compiler-btf-kvm/run/` |
| Input-only x87 asm goto in a shared sequential FPU context | Misleading caller-state mismatch; both native and JIT leave an input on the taken edge | `results/asm/x87-input-goto-before-kvm/run/`, `results/asm/x87-input-goto-native-disasm.log` |
| Initial cleanup assertion | Incorrect expectation, removed after checking native output | `results/asm/x87-input-goto-before-unit.log` |
| Input/goto transport and existing backend controls | Pass | `results/asm/x87-matching-context-unit.log` |
| Separate initialized x87/MXCSR contexts, including input-only goto paths | Native matches trusted JIT; ordinary verifier rejects; full memory, caller registers, IRQ and unload pass | `results/asm/x87-matching-context-kvm/run/` |
| Native full-register names for narrow and full-width AX/R8 operands | Native accepts and prints full names | `results/asm/full-register-name-native.json` |
| Old producer's narrow `V` spelling and shared C execution | Unit mismatch; native/JIT return and memory mismatch in KVM | `results/asm/full-register-name-before-unit.log`, `results/asm/full-register-name-before-kvm/run/` |
| Corrected width selection in both assembly dialects | Focused unit controls pass | `results/asm/full-register-name-unit.log` |
| Shared C assembler conditional using a narrow operand's `V` name | Native matches trusted JIT; ordinary verifier rejects; full memory, caller registers, IRQ and unload pass | `results/asm/full-register-name-kvm/run/` |
| Native register arithmetic and operand-kind modifier spelling | Native accepts; old backend rejects `c` on a register | `results/asm/kind-modifiers-native.json`, `results/asm/kind-modifiers-before.json` |
| General/vector/x87 register modifiers and AT&T/Intel constant spelling | Pass after saved-patch rebuild | `results/asm/kind-modifiers-patch-unit.log` |
| Shared C arithmetic using `c` and `P` register operands | Native matches trusted JIT; ordinary verifier rejects; full memory, caller registers, IRQ and unload pass | `results/asm/kind-modifiers-kvm/run/` |
| Native indirect-call and register-prefix source; old backend outcome | Native accepts; old backend rejects the modifier | `results/asm/indirect-modifier-native.json`, `results/asm/register-prefix-native.json`, `results/asm/indirect-modifier-before.json` |
| Indirect-call bytes, scratch-clobber records and general/vector/x87 prefix strings | Pass after saved-patch rebuild | `results/asm/indirect-register-patch-unit.log` |
| Shared C indirect call followed by context access | Native matches trusted JIT; ordinary verifier rejects; full memory, caller registers, IRQ and unload pass | `results/asm/indirect-register-kvm-fixed/run/` |
| x87 layouts, extended PHI/goto restoration and ordinary integer carriers | Pass | `results/asm/x87-patch-unit.log` |
| Rejected x87 layouts retain whole-function compiler outcomes | Pass | `results/asm/x87-rejections-unit.log` |
| Native x87 arithmetic, stack effects, typed aliases and extended goto values | Match; full memory, caller stack position, registers, IRQ and unload pass | `results/asm/x87-stack-kvm/run/` |
| Floating-point/vector bit carriers, packed byte lanes, fixed/wide bindings and repeated/equivalent inputs | Pass | `results/asm/vector-operands-alias-unit.log` |
| Shared C scalar bit patterns, vector arithmetic, early clobbers and both goto paths | Match; full memory, saved registers, IRQ and unload pass | `results/asm/vector-operands-complete-kvm/run/` |
| Advanced vector native C acceptance | Accepted; object checks only | `results/asm/vector-operands-native-wide.json` |
| Non-GPR native clobbers, Intel/AT&T bytes, mixed-case GPR effects and empty barrier classification | Pass | `results/asm/non-gpr-clobber-patch-unit.log` |
| Packed native vector arithmetic and full-width memory stores, with source FPU context supplied by the test harness | Match; saved registers, IRQ and unload pass | `results/asm/non-gpr-clobber-patch-kvm/run/` |
| Native named stack/frame registers, assembly relations and full-width self writes | Match; memory, saved registers, IRQ and unload pass | `results/asm/named-register-kvm-corrected/run/` |
| Old backend and coordinated constraints | Actual backend rejection reproduced | `results/asm/before-constraints.log` |
| Old empty-register-alternative input | Actual register-allocation failure reproduced | `results/asm/empty-columns-before.log` |
| Backend records, bindings, masks and goto deltas | Pass | `results/asm/backend-empty-columns-unit.log` |
| Shared C: constraint alternatives, high bytes, full mapped GPR outputs, scratch and flags on goto exits | Matches native; memory, saved registers and IRQ state preserved | `results/asm/codegen-kvm-final/run/` |
| Shared C: alternatives, dynamic jump labels, exception recovery and generic section state | Matches native; unload succeeds | Same shared-C run |
| Normal versus trusted load | Normal verifier rejects native bytes; trusted JIT execution succeeds | Same shared-C run |
| Actual JIT export and automatic object loading | Pass | `results/asm/runtime-export-annotations/run/` |
| Finished exports linked into a module | Matches native; unload succeeds | `results/asm/aot-module-annotations/run/` |
| Native ELF links, unknown allocated sections, bitcode and stripped metadata | Pass | `results/asm/combined-unit.log` |
| Built-in AOT bodies and post-boot JIT execution | Matches native; boot control succeeds | `results/asm/aot-boot-annotations/run/` |
| Malformed relocation control | JIT rejects with its explicit RELA diagnostic | Same boot run, `reject.kernel.gz` |
| Non-allocated annotation regression | Old merger drops `.discard.reachable`; repaired exports retain it through objtool and real KVM AOT loading | `results/asm/nonalloc-before.log`, annotation runs above |
| Shared host failures from the earlier full test | Focused retry passes against current shared sources | `results/asm/shared-host-retry.log` |
| Pinned upstream patch pipeline | Clean configuration and build pass in the existing build directory | `results/asm/fresh-patch-configure.log`, `fresh-patch-build.log` |
| Scalar accumulator constraint | Old backend rejects valid source; fixed bindings and native comparison pass | `results/asm/accumulator-choice-before.log`, `accumulator-unit.log`, `accumulator-kvm-corrected/run/` |
| Assembly rejection outcome and next-function emission | Raw rejection retained, body-error status returned, partial output removed and following function emitted | `results/asm/native-rejection-before.json`, `native-rejection-unit.log` |
| Current producer and complete shared-C comparison | Matches native in KVM | `results/asm/native-rejection-kvm/run/` |
| Current shared libbpf loader | Runtime control and automatic object loading pass | `results/asm/current-libbpf-runtime/run/` |
| Explicit high/low alias regression | Old record uses the wrong low-byte ADD; repaired record preserves the native high-byte ADD | `results/asm/fixed-high-code-comparison.json` |
| High-byte register groups together and high-byte/flag goto exits | Object controls pass; AT&T and Intel bytes agree and both goto exits capture their results | `results/asm/fixed-high-final-unit.log` |
| Shared C: fixed high/low aliases, flag outputs and both goto paths | Matches native in KVM, including complete memory, saved registers and IRQ state | `results/asm/fixed-high-kvm-reuse/run/` |
| Native-valid wide accumulator source | Native Clang accepts it; old BPF producer rejects the multi-register operand | `results/asm/wide-pair-before.json` |
| Width-only diagnostic build versus fixed pair | Diagnostic build reverses word roles for a high-only result; fixed pair reads RDX correctly | `results/asm/wide-pair-word-order.json` |
| Wide output/input bindings and low-only/high-only results | Pass, including existing scalar accumulator choices | `results/asm/wide-pair-patch-unit.log` |
| Shared C: wide multiplication, read/write pair with goto and general wide registers | Matches native in KVM; both words in memory, branch paths, saved registers, IRQ state and retirement pass | `results/asm/wide-pair-patch-kvm/run/` |
| Affected compiler, saved-metadata CLI and no-padding layout controls | Pass against current shared sources | `results/asm/shared-compiler-retry.log`, `frontier-import-retry.log`, `epoch-no-padding-retry.log` |
| Full `make test` | Failed on shared libbpf builds and integration regressions; full retry invoked, no pass claimed | `results/asm/make-test-continue.log`, `make-test-repaired.log` |

The retained predecessor boot failure (`results/asmjit/aot-boot-09/`) exposed
custom NOBITS storage outside the native kernel reservation. The native oracle
faulted there too. Placing unmatched sections inside the native ranges fixes
that failure for both bodies. Setup failures involving an incorrect export
input, bitcode and stripped BTF objects remain in the raw logs and receive no
execution credit. Earlier full runs retained imports of concurrently removed scheduling code
or failed shared host tests. The latter failures pass a focused retry against
current sources. The earlier compiler test log has no complete final result;
the completed full invocation failed. It encountered an unused libbpf helper
after another workstream removed its final caller. That helper has since been
removed in the shared tree; focused compiler retries establish the current
result separately. It also exposed a dangling import and obsolete test during
maintainer-approved preflight retirement (CONFORM-028). The saved-table
readers now live in their existing consumer, with the retired CLI test
removed; its focused CLI test passes. The native layout-package control now
checks that no synthetic padding or reservation globals are added, instead
of invoking the retired reservation CLI. Its focused equivalence tests pass.
A broader host retry still reports shared storage, measurement recovery and
removed-entry interface expectations; it is retained in
`results/asm/shared-host-current-retry.log`. The subsequent no-padding and
current native-callback retries pass (`epoch-no-padding-retry.log` and
`current-callback-retry.log`); storage and measurement recovery failures
remain outside this compiler step. The subsequent own full retry was
interrupted without a final result. Full-suite testing now belongs to the
maintainer under the updated operator policy below.

The initial accumulator pressure control overlapped the operand register with
a clobber and produced an unusable native result. The corrected shared C
control uses non-overlapping constraints. Object tests still exercise each
permitted register. Only the corrected KVM run receives comparison credit.

The first combined high-byte/flag/goto C control was also unusable as a native
oracle: native Clang left the flag result unset on the taken edge. The compiled
fragment captured it, producing a memory difference in
`results/asm/fixed-high-kvm/`. Native disassembly is retained in
`fixed-high-native-disasm.log`. The corrected C control separates flag outputs
and high-byte goto outputs; it passes the complete native comparison. The LLVM
object control still exercises their combined capture on both exits. An earlier
native control also hit Clang's high-byte/REX encoding error, retained in
`fixed-high-fixture-native.log`; it supplies no execution evidence.

## Limits

The jump-table follow-up is an AOT linker integration check using already
exported JIT objects. Its executed source family is the existing C6 fixture;
it does not rerun the complete dispatcher or claim full-image boot parity.
IMAGE's linked primary PoC owns the dispatcher result. The same prepared
module-build warning and shared-header/snapshot limits recorded below apply.

The symbol-binding integration's executed controls are the existing shared
C/LLVM source cases. Tagged compiler aliases and their addends are inspected
in emitted ELF objects; this integration does not execute the original failing
interrupt path. IMAGE's focused control establishes that input's JIT emission
and export, as stated in its linked PoC. Neither control establishes a complete
configured-image boot. The prepared module build warns that aggregate
`Module.symvers` is missing; the existing runner supplies retained
`vmlinux.symvers` explicitly, and the actual KVM module loads and retirement
succeed. No modpost bypass flag was added.

Compiler BTF loading retains the frame contract. The aligned-local metadata
unit checks the emitted contract; the aligned-frame KVM row additionally
exercises its address bindings and captures. The control uses a source local
with explicit alignment. It does not establish arbitrary frame-layout parity
or private-stack configurations. Current source AOT execution is recorded
separately above, including aligned locals and the explicit alignment flag. The
explicit-alignment result uses the native frame contract; it does not grant
permission to omit that contract. The initial LLVM fixture lacked a retained
debug argument name and failed BTF loading before reaching the JIT; that setup
failure is preserved separately. The old and rebuilt guests also differ by
shared kernel work, so this is a focused mechanism control, not a controlled
whole-image gain comparison. New observations use [stack-results.csv](stack-results.csv)
through the existing runner's CSV argument. The JIT still rejects legacy records whose embedded bytes
assume a local-frame register that it must remap. Whole-image acceptance
remains MEASURE work.

The current source AOT run is a loaded-module control, not a new whole-kernel
boot or image-coverage result. Its extract is [aot-results.csv](aot-results.csv).
The exporter consolidation has no admission or execution-semantics gain; its
wire-format run extracts use the existing
[consumer CSV](../../asmjit/c6/runs.csv). The current source negative-load run
uses `aot-results.csv`.
Anonymous side sections are retired as a whole only when their reference
closure establishes that they are dead. Otherwise their bytes remain and a
live reference into a displaced body still causes an actual link failure.
The rule does not infer hidden assembly targets or grant memory capabilities.

The matching-context repair is a test-controller change, not a new compiler
admission or whole-image gain. Linux's existing FPU helpers initialize x87 and
MXCSR for these controls; this does not claim to initialize every SIMD payload
register or test arbitrary FPU-control changes. The failed sequential-context
run and its disproved cleanup assertion remain raw evidence. New observations
are in [register-results.csv](register-results.csv), using the runner's existing
CSV argument; the previous operand CSV remains below its file-size rule.

The indirect-call execution control uses an integer native leaf with declared
caller clobbers. It does not establish arbitrary callee ABIs or stack
realignment. The current source AOT run additionally
executes this same declared-leaf control. Its first native-module
build failed because the kernel's `noinline` macro expanded inside an attribute;
using the existing double-underscore attribute spelling fixes the test source
(`results/asm/indirect-register-kvm.log`). That build ran no guest. The corrected
run above is the execution evidence. The saved compiler patch is rebuilt in
`results/asm/indirect-register-patch-{configure,build}.log`.
The operand-kind follow-up rebuild is recorded in
`results/asm/kind-modifiers-patch-{configure,build}.log`. Register strings and
constant spelling are object checks; the executed control is integer arithmetic.
These rules do not add a floating-point function ABI or new symbol binding.
The `V` execution control tests the register-name semantics through a local
assembler conditional; it is not a Linux thunk-binding claim. The same source
now also executes through AOT. AX/R8 names across operand widths and dialects
receive object checks.
The negative KVM run is a real observed miscompile, not an admission failure.
The corrected compiler build is in `results/asm/full-register-name-build.log`.

The x87 controls use finite inputs under the initialized, masked test context;
arbitrary rounding modes, unmasked traps and mixed x87/MMX contexts are not
proved. Native probes reject a generic stack output, a hole in fixed inputs
and an incompatible integer tie (`x87-native-probes.json`); no gain is claimed
for them. The old route rejected a stack operand (`x87-before.json`) and its
direct extended integer carrier crashed LLVM (`x87-f80-carrier-before.json`).
Padded transport avoids that unsupported coercion. The first native module
build failed because kernel flags disabled long-double support, and an
attempted positive return-ABI spelling was unsupported. Neither attempt ran a
guest. The corrected native flag, context and final caller-state comparison
pass. The saved patch rebuild and unit evidence are in
`x87-patch-{configure,build,unit}.log`; raw execution is `x87-stack-kvm/run/`.

The old backend rejects a native-accepted XMM clobber; the retained empty
clobber probe emits ordinary BPF without a native record
(`non-gpr-clobber-before.json`). Native C vector/MMX and contiguous x87 clobber
groups are accepted with the kernel's disabled-floating-point compiler flags
(`non-gpr-clobber-native-groups.json`). Earlier probes containing segment
clobbers, a non-contiguous x87 group or the C spelling `st(0)` fail in native
Clang and receive no gain or execution credit. The first parser integration
also mistook MC's implicit end-of-statement token for trailing input; the
corrected parser consumes it before testing for the end of the register name.
Its failed unit and diagnostic logs remain under `non-gpr-clobber-unit.log`
and `non-gpr-clobber-debug.log`. The saved patch rebuild, focused object checks
and final real KVM comparison pass.

These are bounded fixture comparisons against native C, not a proof of arbitrary
assembly, concurrent ordering, whole-function closures or whole-image coverage.
The program bodies are trusted eBPF. MEASURE alone measures the configured image;
this report makes no coverage claim.

Floating-point and vector asm values are carried as bits, without ordinary
floating-point arithmetic lowering or a new floating-point function-entry ABI.
Scalable vectors and remaining register-allocation cases remain backend limits.
LLVM may still fail to allocate a carrier group; this is an actual backend
decision. The first vector-word trial exposed the difference between lane
expansion and packed words (`vector-operands-unit.log`); the target split/join
rule fixes it for every lane width. The saved patch rebuild and subsequent
equivalent-input incremental rebuild pass. Raw build logs are
`vector-operands-final-build.log` and `vector-operands-alias-build.log`.
Only baseline SSE executes in the operand controls; advanced vector and MMX
forms receive object checks, not instruction-execution credit. Arbitrary FPU
rounding/exception behavior and mixed x87/MMX contexts are not tested. The
source's FPU context discipline remains required, as in native
Linux; the compiler adds no context helper. LLVM decides whether it
can assign a register group; the native accumulator pair has its architectural
RAX/RDX shape. The focused wide controls use native-accepted 128-bit integers.
A larger `_BitInt(256)` C probe was rejected by native Clang itself and receives
no backend gain or execution credit (`wide-generic-256-native.json`). The driver
compares the raw-tracepoint return value and the complete input object; storing
both wide result words in that object checks them without return truncation.
This is not execution evidence for every wide global-function calling convention.
The JIT can reject unsupported relocations,
frame contracts or architectures. Runtime section allocation currently needs
`CONFIG_MODULES`; align-stack statements need a native frame contract. Such
failures are actual compiler/JIT decisions and retain the whole function.
No instruction-pattern screen, per-site helper, interpreter, separate code
cache or call-path check is introduced.

## Conclusion

Both native-sequence comparison consumers now use the existing production
AOT exporter. Focused units, real native/JIT export, linked AOT execution and
the rejection-only control pass after removing the duplicate implementation.

The current shared source controls now also pass real native/AOT KVM
comparisons after normal native-object replacement and Kbuild validation.
The generic side-code retirement rule clears the observed orphan-fixup link
failure while retaining the live-reference protections. This adds focused
source AOT evidence; configured-image acceptance remains with MEASURE.

The generic producer, JIT and AOT route execute the focused inline-assembly
controls, including built-in boot execution and runtime patching. Compiler commits `9b02ccc74d`, `11802b0fb6` and `644205f471` are on local
main. Kernel lifecycle/rejection companion `a99cb0d7e57b` is published and is
an ancestor of the current parent gitlink.
Additional compiler rule `1ece8a2b12` carries scalar accumulator constraints;
`b8f9acb0a3` repairs the assembly-rejection outcome. Integration commits
`4f533ca2b4` and `8664eea9a4` repair the approved preflight/padding retirement
controls without adding a runtime path.
The storage-fault recovery rebuilt the producer from its intact pinned cache;
that shared-C native/JIT run passes in `results/asm/backend-outcomes-kvm/`.
The subsequent fixed high-byte alias rule passes focused object controls and
the complete corrected comparison in `results/asm/fixed-high-kvm-reuse/`.
Wide integer bindings and ordered accumulator pairs pass focused object controls
and the rebuilt-patch native comparison in `results/asm/wide-pair-patch-kvm/`.
Native non-GPR clobbers pass the saved patch rebuild and object controls plus
the real vector/memory comparison in `results/asm/non-gpr-clobber-patch-kvm/`.
Scalar/vector operand carriers pass focused unit checks and the native
comparison in `results/asm/vector-operands-complete-kvm/`. The new observations
are in [operand-results.csv](operand-results.csv), using the existing runner's
CSV option; the earlier [results.csv](results.csv) stays below its file-size
rule. Superseded compiler-source and old memory-control build outputs under
this workstream's input directory were removed; cited raw results remain intact.
The [backend-outcome PoC](../../../archive/experiments/p-compiler/c5-backend-outcomes/analysis.md) also records the
repaired ordinary rejection of unsupported custom operations.

The maintainer owns full repository verification under the maintainer's updated
October 30 policy: workstreams run focused unit and KVM controls, commit and push;
the maintainer runs the full suite centrally each hour and routes regressions.
The first completed shared run
after recovery fails on stale integration fixtures and an independent storage
expectation. Focused fixture repairs pass. The own full retry was interrupted
without a final receipt, and no further workstream full-suite run follows. GitHub
pushes work again and the earlier root and kernel commits are published. Pull
still cannot rebase across the shared dirty checkout; current publication logs
are `results/asm/backend-outcomes-{pull,push,kernel-push}.log`. The earlier
credential failures remain in the historical raw logs.

The x87 milestone passes rebuilt-patch unit controls and the final native KVM
comparison in `results/asm/x87-stack-kvm/`, using the same build and prepared
guest. No whole-image gain or general floating-point ABI is claimed.
The indirect-register modifier milestone also passes focused object controls
and the shared native KVM comparison in `results/asm/indirect-register-kvm-fixed/`.
Operand-kind modifier fallbacks also pass rebuilt-patch unit checks and the
shared native KVM comparison in `results/asm/kind-modifiers-kvm/`.
The `V` width rule repairs the observed native/JIT mismatch and passes focused
unit and KVM controls in `results/asm/full-register-name-kvm/`.
Independent initialized x87/MXCSR contexts also retain native/JIT parity for
input-only asm goto in `results/asm/x87-matching-context-kvm/`. The previous
shared-context mismatch required a test repair, with no compiler/JIT change.
Loading the actual compiler BTF also passes focused unit and KVM controls in
`results/asm/compiler-btf-kvm/`.
Aligned local-frame emission now also passes the saved-patch unit controls and
the native comparison in `results/asm/aligned-frame-goto-kvm/`.
Explicit `alignstack` statements now also match native with the existing frame
contract in `results/asm/alignstack-contract-kvm/`; omitting the contract still
reaches the intended JIT rejection.

The October 31 central run exposed a regression in the native-context unit
fixture: the real cold checker now includes `linux/bpf_native_abi.h`, but the
fixture supplied neither that header nor the fields its predicate reads.
Can this fixture exercise the current checker and both entry forms while
retaining the trusted-only restriction? The fixture now includes the real ABI
header through a temporary include link, supplies its existing kernel type
stubs, and exercises both the legacy subprogram and direct `func_info[0]`
entry. Native assembly still fails the pure-binding and untrusted checks.
No production compiler, checker or kernel behavior changes.

| Control | Result | Raw evidence |
|---|---|---|
| Central native-context fixture before repair | Compile failure: native ABI header missing | `/workspaces/.agent-state/full-test/20261031T0538Z.log` |
| Object format and real cold-checker fixture after repair | Pass, including direct trusted entry and untrusted/pure rejection | `results/asm/native-entry-context-fixture-unit.log` |
| Existing KVM native-sequence differential control | Native effects match trusted JIT; object loading, module execution and unload succeed | `results/asm/native-entry-context-fixture-kvm/` |

The KVM run reuses the retained #10 control guest (Linux 7.1.8+, October 30
14:56:54 UTC), native fixture module and loader. The existing modified LLVM
18.1.3 backend emits its assembly inputs. This is the legacy trusted sequence
execution control; the newly exercised direct-entry cold checker is a host
unit and is not promoted to a new direct-entry KVM proof. These prepared inputs
are not a clean source snapshot. The repair restores the central fixture's
real-header dependency and preserves its trust checks; it makes no coverage
or whole-image claim. Commands are in `config.json`, with verdicts in
`driver-results.csv`.

The subsequent central triage retained its old missing-header verdict after
`cb6282ff93`. A focused current-tree rerun of
`test_native_entry_context_keeps_trust_and_helper_restrictions` passes; raw
`results/asm/native-entry-context-triage-recheck.log`. This resolves that
fixture's stale triage status without repeating or claiming a full-suite pass.

SECTION's completed matching full-configuration integration now supplies the
previously pending full-link/boot evidence (`411677a596`). This is its existing
run, not a COMPILER rerun or coverage measurement. The retained configured
source snapshot has no Git identity; Clang/LLD and the modified upstream BPF
target are LLVM18.1.3. Native #280 supplies the object, optimized LLVM and
unchanged export guest together; AOT #281 uses the normal Kbuild, objtool,
modpost and BTF sequence. Paired real KVM boots use host CPUs, four virtual
CPUs and 2048 MiB. The authoritative
[SECTION report](../../aot/section/analysis.md) owns setup and execution claims.

| Supplied integration control | Result | Raw evidence |
|---|---|---|
| Matching configured source and assembly JIT exports | Complete without transport failure | `results/section/matched-source-export`, `matched-assembly-export` |
| Full configured AOT link | Pass; no new modpost section mismatch | `results/section/full-link-matched.log` |
| Native #280 versus AOT #281 boot and BusyBox pipe/sort | Matching stdout, empty stderr and successful statuses | `results/section/full-boot-matched/comparison.csv` |

This supersedes the earlier matching-source pool/section link stops retained
in the handoff. It establishes the exercised integration path. It does not
prove every kernel path or whole-kernel equivalence. Actual verifier verdicts
remain verified/trusted; original register-entry conventions rejected by the
upstream JIT remain whole native functions. Both links' CLD/UACCESS objtool
advisories are retained in the primary report. No new coverage total, full
central-suite pass or minimal-rung comparison is inferred.
