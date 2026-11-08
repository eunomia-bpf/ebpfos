# LLVM callx was not stock-verifier input

LLVM can emit BPF indirect-call instructions for kernel function pointers, but the configured stock verifier rejects that opcode. Code generation success therefore does not establish admission.

## October 27: field-typed callx

The operator's [new call rule](../../docs/design/compilation.md#indirect-calls-stay-indirect-calls-supplement-2026-10-27) supersedes target dispatch for option C. LLVM 18 already emits opcode 0x8d; support also needs the kernel opcode whitelist, preservation of the field's BTF prototype, verifier argument/result handling, liveness and the x86 JIT. The [P paired experiment](../experiments/compiler/p-callx-20261027/analysis.md) retains the initial whitelist refusal and every guest's raw result. A completed guest transport does not establish a passing load or execution: inspect the probe exit status and verifier output. The older dispatch records below describe the stock target and retain their original scope.

## What happened

The [October 13 late loop-inlining repair/CSV](../archive/experiments/sc-static-calls/OPEN-LOOP-REGRESSION-20261013.md)
reproduces WK `140427`'s new `msr_init` compilation loss. Constant-count
inlining runs after image call-target discovery and imports the open callback
from `perf_msr_probe`. Retaining helpers with unresolved indirect calls keeps
the canonical caller byte-identical; a matched stock scalar-helper read remains
eligible. The helper's closure obligation remains. Host controls pass; WK
admission and execution remain pending.

[9cb775e1](https://github.com/eunomia-bpf/ebpfos/commit/9cb775e1) records opcode `0x8d` (`callx`) and the stock unknown-opcode failure. [3ef891ec](https://github.com/eunomia-bpf/ebpfos/commit/3ef891ec) on 2026-10-07 specifies dispatch over traced field targets. The [function-pointer idiom](../history/idioms/function-pointer-calls.md) and [SC indirect archive](../history/2026-10-10-sc-static-calls-rounds.md) record stores, initializer and registration analysis, including unresolved flows.

The [2026-10-03 I dispatch record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), Steps 1–3, predates the later SC diagnosis: twelve canonical first failures were already `callx`. Dispatch removed them, but Step 1 admitted none of those twelve; later target ABI packing exposed another ordering defect, repaired by dispatching before packing. The 999-root sets included 60,770 candidate edges and a maximum 1,368-member open signature. These were static candidates, not executed or proven reachable targets. Raw: `results/i-indirect-20261003/step{1,2,3}/`; native candidate routes were subsequently retired. This preserves the early verifier fact without treating broad prototype matching as today's field-target closure.

On October 4, [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader) retried seventy roots and emitted 64 after symbol-inventory repair. Every emitted retry had zero `callx` and undefined static-call trampoline imports, but only `special_mapping_close` admitted. Its `struct.vm_special_mapping:4` slot had zero candidates, and optimization removed its source indirect call. The 101-site inventory spans 67 owners and 27,219 candidate edges, including failed compilations; it does not count executed targets. The frozen 867-object comparison admits 186 then 187, with that one gain and no losses. Earlier arena changes account for twelve other admissions and are separate. Raw: `results/i-loader-20261004/dispatch-retry/`, `integrated-{control,dispatch}-guest/`; [recovered loader analysis](https://github.com/eunomia-bpf/ebpfos/blob/fe6cc1d5a9aa1dbb7bb0db82513355e269b6034f/docs/history/data/i-loader-20261004.tar.gz.md), [all site counts](../history/data/i-loader-20261004.tar.gz.candidates-001.csv) and [saved outcomes](../history/data/i-loader-20261004.tar.gz.outcomes-001.csv).

## Root cause

The [finite-selector recurrence/CSV](../archive/experiments/sc-static-calls/LITERAL-SELECTORS-20261013.md)
finds the same eight sorting helper edges after the native image recovers the
helper prototype. Restricting partial evaluation to missing prototypes leaves
these literal inputs unresolved. Prove every actual selector variant has no
reachable indirect call before inlining; an exhaustive switch also needs its
default removed. Unknown, poison, freeze, default-call and reachable NULL-call
inputs refuse. Both real variants compile; KVM stops before either body at an
unsized argument, so neither an admission nor execution gain follows.

The [private-helper continuation](../archive/experiments/sc-static-calls/PRIVATE-CALLBACK-HELPERS-20261010.md)
finds an IR helper with no recoverable BTF prototype below two already
specialized sorting callers. Inlining exposes eight unreachable callback
calls: switch selectors come only from literal 0/1/2, but an arm for 3 remains.
LLVM folding keeps nonzero integer-to-pointer constants as cast expressions;
discarding those intermediate expressions loses the finite source domain.
Retaining them through the outer cast and updating successor PHIs permits
ordinary switch simplification. The final six-body C++ check removes that
helper dependency and all indirect calls from both specializations, while
open interfaces stay indirect. Ten helper controls and eight switch controls
include opaque writes, missing source types, poison, freezes, cycles and
shared successor PHIs. Raw `results/sc-private-callback-helper-20261010.tar.gz`
also retains the failed counter-scope control, harness compile failures and
the interrupted declaration-printing diagnostic. These are compiler checks;
WK admission and KVM differential results remain pending.

The [2026-10-11 scope repair](../archive/experiments/sc-static-calls/PRIVATE-INLINE-SCOPE-20261011.md)
checks 29 completed-WK compilation losses. Restricting missing-prototype
helper inlining to complete actual callback inputs preserves open helper
edges in eleven caller graphs; seven avoid newly exposed indirect calls.
Eighteen still take the record route. SC source is identical across the two
WK revisions, so this bounded comparison does not attribute their combined
compiler delta or establish admission recovery. Thirty compiler controls
pass; WK and KVM differential acceptance remain pending. Inlining moves a
callee's obligations into its caller; a matching callback type alone cannot
justify that expansion for an open interface.

The [record/assembly boundary repair](../archive/experiments/sc-static-calls/RECORD-ASSEMBLY-20261011.md)
checks the nine WK CPU/context compilation losses, including the sole frozen
CORE loss, `kthread_flush_work` (9,301 blocked compiled closures). Refusing
both inlining routes when a helper contains assembly retains every real
helper edge and removes 47 helper-introduced assembly sites from those caller
graphs. Callback record identity does not justify importing unrelated machine
effects. Source assembly and callee obligations remain; compilation recovery,
WK admission and KVM differential acceptance are pending.

The [record-input repair](../archive/experiments/sc-static-calls/RECORD-INPUTS-20261011.md)
retains `__sort_r` in open sorting wrappers. In the scoped full specialization
comparison, each wrapper avoids twelve imported indirect calls while the
known `groups_sort`/`sort_extable` source inputs retain their actual targets.
A BTF-compatible formal stored into a callback record is still an open value;
substitute a known actual first, then reconsider ordinary helper inlining.
The first mutation control expected the old imported writer and failed; the
corrected control checks the retained helper edge and its actual writer.
The seven other selected failure graphs are unchanged. This repairs caller
scope, not the helper's unresolved set; WK and KVM acceptance remain pending.

The [local-record continuation](../archive/experiments/sc-static-calls/LOCAL-CALLBACK-RECORDS-20261010.md)
found closed callback values hidden behind private helpers receiving a stack
record. Inlining alone left eight indirect calls in `sort_extable`; forwarding
the initial stores before scalar promotion and constant control folding removes
them. The final eight-function query also removes sorting-helper dependencies
from `static_call_init`, `groups_sort` and `sort_main_extable`, retaining ordinary
direct calls to the supplied callbacks. BTF slot/prototype checks precede that
optimization. Seven compiler controls retain nominal mismatches, open inputs,
operand bundles, field-write contracts and an actual writing callee. Raw
`results/sc-local-callback-forwarding-20261010.tar.gz` retains intermediate and
final diagnostics. This is host LLVM evidence; WK admission and KVM execution
are pending, and the original public helper interfaces remain open.

The backend ISA output and verifier-supported instruction set differed. Inference: type compatibility alone was insufficient to establish a closed callable target set.

## Options and trade-offs

Keeping callx is low effort but cannot be admitted on this stock target. A blanket type-based dispatch preserves possible targets conservatively but increases code size and dependencies. Field/value-flow analysis plus direct-call dispatch costs analysis effort and fits P3/P5; one-member sets are cheap, larger sets need measured dispatch cost. Unknown flows remain unadmitted rather than acquiring trusted native targets.

Removing the unsupported opcode establishes an instruction-set repair; counting possible targets or loading an empty-slot entry would cheaply overstate closure and source execution. Preserving actual pointer values, updates and closed field-target bodies costs compiler analysis and potentially more verified code. That is today's [function-pointer compilation obligation](../../docs/design.md). The separate six-case fixture measures bounded compiled callbacks and a counted native call on its own image, with no dispatch-performance measurement or composed BusyBox execution; it cannot supply the source call removed from the admitted retry. [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader), [recovered loader analysis](https://github.com/eunomia-bpf/ebpfos/blob/fe6cc1d5a9aa1dbb7bb0db82513355e269b6034f/docs/history/data/i-loader-20261004.tar.gz.md).

For the 2026-10-10 private-helper recurrence, inlining the actual body retains
Linux's source guards and effects without inventing a missing BTF prototype.
It costs more compiler work and can increase code size before cleanup; leaving
the helper separate preserves that boundary but leaves its unresolved call
dependency. Removing a switch case is justified only by a complete finite
source value flow, including cast expressions and successor PHIs. Guessing
from observed inputs or treating poison/frozen/cyclic values as that closed
flow could erase executable source behavior. Open inputs remain indirect.
These are inferred alternatives; the host controls measure neither dispatch
cost nor stock admission. This ordinary C++ optimization fits
[Design Compilation and closed target sets](../../docs/design.md#architecture).
[Source change and controls](https://github.com/eunomia-bpf/ebpfos/commit/7fee1ec14fa14c795713f9dde415aa5e6a3e330d).

## Decision and rule location

[Design Calls through function pointers](../../docs/design.md) requires closed sets and verified BTF-compatible targets; the stock verifier is unchanged.

## Notice it early

Disassemble emitted calls and check `0x8d` before loading. Trace all stores and registrations, not just initializer addresses.

After inlining, inspect the actual remaining indirect calls and their selector
flow, then verify the changed CFG with shared successor PHIs. Check each
protected caller's retained dependency rather than a module-wide inlining
counter: the first new control used that counter for a local refusal and had
to be corrected. Retain unknown inputs, poison, freeze and recursive PHIs as
negative cases. The [private-helper report and CSV](../archive/experiments/sc-static-calls/PRIVATE-CALLBACK-HELPERS-20261010.md)
preserve the failed control and successful host checks; KVM/WK remain pending.

## Related lessons

[callable storage derived pointers](callable-storage-derived-pointers.md), [static call bindings](static-call-bindings.md), [barrier dependency closure](barrier-dependency-closure.md), [native imports](native-imports.md).

### Fixed memory effects after instruction lowering

[Scoped core checks](../archive/experiments/sc-static-calls/LOWERED-FOOTPRINTS-20261011.md)
retain four scalar atomic writes in three scheduling/locking functions after the existing
instruction lifter emits KOperations. Treating their proof-call bytes as x86
assembly lost the decoded fixed footprint and introduced false unknown
callback writers. The call-target analysis now consumes the existing memory
metadata and rechecks its actual span; callback overlaps, missing footprints
and unknown storage remain unresolved. This does not close APIC/clock or
establish admission. WK prepares image bindings before inline lowering, so
these late-stage scoped corrections do not predict a whole-image gain.

The first direct control exposed a reporting-cache crash: the new summary
returned before filling the x86 MC cache, while reporting still used
`map::at`. Reporting now keeps that cache path only for actual MC summaries.
The same controls retain function-address bits in erased scalar storage; a
scalar footprint cannot turn them into ordinary data. Evidence and the first
failed controls are in `results/sc-lowered-footprints-20261011.tar.gz`; the
adjacent CSV records the paired summaries and final control verdicts.

The [October 13 WK recurrence/CSV](../history/wk-runs/wk-bindings-recovery-20261013.md)
reproduces the same missing optional MC summary during whole-image discovery.
The restored prior lookup aborts; the guarded lookup passes two host cases
while retaining the real callee's unknown pointer writer and leaving IR
unchanged. Proven source effects can bypass the decoder; reporting must not
assume they populate its cache. This adds no operation, authority or budget;
the containing whole-image run's verdicts remain pending.

That same readback subsequently records the complete `084455Z` bindings
command returning 0, including LLVM verification, before function-unit
extraction. This clears the observed host preparation abort; it is not an
own-body admission or closure result.

The [read-only snapshot repair](../archive/experiments/sc-static-calls/FRAME-EFFECTS-20261011.md)
applies earlier in WK preparation: frame/return-address lowering runs before
image call discovery. Saved WK reports contain 704 such false writer sites
in 419 functions, including 225 CORE members. The scoped twelve-body pair
keeps sixteen snapshot instructions and their clobbers, while removing their
false callback writes. These operations still return raw bits and grant no
memory capability. Other effects keep APIC/clock open; admission and KVM
differential acceptance remain pending. The first metadata lookup failure is
retained in the existing [metadata-kind lesson](binding-lookup-interned-metadata-kind.md).

### A per-CPU selector is an immediate helper, 2026-10-11

The [scheduler source pair](../archive/experiments/sc-static-calls/CPU-SELECTION-20261011.md)
finds three newly lowered `this_cpu_ptr` calls classified as callback calls
and unknown writers. The call-target analysis and WK inventory now share the
producer's exact helper/symbol recognition. Source BTF VAR membership and
physical layout recover the original object; the producer's descriptor-image
IDs cannot be used to index canonical source BTF. Callback stores through that
object remain producers, while mismatched layouts give no source type. The
producer exposes the template as a declaration: missing callback initializer
values must remain unknown source records. They keep the whole field set open
without contaminating the summaries of separately initialized objects. The
actual helper and its stock pointer checks remain. Thirteen added compiler
controls pass; other writers keep APIC/clock open, and WK/KVM acceptance is
pending. Raw: `results/sc-percpu-selection-20261011.tar.gz`.
The first control added an initializer to an existing nominal callback type;
its existing target-set assertion correctly detected the additional stored
function. A separate nominal control type preserves those earlier inputs and
their assertions. The failed suite and both fixture versions are retained.

The [GS-domain continuation](../archive/experiments/sc-static-calls/CPU-DOMAINS-20261011.md)
finds that exposure also removed the section marker used by decoded GS effects.
`queued_spin_lock_slowpath`'s four-byte `qnodes` update became an unknown
callback writer. Recovering the retained source template through canonical
BTF and full layout checks removes that false writer; the three scoped CORE
bodies keep their instruction/call counts. Callback overlaps, erased code,
missing source values and overruns retain their effects. Other writers keep
APIC/clock open; no admission or execution gain is inferred. Paired JSON and
compiler controls: `results/sc-cpu-domains-20261011.tar.gz`, adjacent CSV.

### Reachable NULL calls are not absent source paths, 2026-10-11

The [absent-callback rule and CSV](../archive/experiments/sc-static-calls/ABSENT-CALLBACKS-20261011.md)
partially evaluate the actual scheduler helper at its literal NULL input.
LLVM's `removeUnreachableBlocks` also folds a reachable NULL function call
to undefined behavior and unreachable: the first unguarded control was
incorrectly accepted. Before that cleanup, require constant source guards to
make every indirect call block unreachable. The final twelve controls include
that refusal, open inputs, another callback, writers and incomplete MC decoding;
both compiler suites pass. The two selected Linux bodies retain the original
public helper and remove one caller dependency without inventing its missing
BTF prototype. The caller emits 118 BPF instructions with no CALLX; WK
admission and separate KVM differential remain pending. Raw
`results/sc-absent-callbacks-20261011.tar.gz` retains the initial failing control
and final checks. Inspect source reachability before UB-oriented cleanup when
claiming a callback path disappeared through constant specialization.

The [constant-callback continuation and CSV](../archive/experiments/sc-static-calls/CONSTANT-CALLBACK-SCREEN-20261011.md)
encounters a PHI of the literal callback and NULL. It requires the source's
explicit dominating non-NULL edge before binding the call, rather than relying
on the undefined behavior of calling NULL. Eighteen controls retain unguarded
and wrong-pointer refusals. The first harness used BTF without the target;
its prototype check refused it, and the corrected replay passes. Both actual
caller arms still fail GS INC/DEC storage lowering, so the candidate is withheld.
Raw `results/sc-constant-callback-screen-20261011.tar.gz` preserves both source
pairs, unchanged public helper, failing harness and corrected controls.

### Exact scalar destinations do not require a closed writer set, 2026-10-11

The [scalar callback analysis/CSV](../archive/experiments/sc-static-calls/SCALAR-CALLBACKS-20261011.md)
retains four core stores previously reported as writes to every callback field.
An exact complete global slot identifies the destination even when its address
escapes. Keep that global's known typed producers and atomic writer functions,
but retain its unresolved writers; positive targets alone cannot close it.
Partial writes and overruns remain wider effects. Paired JSON and publication
controls are in `results/sc-scalar-callbacks-20261011.tar.gz`; no KVM gain.

### Pointer freezes retain the same source obligations as address bits

The [pointer-freeze repair and CSV](../archive/experiments/sc-static-calls/POINTER-FREEZES-20261011.md)
reproduce a false closed set in the previous compiler: its integer-freeze
check unconditionally followed pointer operands. LLVM permits an undefined
or poison pointer to freeze to a value outside those recorded producers.
The generic C++ repair retains uncertainty in callable, key and object flows,
native field identity and data-span effects. Defined operands and constant
actuals still retain finite alternatives. Older positive controls needed an
explicit defined-input contract; a loaded CPU pointer without one remains
open. The first data control accidentally selected callback storage and was
corrected before acceptance. Six scoped leading Linux bodies have no freezes,
so this safety repair predicts no gain there and supplies no KVM result.
Raw `results/sc-pointer-freeze-20261011.tar.gz` retains failures, frozen sources
and corrected compiler checks; WK alone owns full-run acceptance.


## Definite immutable receivers, 2026-10-13

[The immutable-callback check/CSVs](../archive/experiments/sc-static-calls/IMMUTABLE-CALLBACKS-20261013.md)
finds an actual immutable getter's target replaced by the broader nominal
field union. A complete constant object's exact initializer can supply its
value independently of other objects' unresolved writers, but the original
BTF storage prototype still constrains that target. Actual argument frames
can establish the receiver; discovery-only object partitions cannot. Eleven
host controls preserve those distinctions, including the incompatible target
refusal. Separate native/eBPF KVM matches all 9,216 observations in each arm;
canonical stock verification changes from 509 to 503 instructions. This
proves the shared control, not original hub admission or public input closure.

The frontend initially resolved the getter's callback before the product
pass: `noinline` and `optnone` on that getter did not stop the caller's
constant-return propagation. The control now captures frontend IR and uses
ordinary function cleanup before both compiler arms, so its retained source
call is genuinely indirect. Source/native behavior and loops are unchanged.
Raw frontend IR, both actual call forms and KVM logs remain under
`results/sc-immutable-callbacks-20261013/`.

## Source-effect paths can bypass the assembly cache, 2026-10-13

The [cache regression/CSV](../archive/experiments/sc-static-calls/EFFECT-CACHE-20261013.md)
reproduces `std::out_of_range` when a source effect answers a call without MC
decoding and reporting uses `assemblyEffects.at`. Reporting now counts only
entries actually decoded. Five boundaries retain body stores, missing-body
uncertainty and ordinary decoded writes; all 93 callback controls pass.
The first test incorrectly assumed a protected function operand had no cache:
constructor code-value discovery already decodes it. That failed assertion
and the corrected opaque-token control remain in
`results/sc-effect-cache-20261013/`. WK's same-class abort remains unisolated
until a containing full run; no admission or KVM execution is inferred.

## Matched helper calls still counted as indirect, 2026-10-13

The [helper graph repair/CSV](../archive/experiments/sc-static-calls/HELPER-GRAPH-20261013.md)
finds disagreement after a compiler-proved stock CPU helper substitution:
discovery, both extraction inventories and M2 counted the immediate helper
as an open source callback. The common contract reader requires the actual
helper number, scalar ABI, readonly call and producer marker. All three graphs
now report zero indirect sites for the matched control and one for each of
eight refusals. Discovery preserves their complete printed IR; 102 host
controls and 54 paired graph checks pass. The earlier fixture runner guessed
a shared-library suffix for an executable and failed before testing; its raw
setup receipt remains in `results/sc-helper-graph-20261013/`. No new KVM or
original admission follows from these host results.

The [three-loss readback/CSV](../archive/experiments/sc-static-calls/HELPER-GRAPH-REGRESSIONS-20261013.md)
identifies that same misclassification in two real functions in WK `084455`:
it opens all three SC-owned lost callers' otherwise closed source graphs and
forces standalone loads with unresolved externs. On identical extracted inputs,
the frozen old/current readers count one/zero indirect calls; their callee,
native-call and assembly columns agree. The queued repair is already present
in `140427` preparation. IRQ affinity's source graph closes; the two APIC
callers instead reach the still-open delay binding. All three emit, but their
admission recovery remains pending. Do not assign rejected callee verdicts as
the cause when those same callees already rejected before the caller loss.


## Exact duplicate source read domains, 2026-10-14

[The complete BusyBox group/CSV](../archive/experiments/sc-static-calls/DUPLICATE-READ-DOMAINS-20261014.md)
finds seven callback reads in six of eleven functions losing their fields:
canonical BTF contains exact duplicate file, inode and task_struct graphs.
Source recovery already retained all alternatives for effects and producer
indexing already unions exact graphs, but read-domain discovery discarded them.
Retain every equivalent field domain after checking complete graph identity
and declaration dominance; selecting one nominal record would lose writers.
The paired query preserves nominal object/type queries and the existing
object-type suite plus eleven new controls pass, including graph drift,
shifted/additional views, dominance and an unknown freeze. This is source-field
recovery, with zero closed-set/admission or execution credit before WK.
Raw: `results/sc-duplicate-field-reads-20261014/evidence.tar.gz`. The initial
control invocation used the static-call fixture instead of the existing
indirect-call fixture and returned 2; the corrected invocation and both
receipts are retained. Scalar provider/source screens with zero applicable
bodies and unsafe wrapper refinements were withheld, rather than shipping
unapplied rules.

## Read declarations belong to incoming PHI edges, 2026-10-14

The [complete current indirect-root check/CSV](../archive/experiments/sc-static-calls/PHI-READ-CONTEXTS-20261014.md)
finds `kobj_lookup`'s `probe.lock` field lost because its incoming source
record declarations do not dominate the later call. A PHI uses each value on
its predecessor edge. Query declarations there, keep every complete matching
BTF producer graph, and retain ordinary source declarations when they supply
no nominal SSA pointee. This changes read analysis, never pointer or write
authority. Ten controls preserve branch scope and refuse unknown, late,
shifted, conflicting and frozen inputs; the baseline fails the new PHI case.
The full existing suite passes. Across 122 roots/186 calls one field recovers,
none disappear, and nominal queries stay identical. Other writers remain;
no closed target set, admission or execution follows. Raw:
`results/sc-phi-read-contexts-20261014/evidence.tar.gz`.


### Exposed templates under the existing CPU selector, 2026-10-15

The [complete SC source comparison/CSV](../archive/experiments/sc-static-calls/EXPOSED-CPU-SOURCES-20261015.md)
finds that the exact current-CPU offset reader still required the original
per-CPU definition after the template became a `.ksyms` declaration. Retain
its source identity only with the actual retained initializer, original BTF
per-CPU VAR membership and complete physical layout; descriptor IDs do not
index source BTF. Twenty-two controls preserve callback overlays, erased
initializers, missing bindings and extents. Across463 bodies, one writer loses
its last unresolved ordinary store; target sets and admission remain open.
Raw: `results/sc-integer-origins-20261015/evidence.tar.gz`.


### Dynamic current-CPU input domains, 2026-10-15

The [SC complete writer/reader comparison/CSV](../archive/experiments/sc-static-calls/CPU-INPUT-DOMAINS-20261015.md)
retains BTF-qualified per-CPU inputs under the existing exact GS selector,
rechecking their original spans and selected-address declarations. A draft
turns one allocator store unknown because a real four-byte spinlock child is
mistaken for the complete per-CPU allocation. Checking its actual embedding
keeps the parent domain without dropping callback overlays or erased code.
Twenty-eight controls and all463 source bodies pass; eight stores improve,
with no classification losses and no admission/execution credit. The complete
123-root immutable-receiver check has zero closed candidates; that rule is
withheld. Raw: `results/sc-immutable-domains-20261015/evidence.tar.gz`.

## Checked native dispatch and physical ABI, 2026-10-15

The [class PoC/CSV](../archive/experiments/sc-static-calls/CHECKED-DISPATCH-20261015.md)
uses typed L1 calls under the operator's open boundary, without emitting BPF
callx or claiming closed source targets. BTF alone omits LLVM fastcc and can
retain eliminated formals: the native catalog checks actual definitions and
refuses both controls, weak bodies and flagged original kfuncs. Kernel object
builds are not KVM proof; registration, published eBPF ABI leases and WK
acceptance remain pending. Raw sources and failures are in the cited archive.

The [scheduler class check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015.md)
materializes all 827 selected scheduler functions. Its first function-reference
rewrite inserts a getter before a PHI and fails LLVM verification. Materialize
each reference in its incoming predecessor instead; the getter only returns
the linked symbol address, so execution on a critical edge's other successor
adds no source-visible effect. The repaired complete scope and a critical-edge
control verify. Native export generation also runs in the original module:
private definitions retain their linkage/body, while missing or incompatible
definitions refuse. Source lowering is not L1 registration or KVM admission.

The [trace-probe continuation/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015.md)
recovers 43 erased call signatures from the same tracepoint initializer's
`iterator` and typed `probestub`, not a symbol prefix or the physical pointer
shape. The call must load its function and data from one probe entry, follow
that tracepoint's actual `funcs` array through typed increments/PHIs, and
forward the remaining iterator arguments with matching source BTF types.
All 43 sites pass 258 restored positive/negative controls; 41 lower, while two
still need a wider argument ABI. No target-set closure or KVM result follows.

The [remaining scheduler type-flow check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-VALUE-TYPES-20261015.md)
finds four call signatures still described by whole-value source declarations
or an already typed SSA merge after the parent FUNC mapping or receiver field
identity is lost. Those facts can select a checked ABI witness without choosing
field producers or granting an erased receiver a memory capability. Require
dominating, whole declarations, checked aggregate layout/offsets and agreement
among every recovered prototype; conflicting signatures and fragments refuse.
All four sites pass 50 controls with unchanged receiver type facts. The first
negative test wrongly assumed a second nominal prototype existed for every
physical ABI; one has no such BTF pointer type, so its control uses an available
incompatible declaration instead. Both failures and the final test are retained.

The [wide scheduler dispatch check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-WIDE-ABI-20261015.md)
keeps pointer arguments in typed registers and packs only integer bits and the
target address. A fixed-span scalar buffer plus adjacent `__sz` fits the two
five-argument callbacks without hiding pointer capabilities. Native loads wait
for the exact-length check and assume only byte alignment; scalar contracts
that packing would erase remain refused. The importer checks the real size
contract, not the generator's ordinary variable spelling: missing-size and
ignored-buffer variants refuse, while ordinary renaming works. Unknown wide
source signatures must be checked before indexing FUNC_PROTO parameters; a
VOID BTF record is not a prototype. Two such shapes remain unchanged. Native
host traps and BPF code generation do not establish KVM admission or a safe
component-abort interface in the configured image.


The [product checked-call index/CSVs](../archive/experiments/sc-static-calls/CHECKED-INDEX-20261015.md)
moves immutable symbol/BTF resolution to initialization, preserving the original
physical-ABI catalog, duplicate-FUNC order, stronger-effect refusals and full
prototype comparison. Do not cache `core_kernel_text` as a permanent lifetime:
`kernel/kernel/extable.c` also accepts init text before `SYSTEM_FREEING_INITMEM`.
Keep that live check on both target and witness. 392 actual old/new C-guard host
comparisons include expiry, ambiguous/flagged functions and unlisted addresses;
allocation failure also refuses. The existing KVM class driver matches 192
native results and 576 refusals with 45,724 indexed starts, three callable fixture
targets and unchanged 86-instruction admission. This does not establish current
WK source admission, safe component abort or published BPF-entry lifetimes.

The [scheduler provider compatibility census/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-MATCHING-IMAGE-20261015.md)
finds all61 dispatch exports present while the actual L1 C type comparator
refuses9 of13 source-compatible reference/call pairs in P's ready image.
Three refused pairs already have getters. Preserve those refusals: an exported
entry and successful LLVM rewriting do not establish native prototype identity,
callable membership or source admission. The census reuses the kernel comparator
and actual BTF; it is a host diagnostic, not an execution or target-set proof.

The [native-BTF finalization rule/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-BTF-FINALIZE-20261015.md)
repairs the preceding nine compatibility refusals without changing L1 equality:
ordinary libbpf deduplication removes 104 duplicate native encodings before ID
resolution. All 13 compatible request pairs then match; all 1,939 incompatible
pairs still refuse. The 79 metadata controls preserve distinct names/layouts,
qualifiers, pointer tags, contract names, special-function tags and conflicting
same-name prototypes. This does not repair the separate nine source-export
refusals, establish source admission or execute a callback. Finalize before
resolving IDs; do not substitute structural matching in the runtime guard.


The [reference ABI check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-REFERENCE-ABI-20261015.md)
records an actual export bug: the old compiler accepts a `byval` parameter as an
ordinary pointer-valued function reference. Identical LLVM register types and a
matching source prototype do not encode ABI attributes. Reference exports now
reuse the native catalog's extension and special-parameter checks; all nine
negative attribute cases refuse, while all 23 scheduler reference exports stay.
The full-source/native BTF census independently confirms nine conflicting
prototype graphs behind 14 uses. A declaration-shaped witness does not establish
those full graphs; keep the refusals until P supplies matching emitted types.
The 156 host controls and source LLVM checks are not admission or execution.


## Checked dispatch failure must remain visible to the verifier (2026-10-15)

The [status protocol/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-CHECKED-STATUS-20261015.md)
removes native LLVM traps from all 61 requested scheduler dispatch prototypes.
Failure status returns to BPF, which calls stock `bpf_throw(-EPROTOTYPE)`;
object pointers stay in registers, and the verifier checks the exception path.
Across the existing three-prototype KVM driver, 96 successful cases match a
separate native Linux boot and 288 invalid targets return the checked error.
Omitting file release causes `bpf_throw would lead to reference leak`: the
exception is no substitute for ownership proof. All 159 source functions remain
LLVM-valid, with 152 call lowerings, but scheduler admission is unmeasured.
Generated metadata imports do not establish P registration; native type
conflicts and unpublished eBPF target lifetimes remain refusals. Old trap entry
names are kept separate from the new status ABI. Raw:
`results/sc-checked-status-20261015/`, final KVM cohort `kvm-error/`.


The [ordinary compiler request check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-REQUEST-PIPELINE-20261015.md)
closes a preparation gap: WK's common image still lacks the checked provider,
while the ordinary compiler previously consumed registrations without emitting
requests. Source planning now runs independently of that registry and preserves
the source instructions/globals. All 159 scheduler class functions produce the
same 61 dispatch/32 reference requests as the published PoC handoff. Unknown
prototypes still emit no request; the actual-image 152 call/52 address statuses
remain identical. This supplies P's input, not registration or admission.


The [complete BusyBox SC type group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-PROJECTED-CALL-TYPES-20261015.md)
finds 87 callback-load prototype failures, the largest remaining source-type
cause. Dominating full record/container declarations recover 15 calls in 13
functions without changing receiver facts. Always combine recovered prototypes:
a fallback used only when ordinary candidates are empty can hide a conflicting
same-ABI declaration. Untyped intermediate fields supply no prototype; treating
them as contradictory signatures caused 18 source-lowering losses in a rejected
candidate. Full declared pointee disagreements still refuse. Fragment controls
must cover affine declarations too and compare against killed declarations;
independent source BTF can legitimately preserve one signature. Final: all
1,006 source bodies valid, zero losses, 2,390 controls; no new KVM/admission.
Intermediate failures remain in `results/sc-busybox-class-20261015/`.


The [declared callback type group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-DECLARED-CALL-TYPES-20261015.md)
finds that requiring a complete enclosing-record BTF match can discard a complete
callback field signature. For checked-call witnesses only, project the retained
C declaration through constant offsets, bounded source record/array cells and
intermediate loads, then match the final full callback graph to BTF. Unwrap
outer callback typedefs without discarding pointee qualifiers or tags. This is
not a receiver layout, allocation, producer or write proof. All competing call
signatures still agree or refuse. The complete remaining 72-load group advances
15 calls; three retained merge-value callbacks and one callback argument advance too. All 19 sites pass 1,462 controls,
including shifted and post-use declarations; all 1,006 source bodies verify with
zero lowering losses. Native/eBPF publication and WK admission remain separate.
Raw: `results/sc-declared-call-types-20261015/`.


The [callback-field choice group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-CALL-TYPE-CHOICES-20261015.md)
finds 19 sites with complete exact type matches but overlapping union field
alternatives. They are choices, not simultaneous declarations of the loaded
function pointer. Constrain those alternatives only with an independent
whole-value declaration; all such declarations and the selected field still
agree on the full graph. Nine sites refuse when that constraint is removed,
and nine same-register-ABI conflicts refuse. Ten sites without a constraint
stay unresolved; do not choose a nominal prototype from ABI shape alone.
The broader test also exposes an invalid comparison at `txdone_hrtimer`:
moving a formal description preserves its source parameter-index binding,
whereas fragmenting it removes that binding. The corrected late-declaration
control disables checked-value declarations in the same moved IR and compares
native source anchors, retaining ordinary dominance checks. All 43 new/prior
sites pass; source lowerings lose 0. Raw includes the initial failed test:
`results/sc-call-type-groups-20261015/`.


The [SSA call-type group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-JOINED-CALL-TYPES-20261015.md)
checks source types on each PHI predecessor edge and before each select, rather
than requiring incoming declarations to dominate the later use. Keep a common
complete pointer graph on every edge, including qualifiers/tags; a cycle adds
only an independent declaration at that edge. Typed addresses preserve a field's
callable type across selected addresses, without granting bounds or authority.
All 18 new sites pass 1635 controls, including 40 opaque incoming-pointer
refusals; three CORE functions advance. The PoC must snapshot prototypes before
reference getters erase original symbol operands, as the product already does;
its reordered baseline equals the previous report. Extra flow facts also expose
three equivalent source prototype IDs. Validate all current candidates first,
then prefer an existing source ID: every old export and request stays unchanged,
with seven genuinely additional requests. Initial alias drift and all checks
remain in `results/sc-joined-call-types-20261015/`. No new admission/execution.


The [indexed callback group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-INDEXED-CALL-TYPES-20261015.md)
finds ten missing types behind indexed records/arrays. LLVM uses a physical
`x86_init_timers` record for eventfs entries too: its name is not a source-type
witness. Project the retained C declaration only when the indexed stride and
source subobject spans agree; keep every overlapping alternative and compare
full callback graphs. Original indices/loads and verifier memory obligations
remain. A global description needs an empty expression and matching storage
size; a fragment is not the table's whole type. All ten changed-stride controls
and nine same-register-ABI conflicts refuse. Eight calls lower, two reach the
four-pointer ABI refusal, and all prior source statuses/IDs stay unchanged.
Count prototype progress independently of emitted calls: a direct recount of
the previous SSA raw removes 21 missing types, not only the 18 that lowered;
three reached a later ABI refusal. Its adjacent extract is corrected without
crediting those three to the indexed rule.
Raw: `results/sc-indexed-call-types-20261015/`; no new KVM/admission.


The [callback table layout group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-CALLBACK-LAYOUTS-20261015.md)
finds overlapping pointer-to-table declarations behind ten remaining callable
field sites. A typed aggregate GEP can constrain zero-offset views when a
retained pointee has its actual stride; source record names and callback ABI
shape alone cannot choose a nominal prototype. Keep equal-stride alternatives
and require complete callback graphs to agree. Seven changed-stride witnesses
and seven equal-stride conflicting source fields refuse; 477 new/7438 prior
controls pass, with zero source-lowering losses. The initial baseline ELF
output reused its snapshot directory name and failed linking; distinct
`baseline-poc` output fixes it, with both receipts retained. Raw:
`results/sc-callback-projections-20261015/`; no new KVM/admission.


The [affine callback join group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-AFFINE-CALL-TYPES-20261015.md)
finds eight list/container loops whose incoming declarations retain the same
container pointer at a signed displacement. Keeping only zero-offset pointer
types drops that source fact at the PHI. Intersect complete pointer graphs and
displacements on every predecessor edge; a recursive equation contributes only
an independently dominating declaration. All eight sites advance; 16 offset
disagreements, 16 opaque edges and 16 unseeded cycles refuse, with unchanged
receiver authority and original loads. The broader 1,006-function reader loses
zero prior lowerings; scheduler metadata remains exactly 152 calls/52 addresses.
The frozen host suite initially lacked its borrowed kernel include link and
failed before testing; restoring that link gives 640 host matches. A diagnostic
also requested its executable before the asynchronous build completed; waiting
for that build fixes the harness without rerunning it. Both failed attempts
remain in `results/sc-loop-call-types-20261015/`; no new KVM/admission.


The [fixed checked-dispatch packet group/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-FIXED-DISPATCH-20261015.md)
finds 25 four-pointer calls blocked only by the adjacent packet-size register.
A complete scalar-only record supplies the ordinary kfunc fixed-memory span,
leaving all four object pointers typed. `check_mem_reg` permits NULL, so the
native entry must reject it before any load. Five wider calls still refuse.
All 25 advance in 20 functions with zero prior losses; 230 isolated controls and
704 host comparisons pass. Standalone BTF and primitive-type mutations must be
deduplicated before matching, or unrelated imports also refuse. The initial
nonfinal BTF and failed isolated test replay remain diagnostic in
`results/sc-dispatch-abi-20261015/`; no new KVM/admission.


The [complete remaining source-signature gap check/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-FRAGMENT-CALL-TYPES-20261015.md)
finds two SROA-split callback cells whose global debug expressions retain exact
64-bit source fragments. An incomplete fragment is not a whole-pointer fact;
a lone fragment equal to the physical allocation can still identify its
complete declared subobject. Preserve overlapping alternatives, qualifiers and
full callback graphs; this grants no object bounds or authority. Both sites
advance;12 malformed fragments and2 same-ABI global conflicts refuse in94
controls, including final LLVM module verification. The complete1,006-function
comparison loses no old call/ID/address result; scheduler152 signatures stay.
Seven source-type gaps remain. Raw: `results/sc-missing-call-types-20261015/`;
P registration and WK admission are pending. The initial ancillary CORE export
used its `image_function` flag as a name; read `function` with that flag equal
to1 instead. The corrected CSV retains the initial export as a labelled raw
diagnostic; neither newly advanced function is a CORE member.


The [lazy symbol-edge rule/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-SYMBOL-CALL-TYPES-20261015.md)
finds an exact FUNC contract while the lazy function has no attached
DISubprogram. Join complete BTF graphs across every PHI/select edge without
materializing the body. The older static prototype helper strips qualifiers:
a same-register-ABI duplicate FUNC with a changed pointee qualifier passed the
initial candidate (negative control33). Checked values must separately require
all exact-name FUNC graphs and contract-bearing parameter names to agree.
The strict candidate passes86 controls, including that refusal and two unknown
edges;94 prior fragment controls pass. Its1,006-function comparison advances
one call with no prior call/ID/address loss. Full debug reconstruction initially
refused this signature; it supplies no missing-type proof. The first archive
helper matched three `run.py` paths; exact archive member lookup repairs it.
An initial extract also assumed the1,006 source originals contained all159
scheduler members; their overlap is102, so separate scoped before/after readers
establish the unchanged152 scheduler calls/66 source addresses. Failures and
final checks remain in `results/sc-symbol-call-types-20261015/`; no KVM/admission.


The [scheduler dispatch exit check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-EXITS-20261015.md) finds a retained complete callback C signature with a BTF FUNC_PROTO but no pointer-to-prototype record. Consult complete signature graphs only after the existing pointer-cell proof fails: eagerly broadening every proof introduced alias ambiguity in `bpf_timer_cb` and `bpf_wq_work`. The final fallback preserves every old prototype ID across the 1,006-function source class. Equivalent numeric prototype IDs can reuse a registered status provider only after full source graph, qualifier/tag and contract-name equality, followed by actual-image import checks; register shape is insufficient. Four trace wrappers advance without new registration, and all 152 scheduler call lowerings remain. The diagnostic reader also had two anonymous `Bind` definitions collide when including plugin sources; a local include-time rename fixes the reader without changing product namespaces. Raw: `results/sc-dispatch-exits-20261015/`, including the rejected broad-expansion header and failed build receipts.


The [scheduler-cut dispatch handoff/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-CUT-DISPATCH-20261015.md)
finds that the historical ordinary-native subset silently drops all85 registered
checked-call/reference L1 entries. The complete159-function source check then
changes0→152 calls and0→52 references when those exact self bindings survive,
covering119 sites in all95 WK indirect failures. Preserve explicit original-body
exclusions and contracts; source-class lowering is not admission. Both actual
images retain nine incompatible reference graphs. No full/module batch or KVM
ran; WK must rebuild preparation.


The [call-ABI alternative rule/CSVs](../archive/experiments/sc-static-calls/BUSYBOX-CALL-ABI-ALTERNATIVES-20261015.md)
separates overlapping field alternatives from independent declarations. A real
call's argument/result ABI excludes an impossible union-field signature; it
cannot choose between complete pointee graphs with the same register shape.
Require every independent whole-value/object fact, then the unchanged complete
L1 target check. The six remaining signature sites advance1, retaining two
same-ABI conflicts and three missing container views. All1,438 scoped prototype
results preserve prior IDs;38 new and3,123 prior LLVM controls pass. This is
source/LLVM evidence only, with P registration and WK admissions pending.
The initial site-derived selection omitted53 address-only functions; original
function manifests restore the complete1,006-source/159-scheduler scope.
Raw: `results/sc-call-alternatives-20261015/evidence.tar.gz`.


The [complete image-call class/CSVs](../archive/experiments/sc-static-calls/IMAGE-CHECKED-CLASS-20261015.md)
extends the scoped check to all2,194 historical WK indirect failures plus prior
controls. In bpf_convert_ctx_accesses, a switch has two edges from one block
carrying the same function address into one PHI. Separate inserted getters
produce different SSA values and fail LLVM verification. Reuse the same getter
result only on that PHI predecessor; different predecessors/getters stay separate.
The full selected2,291-function check then validates, with355 controls and1,542
host differential pairs. Existing matching-image276 call/79 address results and
all prior prototype/request facts remain unchanged. No KVM/admission is implied.
Raw: `results/sc-image-call-class-20261015/evidence.tar.gz`.


The [complete storage-callback group/CSVs](../archive/experiments/sc-static-calls/IMAGE-STORAGE-CALL-TYPES-20261015.md)
contains20 missing-view sites in16 functions. A dbg.declare describes the stored
object, while dbg.value describes a pointer value; treating them alike loses
by-value callback fields and local pointer arrays. Clang also uses one DI array
with several ranges for nested C arrays, and can omit the zero-offset GEP before
a first array member. Keep exact object sizes, dominating whole declarations,
zero displacement and every array extent. Eight functions advance;354 controls,
including27 refusals, pass. All prior selected call/address results survive,
and actual-image bindings stay276/79. Raw: `results/sc-signature-groups-20261015/`.


The [promoted transport join/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-PROMOTED-TRANSPORT-20261015.md)
finds that native argument promotion gives `entity_lag` four physical argument
slots while its complete retained C prototype has three parameters. Independently
lowered imports erase different pointer slots; indexing their packets with the
C parameter count rejects all12 current scheduler ABI roots. Retain a separate
complete physical transport graph before erasure, require both full graphs at
the join, and move only existing SSA pointers from proved private packets.
The complete12-root replay joins, all54 original unit bodies remain LLVM-identical,
and96 controls/8,738 host result pairs pass. This is no pointer authority or
admission proof; WK owns the next module verdict. Raw:
`results/sc-promoted-joins-20261015/evidence.tar.gz`.


The [array-decay callback rule/CSVs](../archive/experiments/sc-static-calls/IMAGE-ARRAY-DECAY-20261015.md)
checks all12 remaining missing-view sites in8 functions. LLVM indexes a declared
array with its element record as the GEP source type in `ptrace_regset`; requiring
the GEP to retain the array spelling loses the callback type. Consume exactly
one validated source dimension, retaining every inner dimension and stride.
Failed array validation must not fall through the record-first-field rule:
a zero index cannot repair a nonzero lower bound or malformed array shape.
The class advances1; the actual registered-image check also advances1, with
all55 prior calls/7 reference results unchanged in39 affected functions.
The1,676 LLVM controls include that refusal and the prior indexed/storage groups.
Control preparation also needs `llvm::cast<GEPOperator>` for an instruction
(the operator facade is not a C++ base class) and an explicit int64 count for
DIBuilder's zero subrange overload. Initial failed commands and final evidence:
`results/sc-callback-gaps-20261015/evidence.tar.gz`. No KVM or admission claim.


The [single-integer C-record ABI/CSVs](../archive/experiments/sc-static-calls/IMAGE-RECORD-CALL-ABI-20261015.md)
finds 3 calls in 2 functions whose retained `pm_message` parameter is a complete
one-field C record but whose actual ABI argument is i32. Rejecting every
record as a non-scalar loses those calls. Accept only exact 32/64-bit single
integer storage, preserving the complete C graph in the actual native type
witness; the public transport alone describes integer bits. Pointer fields,
padding, bitfields, unions and argument expansion remain refused. The entire
recorded 2,291-function predicate census finds only those 3 sites / 0 references.
The complete 9-conflict group advances 3 sites with no prior result loss.
Six real C fixtures retain their bodies and match 1,542 host result/state pairs;
91 new/358 prior controls pass, with 12 BPF direct calls/0 callx. The two new
L1 requests require P registration; this is no KVM or WK admission claim.
Raw: `results/sc-call-registers-20261016/evidence.tar.gz` (October 15 commands).


The [enum public-ABI regression/CSVs](../archive/experiments/sc-static-calls/IMAGE-ENUM-CALL-ABI-20261016.md)
finds that LLVM enums also satisfy `isa<DICompositeType>`. The integer-record
rule in `704980577` therefore replaced enum results with integer debug types,
while source-call counts and generated instructions stayed unchanged. Require
the outer composite to be a struct; retain enum identity, values and aliases.
The complete 25-site/22-function class restores every actual-image import;
147 prior calls and seven references survive across 113 scoped functions.
Six new identity controls fail on the prior compiler; 97 controls and 1,542
native-host pairs pass after correction. Full emitted import types must be
checked alongside source counts. Raw: `results/sc-dispatch-residual-20261016/`;
no KVM or admission result follows from these checks.


The [scheduler unchanged-pointer transport/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-POINTER-TRANSPORT-20261016.md)
finds `sched_cgroup_fork` loses its input object role after an unrelated unused
pointer formal becomes i64. Whole-function primitive ABI comparison suppresses
the unchanged task pointer, and a pre-existing singleton nonnull annotation
separately blocks nominal classification. Retain exact arity/position/source
pointer identity across transport; independently check the native object and
preserve nonnull while adding its role. The source `sched_class` load precedes
dispatch, so a pointer-access rejection alone does not establish a native
result-transport bug. With a common frozen record-alias repair,37 of49 roots
gain42 formal contracts; without that dependency none changes. All49 bodies
and previous contracts survive;73 controls pass. Raw
`results/sc-callcast-20261016/`; no admission/KVM recovery is inferred.


The [consuming callback-cell rule/CSVs](../archive/experiments/sc-static-calls/IMAGE-STORED-CALLBACK-TYPES-20261016.md)
finds `unlzma` stores its selected fill callback into a completely declared
`rc.fill` before calling the SSA value directly. The removed reload otherwise
loses the expected C signature. A dominating typed store can retain that
signature without closing incoming targets or granting receiver/write rights.
Use it only after previous complete proofs fail; all consuming graphs must
agree. The entire recorded11-site class loses two missing prototypes;49 prior
image imports and six references survive. The untyped fallback symbol still
refuses, so this is no admission. Five generic witnesses and seven refusal
shapes pass; raw `results/sc-callback-context-20261016/`.

The [complete provider inventory/CSVs](../archive/experiments/sc-static-calls/PROVIDER-GAPS-20261016.md)
finds127 unregistered requests among1,342 on the current image. Presence remains
ABI-unchecked; source-user counts are not WK blocked-root counts. A control
removes one exact registration while retaining a provider for an equivalent
complete source prototype: that request remains a candidate. Adding a missing
name to a definition alone still refuses image presence. Raw:
`results/sc-provider-inventory-20261016/`; no source compilation or KVM.

The [complete124-reference provider check/CSVs](../archive/experiments/sc-static-calls/REFERENCE-PROVIDER-LAYOUT-20261016.md)
traces99 first prototype failures to `file` (canonical168B/native160B), including
all nine missing scheduler getters. Canonical IR matches32/32 scheduler
reference types; published P native IR matches23/32. The existing exporter
emits all124 on canonical inputs and none on those native inputs. Preserve
full graph checks; repair the native cohort instead of accepting equal register
shapes or guessed record identities. Raw `results/sc-reference-declarations-20261016/`;
369 controls and unchanged exporter decisions supply no KVM/admission credit.

The [complete signature-conflict group](../archive/experiments/sc-static-calls/UNION-CALL-TYPES-20261016.md)
contains three calls through explicit pointer-sized callback unions in two
functions. Mutable/const signatures have different Clang18 KCFI hashes
(-1085496055/-442558705); Linux sysfs uses distinct struct fields under CFI and
an overlapping union otherwise. Do not erase qualifiers or choose by registers.
Only a complete union witness permits separate typed checked entries; retry
only when the guard rejected before invocation, never on zero/error results.
Unknown members, contradictory independent declarations and retained CFI bundles
still refuse. 39 source/14 transport/369 prior controls and4,096 host pairs pass;
current image imports remain5/5 because two providers are absent. Raw
`results/sc-call-joins-20261016/`; model guard, no KVM/admission credit.

The [scheduler98-function readback](../archive/experiments/sc-static-calls/SCHEDULER-98-READBACK-20261016.md)
finds all98 historical unresolved-indirect first stops advanced:97 compile and
one reaches kernel storage, while own-body/closure remains0/0. All98 were
already covered by the complete source plan. Read current WK rows before
reapplying dispatch or repeating a cohort run; lowering, runtime target
coverage and verifier admission remain distinct. Existing serial WK032528Z
includes the complete dispatch/static rules. Raw
`results/sc-scheduler-98-readback-20261016/`; no compiler/KVM invocation.

The [complete record-drift/table check](../archive/experiments/sc-static-calls/REMOVED-ROUTE-TYPES-20261016.md)
finds105 reference refusals name deliberately removed coexistence fields:
99 `file.f_ebpfos_route`, six `net_device.ebpfos_route` (kernel29b9b93fd).
Canonical2d3e88d9f predates that removal. Align canonical/native source layouts;
restoring those routes or weakening full graph checks would undo the repair.
The existing type census also ignored `checked_status`:90 witnesses were
falsely missing. Correct namespace lookup finds all90 but the actual L1
comparator refuses all90 callback types. Do not confuse ELF section names
`__fair_sched_class` with C globals `fair_sched_class`: the initial zero-table
readback is excluded; five tables are present and ext is configured off.
All124 exporter decisions/115 body hashes stay unchanged;384 controls pass.
Raw `results/sc-record-drift-20261016/`; no new KVM/admission.


### 2026-10-16 — Capture the C call type before container views disappear

Optimized sort wrappers and `PROC_I` projections retained call locations but
lost their declared callback/container views. Capture the callee expression's
`__typeof__` in a diagnostic Clang unit before optimization, match its complete
recursive type to canonical BTF, and bind the resulting expected-type fact to
the original DIFile MD5 and exact source location. Never import captured bodies.
Use the original source/configuration: these units needed `-fms-extensions` for
tagged anonymous members and timeconst headers generated from CONFIG_HZ=250.
Including a new LLVM header inside the pass's anonymous namespace also broke
compilation; its includes belong at file scope.

A trial expecting rejection of an edited, physically compatible expected-type
fact was an invalid test: frontend facts are compiler inputs, not independently
reconstructed declarations. They grant no target membership; L1 still compares
the actual target's complete prototype. Restored source/ABI controls and existing
dispatch controls test those distinct obligations. [Whole nine-site group and
retained failed preparations](../archive/experiments/sc-static-calls/SOURCE-CALLSITE-TYPES-20261016.md):
eight sites advanced, one missing canonical prototype refused, no KVM claim.


### 2026-10-16 — C prototype arity differs from physical register arity

The complete remaining three-site ABI-conflict group contains no CFI bundles.
`__regset_get` has a three-argument C callback whose 16-byte `membuf` becomes
four LLVM arguments. Model the exact two full-width fields under x86-64 Linux
SysV, retain the complete logical C record in the witness and keep pointer
fields typed. Do not flatten a record that straddles the six native integer
argument registers: SysV spills the entire pair. Other architectures, padding,
field/argument contracts, bitfields and scalar substitutes for pointers refuse.
The BPF kfunc register limit remains five.

A first lazy target reader reported missing source signatures because its
functions had no attached subprogram metadata yet. Materialize only the four
selected target bodies before comparing their full C types; absence in the
unmaterialized reader was not a type incompatibility. The corrected four-target
ABI/source match is0→4. [Scoped rule, controls and retained preparations](../archive/experiments/sc-static-calls/SOURCE-RECORD-EXPANSION-20261016.md):
one source function advances, no actual-image import gain or KVM claim.


### Deferred native calls must retain their original interface, 2026-10-16

The [complete19 scheduler-helper group/CSVs](../archive/experiments/sc-static-calls/NATIVE-CALL-BOUNDARIES-20261016.md)
reproduces18 perf callers and sched_exec calling unregistered reduced outside
helpers after the original native import was deferred. Callback specialization,
helper inlining and constant-input specialization now preserve interfaces from
the existing native definition, including aliases. This inhibits optimization
only; full original prototype/contract checks and actual adapters remain
mandatory. All19 original source calls and both native source bodies survive;
no-native-set call lists match baseline, and existing callback/record controls
pass. WK admission/closure is pending. The combined diagnostic again hit the
namespace trap above: include the scalar specialization header before the source
pass, whose anonymous component_link namespace would otherwise make lookup
ambiguous. Its initial receipt was overwritten by retry; the raw explicitly
labels the preserved refusal as a reproduction rather than the original failure.


### Late native edges retain their caller-specific role, 2026-10-16

The [complete6-function numeric-iterator group/CSVs](../archive/experiments/sc-static-calls/LATE-NATIVE-EDGES-20261016.md)
finds emitted call relocations losing their existing `.ksyms` FUNC_EXTERN
classification. Dependency selection then imports three compiled stock iterator
bodies into each caller; xattr_resolve_name stops at their source-type mismatch.
Read the actual object BTF and intersect native function records with actual
calls. Data symbols, uncalled declarations and ordinary same-name source calls
remain separate; source exception entries still belong to closure accounting.
Use actual ELF undefined symbols for compiled-member selection,as WK does,
rather than treating every exception-entry obligation as a direct call. All6
objects/call sets stay exact and16 host controls pass;KVM/WK remains pending.
The source-type checker needs no waiver: an array-bound metadata difference was
exposed by selecting the wrong kind of provider. The provisional producer
rewrite was withdrawn. Host build receipts also record missing bpf include
paths and the mistaken btf_func_linkage accessor: in this header it is an enum;
the FUNC linkage lives in btf_vlen. Frozen kernel/tools/lib supplies the headers.
WK retired the completed borrowed objects after the read and before evidence
extraction. Exact origin/input-hash cache records recover all6; both reader
tables reproduce byte-for-byte. Retain consumed small inputs through publication.


### Frontend facts are a retained compiler input, 2026-10-16

The source-type recovery was committed, but an actual active WK scheduler
bindings process had no `EBPFOS_CHECKED_CALLSITE_TYPES` variable. A compiler
mechanism absent from the launch cannot advance that class. The
[runner wiring/CSV](../archive/experiments/sc-static-calls/SOURCE-TYPES-WIRING-20261016.md)
adds an explicit argument to both drivers, retains only the small input and
includes it in existing cache/replay inputs. Identical facts reuse lowering;
changed facts miss it. Historical replays keep absent facts rather than
inheriting new expected types. All28 host controls pass; existing full source
prototype and runtime target checks stay mandatory. WK must consume the input
in its next coalesced run; no new original admission is inferred.


### Literal NULLs do not consume checked-dispatch pointer registers, 2026-10-16

The [complete13-site wide-call group](../archive/experiments/sc-static-calls/NULL-DISPATCH-20261016.md)
contains3 calls with enough literal NULLs to fit the existing five-register
kfunc ABI. Keep the entire C prototype in the target witness;reconstruct those
NULLs in native code and leave every live data pointer typed. Non-NULL,poison,
frozen and contracted formals do not establish that projection. Distinct
entry names and the same optional null_mask in producer,exporter,importer and
read-only census retain the full witness identity;source BTF IDs alone do not
name a projected entry. Actual emitted BTF confirms5 native arguments and
6/7 witness arguments;53 new/381 existing controls pass. The8,192-pair host
transport check uses a guard stand-in and proves neither L1 membership nor
admission. Existing calls/references and six native functions stay unchanged;
three registrations and fresh WK measurement remain pending. Initial
Twine-to-StringRef control compilation failed and is retained separately.


### Replay storage binding before rejecting initializer addresses, 2026-10-16

The [complete485-context source check](../archive/experiments/sc-static-calls/INITIALIZER-STORAGE-20261016.md)
reproduces LAPIC's native-address diagnostic when type recovery runs alone;
the actual current storage-before-types recipe passes and preserves the original
body. A standalone pass cannot establish a current pipeline regression or
attribute the earlier changed-image loss. Source-only residuals also retain
unlowered assembly and witnesses; only WK supplies current first stops.
A withdrawn duplicate-binding proposal additionally included the guarded
btf_storage_types.h through an x86 namespace first, hiding the analysis's
anonymous-namespace helpers and failing compilation. Its original failed
build/source are retained; the actual product pass remains unchanged.

The [native catalog descriptor repair/CSVs](../archive/experiments/sc-static-calls/NATIVE-CATALOG-DESCRIPTORS-20261016.md)
checks the complete90-target scheduler ops class against WK's current image:
all90 actual runtime prototypes match their published witnesses, but none of
the90 addresses is in its6,588-member callable catalog. The retained P native
definitions all fail the canonical source descriptor and all90 pass their
actual native descriptor after treating only the function-level `bpf_kfunc`
marker as registration. That marker adds no argument/effect contract; other
declaration/type/argument tags, supplied boundary flags and L1's plain-call
guard remain checks. The CLI separates native membership descriptors from
source export descriptors; source reference mismatches still refuse. Seventeen
CLI controls and381 existing controls pass, with90 original native bodies
unchanged. This is a source proof and input repair, not a new loaded catalog:
P must replay coherently and preserve every previous member; runtime guards
and unresolved publication checks remain until WK/RT establish coverage.


The [image-wide native catalog replay](../archive/experiments/sc-static-calls/CATALOG-REPLAY-20261016.md)
revalidates6,588 prior permissions and adds8,931 with the actual boundary list.
The90 scheduler ops type/physical-ABI candidates produce79 plain callable
members:11 carry real KF_DESTRUCTIVE effects and still refuse. A source proof
without the boundary's effect flags overstates publishable permissions. KVM
registers7,370 IDs and the existing7 guard controls match. Retained-BTF storage
completion re-interns string offsets: a byte-prefix reader failed, while decoded
names/types/tags and all63,651 nonstorage records preserve their IDs. Keep both
failed reader expectations; compare semantic records rather than string-table
byte prefixes. The [7,371-ID replay](../archive/experiments/sc-static-calls/CATALOG-CURRENT-20261016.md)
retains the same15,519 candidate targets with0 losses,all24,668 native FUNC
records and241 per-CPU symbols;its7 inherited guard controls pass in KVM.
The8,931 additions are one expansion measured on two coherent inputs,not
cumulative gains. Original admissions and runtime publication remain pending WK.

The [WK coherent-catalog handoff/host controls](../history/wk-runs/wk-native-catalog-replay-20261016T1120Z.md) exposes a CLI trap: positional REQUESTS_JSON is an existing input, even for --extend with empty dispatch/reference requests. Omitting it returns1 after expensive catalog analysis; stdout/stderr were both empty. The reader now prints the missing input and OS error while preserving the refusal. A tiny host-only module reproduces both arms; no BPF body is loaded. The original51.91-second failure and corrected diagnostic remain under results/wk-native-catalog-replay-20261016T1120Z/. SC’s already-completed coherent image is adopted instead of repeating native LTO.


## Carry the native privilege requirement through dispatch, October16

The [complete effect-class repair/CSVs](../archive/experiments/sc-static-calls/DISPATCH-EFFECTS-20261016.md) finds11 of90 scheduler ops excluded solely by existing KF_DESTRUCTIVE. Removing that flag would bypass an actual load-time privilege requirement. Separate typed status entries retain KF_DESTRUCTIVE and nullable-result flags,while an internal L1 guard permits that effect only on this path;plain dispatch still refuses it. Same-address FUNC records union their requirements. Argument,reference,context and unknown effects remain outside this mechanism. All1,085 existing providers gain separate IR interfaces;4,270 targets become ABI/effect eligible,including1,217 frozen CORE names. This is not live-image availability:inventory correctly finds all1,085 new definitions unbuilt against the old image. The existing ramfs driver models3 target effects but registers real privileged frontends;96 native result/state matches,288 invalid-target refusals and missing-CAP_SYS_BOOT/unreleased-reference load refusals pass. Production requires the matching guard/index/classifier and registration in P's next image;source admissions remain WK's work. Raw results/sc-dispatch-effects-20261016/ retains all failed preparations and class comparisons.


The [request-mode repair/CSVs](../archive/experiments/sc-static-calls/DISPATCH-REQUEST-MODE-20261016.md) reproduces privileged entry emission with zero eligible targets when JSON selects the effect but the CLI does not. Resolve and validate one mode before catalog construction and reuse it for typed exports. All1,085 definitions and generated native IR match the explicit-CLI baseline byte-for-byte;33 host controls pass. An initial extension control re-requested an existing export and correctly hit its collision refusal;an empty delta tests catalog replay without replacing that body. This is not registration or execution evidence.


The [native-unit integration/CSVs](../archive/experiments/sc-static-calls/L1-DISPATCH-REFRESH-20261016.md) replaces the internal helper closure while preserving the original initcall assembly and single private index allocation. Copying only public guard bodies would leave old helper/state assumptions; importing a second unit would create another index. The C++ updater checks existing ABIs, private-state users/initializers and assembly escapes;14 actual-unit mutation controls refuse. It refreshes6 bodies/adds2 helpers without changing24,661 other bodies or32,746 initializers. Fresh DWARF/BTF describes the changed private index rather than retaining its old layout. KVM registers8,459 IDs;all7,374 prior contracts and241 per-CPU offsets/sizes match. The first transport diagnostic stops before instructions because its mutable map has no component owner. The corrected diagnostic uses the existing read-only call frame,then fixes its own status initialization:the packet ABI preserves the caller's failure sentinel on refusal. An initial zero is not evidence of success. Actual final valid0/four refusal2 results and missing-CAP_SYS_BOOT rejection pass;no original scheduler body is executed. The frozen7bdb unit remains distinct from later packed-index/RT changes and must be coalesced,not substituted for newer L1 work.


The [complete131-reference import check/CSVs](../archive/experiments/sc-static-calls/REFERENCE-IMPORT-20261016.md) reproduces a consumer-side hole: every published integer-returning getter imported even after its source acquired an extra argument, parameter contract or changed record size. Provider-generation checks do not validate a later source cohort. Before replacing an address, compare the original symbol’s physical source ABI, complete source/native prototype graph and contract-bearing parameter names; a getter’s `u64(void)` signature carries none of those facts. All131 matching-native-layout controls remain accepted,340 incompatible mutations refuse, and every rewritten/unchanged operand is checked. On the real canonical/native pair,101 import and30 now expose the already-recorded168-versus160-byte `file` drift. These are withdrawn incompatible imports, not new admissions or a resolution of the source-cohort blocker. Raw results/sc-reference-import-20261016/ retains host reports, the initial diagnostic-build error and frozen sources; no KVM or original body execution.


## Encoded function-address data, 2026-10-16

The [complete recorded23-operand group](../archive/experiments/sc-static-calls/ENCODED-REFERENCES-20261016.md) contains integer constant expressions rather than pointer operands. A typed getter must replace every function leaf before preserving the original subtraction/truncation;rewriting just one side mixes native and BPF addresses. Repeated PHI edges from one predecessor must share the same expanded SSA value. The generic rule advances13 operands in2 functions and retains10 refusals;52 controls,786432 host pairs and524 unchanged safe-import verdicts supply host evidence only. No integer result supplies a pointer capability,target membership or admission.


The [direct-reference operand repair/CSVs](../archive/experiments/sc-static-calls/REFERENCE-OPERANDS-20261016.md) extends that same boundary to pointer-valued symbols:the consumer had rewritten assembly immediates,operand-bundle inputs and even a directly supplied callee into getter SSA values. One shared data-operand predicate now governs discovery,direct replacement and encoded references. Four incorrect replacements fall to0;the actual x86 assembly constraint fails before and compiles after,while131 prior getter decisions remain identical. Preserve native local-symbol linkage in backend controls:a preemptable declaration itself also fails the immediate constraint and would obscure the regression. All429 ordinary uses in the251-function published reference cohort retain eligibility;52 encoded controls/786432 host pairs remain diagnostic evidence,not admissions or execution of original bodies.
