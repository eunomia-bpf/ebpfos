# A compiler helper had instructions but no callable ELF symbol

The [October16 scheduler reader join](../archive/experiments/sch-file-link/private-readers-20261016/analysis.md)
finds another symbol defect: independently lowered read helpers kept the same
ODR name after one interface had been compacted from five arguments to one.
Opaque-pointer LLVM linking merged the definitions; LLVM verification accepted
the result while the existing compiled-call audit correctly refused it.
The checked linker now gives private compiler readers input-local names before
the ordinary LLVM join, retaining their actual global contracts and bodies.
It does not cast mismatched calls or make the helpers static to gain admission.
Two current ABI-first-stop roots advance; one emits and then retains a real
KVM scalar-address refusal. The third historical root already has a different
first stop under the refreshed provider pool. Ten join controls cover ordinary
and volatile memory/result pairs, strong/unmarked interfaces and a malformed
existing call. A control initially expected LLVM's only-needed link to reject
the strong mismatch itself; LLVM instead leaves it for the unchanged ABI audit.

A compiler-created private helper can have executable bytes and valid call instructions yet lack the ELF FUNC symbol libbpf needs to relocate the BPF subprogram call. The resulting loader error can misleadingly suggest that `.text` is absent. [LK private-subprogram report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

W4 hit the private division helper again in a complete source image load.
Component packaging deleted its definition because lowering introduced it
after discovery, so it was absent from the original member list. Libbpf then
looked for `p.lift.div64` in native BTF and refused before publication. Preserve
the reachable closure of locally linked helper definitions, including calls
between helpers, while dropping unrelated bodies. The shared private helper
producer also retains callable ELF symbols and local BTF records. The packaging
and normal-producer regressions pass, and KVM loads the repaired helper before
the next missing native import stops publication. Full-image execution remains pending.
Raw: `results/wk-w4-recursive-paths/linked/owner.stderr.gz`.

The [scheduler priority-list prototype](../experiments/proto/archive/loops/rt-pushable-verified-steps/analysis.md),
October 13, clears source debug records but accidentally includes the newly
added diagnostic `observed_trap` helper. LLVM emits its instructions and ELF
symbol; libbpf refuses missing `.BTF.ext` function information with -ENOENT
before instruction analysis. Preserving that helper's existing debug record
repairs the emitted object. A superseded snapshot is interrupted separately;
the corrected run independently admits the step/group and matches 768 valid
nontrapping calls against separate native KVM. Terminal instruction semantics
remain unmeasured. Raw failed/final snapshots and attempts stay in the
prototype's analysis and CSV; limit and fixture-memory obligations are not
supplied by this metadata repair.

The October 14 [retained-rotation prototype](../experiments/proto/archive/loops/fair-dequeue-outlined-rotation/analysis.md)
repeats this missing-function-info failure through module-wide debug removal:
source layout checks finish, then `StripDebugInfo` also removes the already-linked
reader's description. Libbpf reports `probe_read: missing .BTF.ext function info`
and ENOENT before instruction analysis in `results/proto-fair-rotation-20261014-01/`.
Preserve the fixture compile unit, callable helper records and storage debug
metadata while removing unrelated source units; generate new types afterward.
The `-02/` pair then matches 1,734 compiled comparisons against 867 separate
native originals. All three function/entry instruction sections and both native
code sections are byte-identical across attempts. This repairs packaging;
limits and source effects are unchanged, and the failed loads earn no verdict.

The October 14 [glob class-region prototype](../experiments/proto/archive/loops/glob-class-outlined-region/analysis.md) repeats the call-site part of this metadata problem: outlining five blocks after the step already has a debug scope creates an unlocated call. LLVM rejects `inlinable function call in a function with debug info must have a !dbg location` in `results/proto-glob-region-20261014-preflight-02/`, before variant-2 code generation or any guest. Give the new call its actual caller location. The corrected `results/proto-glob-region-20261014-01/` independently checks the step, reader and class helper, then matches 4,788 separate-native/BPF comparisons and all 82,756 record snapshots in corresponding pairs. The failed IR construction earns no verifier verdict; the corrected outline increases proof work 737→781, so metadata repair supplies no optimization gain.

On 2026-10-05, `cputime_adjust` failed libbpf relocation with **-4005**, `no .text section found yet sub-program call exists`. `.text` existed, but the MC division helper lacked an ELF FUNC at its target. [02a0bf60](https://github.com/eunomia-bpf/ebpfos/commit/02a0bf60) retained helpers with internal/static linkage and named BTF parameters describing their actual lowered ABI. Unsupported helper signatures still required producer metadata. Raw: `results/lk-private-subprograms-20261005/`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The component build already ran that finalizer; the prepared per-function recipe omitted it. [0552ab5e](https://github.com/eunomia-bpf/ebpfos/commit/0552ab5e) froze and ran it after lowering/map finalization and before ABI validation/codegen. A cached replay reproduced the original ELF exactly; finalization added local `p.lift.div64` and static BTF with **byte-identical executable sections**. Matching-image four-vCPU KVM cleared relocation, then rejected **R3 type=scalar expected=fp** at the typed entry. Zero cohort programs were admitted or invoked. Raw: `results/lk-unified-subprograms-20261005.tar.gz`. [LK unified-recipe report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The private division fixture separately admitted and passed **2,000 arithmetic comparisons** in a test-run-enabled KVM image. That fixture supplied no BusyBox gain, and its image differed from the minimal admission images lacking syscall test-run. [LK private-subprogram report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

On October 6 [8de8e4de](https://github.com/eunomia-bpf/ebpfos/commit/8de8e4de) repaired the opposite source-helper linkage mismatch: LLVM had internalized helpers, while their debug scopes still caused BTF_FUNC_GLOBAL. In the [whole callable-linkage report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-CALLABLE-LINKAGE.md), final debug visibility was made consistent with actual LLVM linkage, leaving exports global. All 120 targeted executable sections stayed identical; 73 roots cleared the first container category but reached another stock rejection. Every one of 790 emitted objects was freshly loaded; admissions remained 22 and 21 composed providers ran cleanly. This was a targeted rebuild with recorded control outcomes, not a fresh paired full compilation. Raw `results/v-container-6531-20261006.tar.gz`. Making every callable global is easy but loses static caller facts; making actual exports static changes the interface. Correct final visibility preserves actual source/LLVM linkage at metadata-remapping effort, with no code-quality or admission gain inferred. Inspect ELF FUNC and BTF global/static visibility together after the last helper/internalization pass.

On 2026-10-10 a new inline negative-control recipe internalized its syscall entry without retaining a public API list. Libbpf reported `program 'write_closure_driver' is static and not supported` before stock verification. Removing that unnecessary internalization kept the real entry global; the one-byte-buffer control then reached stock verification and rejected the four-byte INSL access at 16 processed instructions. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`, `short-buffer-static-entry-execution.log` and the final negative verifier log. The initial failure was not a verifier verdict.

The earlier [dedac4ba Step 19 record](https://github.com/eunomia-bpf/ebpfos/commit/dedac4bab9e6f28e6d656d5ec1c57e3d41b1b5ad), October 5 at 01:49 UTC, isolates the same LLVM/debug/BTF visibility mismatch on 824 frozen objects from 1,031 source roots. Names-only metadata changes admitted 160 versus 162 in control, losing `shmem_parse_monolithic` and `vfree`. Names plus actual ELF/LLVM visibility restored both and admitted `proc_pident_lookup`, ending at 163 with no control admission lost. That function's private `get_pid_task` body was unchanged; correct static BTF let stock checking use its actual caller context. [Whole Step 19 report](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-19-emit-valid-abi-parameter-descriptions-and-actual-function-visibility), [named per-function decisions](../history/data/i-import-abi-20261004.tar.gz.decisions-001.csv).

The full-cohort comparison diagnostically rewrote BTF parameter/linkage records while preserving non-BTF section payloads. Separate actual C++ LLVM compiler emission of `shmem_parse_monolithic` and an accepted-BTF execution fixture provided narrower product-path evidence. Real four-vCPU load batches used Clang/LLVM 18.1.3 and Linux 7.1.8 #3; the GCC-built #85 execution fixture was a different image. Raw: `results/i-import-abi-20261004/`. No composed BusyBox result, complete candidate closure or speed improvement followed. Today's compiler must emit coherent metadata directly; the old diagnostic editor is not a product implementation. [Recovered evidence and identities](../history/data/i-import-abi-20261004.tar.gz.md).

The [bounded handoff prototype](../../experiments/proto/archive/loops/continuation-bounded-handoffs/README.md),
2026-10-12, internalized its private helper but retained the entry's old debug
name/global locality. Four stock loads reject the resulting void-pointer global
call contract after seven instructions; no BPF case runs. Recreating metadata
with the actual local name/linkage admits all four ceilings and matches 7,844
source comparisons. Initial/final executable sections are identical. The
intervening C++ declaration build failure is retained. This restores a private
helper's actual boundary; the Linux step, reader and copy remain independently
checked globals. All three raw attempts and function/code CSVs are cited in
the prototype analysis.

The [separate caller/callee prototype](../experiments/proto/continuation-caller-callee/README.md),
October 12, clones source helpers with inherited ELF `GLOBAL HIDDEN` but global
BTF. The caller-context run admits and passes all 4,413 source comparisons;
its logs contain no named independent child checks. The report assertion
catches that missing boundary. Libbpf's restricted-visibility handling marks
these helpers static before verification. Resetting generated clones to
external/default visibility produces named independent caller and child
checks at unchanged limits. Executable sections and all case/read/call streams
are identical; separate one/sixteen work falls 653/724→633/704. The initial
controller link failure and the missing-check report failure remain compressed
with all three attempts. Raw BTF linkage alone did not establish the actual
loaded verification boundary; original native helper interfaces are retained.

## Root cause

The [November3 retained-runtime packaging repair](../../experiments/aot/runtime-rungs/retained-components/analysis.md#cross-unit-inlined-debug-scopes-2026-11-03)
repeats the linkage-scope problem with earlier cross-file inlining. Promoting a
selected private member through generic `RemapFunction` cloned a distinct
`DICompileUnit` reached by an inlined location without registering it in
`llvm.dbg.cu`. LLVM refused the actual full holder before emission. Reuse the
shared `rebaseDebugSubprogram` mapper for the linkage change: remap local
scopes while retaining original compile units, types and source owners.
Two real Clang compile units reproduce the old failure; the extended existing
host and matching Native1 KVM private-callee controls pass after the repair.
The complete retry also passes that holder's packaging and emits its BPF
object. Other holders and full runtime publication remain pending. No debug
stripping, member exclusion or runtime check is needed.

The [trace-event iterator prototype](../experiments/proto/archive/loops/trace-event-next-verified-steps/analysis.md)
repeats the diagnostic-helper metadata omission on October 13. Its inherited
read-only prototype cleanup preserves `probe_read` and the trace helper but
clears the newly retained `probe_write` function record. Native KVM passes;
libbpf reports `probe_write: missing .BTF.ext function info` / ENOENT for
both initial objects before verification. Preserving the writer's existing
C debug record repairs relocation. The final pair independently admits
step/group at 330/345 processed instructions and matches 12,576 compiled
comparisons against 6,288 separate native cases. Raw attempts
`results/proto-trace-event-next-20261013-01/`, `-02/` and `-03/` retain the
failure, successful repair and subsequent unsplit-control phase correction.
The metadata repair changes no source loop cut or memory contract; actual
typed-object admission and locking across live resumption remain open.

The [October 13 callback repair/CSV](../archive/experiments/u-imports/callback-debug-20261013.md)
finds a preparation counterpart: the compiler inlined Linux calls into a
callback before creating its debug scope. LLVM discarded their locations;
adding the scope later made 28 linked modules invalid. Creating the actual
caller scope and call-site location before inlining restores all 28 objects.
The source calls retain their inlined locations and the callback's two actual
parameters. Three original bodies gain named KVM checks; two objects
still stop later. Both scoped failures and 512 separate-native source-control
matches remain in `results/u-callback-debug-20261013/`. Matching metadata repairs
preparation; it supplies no pointer authority, loop bound or complete closure.

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) records the opposite diagnostic recurrence: changing the LRU writer to external LLVM linkage still leaves DWARF `SPFlagLocalToUnit` and static BTF. The first static-LRU attempt is excluded; existing `normalizeDebugLinkage` makes the actual final BTF global, and the full matrix independently validates the real LRU body before rejecting unmodeled publication at 13 processed instructions. No pointer writer executes. Raw `results/u-typed-pointer-stores-20261010.tar.gz`, `initial-static-lru-attempt/` and `global-matrix-complete-attempt/`; [actual identities, exclusions and verdicts](../archive/experiments/u-imports/typed-pointer-stores-20261010.md). A source linkage edit alone did not establish the independent-verification boundary.

Lowering introduced a callable definition after earlier extraction/finalization. Ordinary compiler retention did not ensure the loader-visible symbol and BTF linkage matched that definition. The divergent component and per-function recipes exposed the missing late compiler step. [Archived finalizer design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Inlining every helper removes relocation but duplicates arithmetic and can enlarge frames/verification. Making helpers public supplies symbols but changes independent stock verification and loses caller facts. A late LLVM finalizer preserves private caller-context checking, actual ABI descriptions and instructions with modest build effort. Repairing emitted objects would bypass the product compiler's responsibilities. Finalization improves loadability, not pointer authority or measured call cost. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md), [today's design](../../docs/design.md)

## Decision and rule location

The historical recipes used the same C++ finalizer after the last helper-producing pass. Today's [design](../../docs/design.md) assigns object emission to LLVM and forbids post-emission bytecode repair. Complete helper ABI coverage and source-object admission remain open. [Implementation plan](../../docs/implementation.md)

## Notice it early

Inspect the actual relocation target and FUNC symbols when libbpf reports absent text. Exercise a real helper-producing pass through the frozen production order; compare executable sections and retain the next stock failure. [LK reports](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

For an independently checked control, inspect final debug locality and `BTF_FUNC_GLOBAL` together with the named validation log. Do not credit a static fallback as a successful global contract. [Corrected LRU control](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## Related lessons

[Named global attribution](global-verification-attribution.md), [extracted definitions](extracted-global-definition.md), [physical void result BTF](physical-void-result-btf.md), [typed-store read facts](typed-store-read-facts.md).

The retained [October 2 debug-linkage replay](../history/data/p-ir-debug-linkage-20261002.tar.gz.md) captures the earlier metadata form of this problem: entry-root internalization left a global debug subprogram until LLVM metadata remapping made it local. The saved BTF tables agree with the prior text-edited objects, and retained current/prior code disassemblies compare equal. The timer and xfrm KVM loads nevertheless reject scalar-base access and an infinite source retry loop. Correct LLVM/debug/BTF linkage removes a metadata inconsistency without establishing admission, execution or preservation of all metadata; the historical arena route remains retired. This archive review reran no compiler or guest.

The earlier retained [timer-root comparison](../history/data/p-timer-root-20261002.tar.gz.md) separates the verification consequences of actual global/static BTF linkage. Its global-object guest rejects nullable memory at the first source field; the separately documented static peer accepts that caller map-value access, then rejects the nested pointer as scalar. Saved text-comparison statements describe equal instructions, not a new byte comparison in this data review. Linkage can preserve a caller fact across a call without inventing the stored pointer's type, lifetime or synchronization; no timer body admits or executes. The synthetic arena route remains historical.

## IRQ resources across real helper calls, 2026-10-12

The [IRQ leaf report/CSV](../../experiments/p-asm-files/irq-exports-20261012.md)
retains `results/p-irq-exports-20261012/`: a three-subprogram KVM family
admits and matches 1,024 separate native/eBPF IF/data records; missing
restoration rejects at main exit. Stock `mark_stack_slot_irq_flag` uses
`bpf_func(env, reg)`, so a static callee can acquire into its caller's actual
stack slot. The slot becomes opaque `STACK_IRQ_FLAG`; its full word cannot
be loaded as an ordinary scalar. Independently checked global save/restore
bodies still need an actual stack-token contract. Keep their source linkage
and formal interface rather than internalizing public exports for admission.
Both original exports reach codegen; WK admission remains pending. The CLI
recipe stores the complete snapshot before CLI, whereas source stores after;
its stock private, opaque stack-slot restriction keeps that intermediate
store unobservable. No arbitrary flags-buffer or interrupt-interleaving
equivalence is claimed.

The [variable GS operand control/CSV](../archive/experiments/u-imports/variable-cpu-addresses-20261012.md)
first lost its reader's `DISubprogram` when the test builder replaced the
function body with `Function::deleteBody`. Libbpf refused missing `.BTF.ext`
function information before verifier admission or execution. Saving and
restoring that function record and assigning its instruction locations fixes
the generated source; 1,024 separate-native records then match. Keep the
initial preparation refusal separate from the later verifier verdicts.

The [sized-buffer driver controls/CSV](../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) distinguish original LLVM symbols from encoded `__wk_btf_...` debug/BTF names. The first host assertion searched LLVM for the BTF name; a second retained renumbered header debug IDs. Both are preserved host comparison failures, not compiler or guest failures; the corrected comparison retains all executable body instructions. The separate-native runner uses the actual encoded verifier root name.

## Group names changed after description emission, 2026-10-12

The first [output-store prototype](../../experiments/proto/archive/loops/continuation-output-store/README.md)
created two sixteen-step groups with the same temporary name, emitted their
`DISubprogram` descriptions, then renamed their ELF functions. Both BTF names
remained `parser_group_16`, with different 344/272-byte record bounds and the
same separate eight-byte output argument. Both groups received independent
stock checks and all 2,496 initial Linux comparisons passed, but the report
refused the ambiguous function names. This is an observed description/report
mismatch, not a failed verifier load or an observed wrong pointer bound.

Passing the final group name to the builder before emitting descriptions
repairs BTF naming. A fresh native/BPF KVM run has identical function bodies,
case and re-entry rows, complete read/store/call streams and verifier work.
The final report identifies both groups separately and retains the original
assertion. Its unrelated first extraction shadowed parsed command arguments;
that host error was repaired from the same raw output without another guest.
Raw `results/proto-continuation-output-store-20261012-{01,02}/` and the adjacent
attempts CSV preserve both stages. Name functions before recording their
interfaces, and read actual ELF/BTF/log names when attributing checks.

## A global shared its BPF section name, 2026-10-12

Attempt 04 of the [caller-local output prototype](../experiments/proto/archive/loops/continuation-caller-local-output/analysis.md)
passes LLVM verification but BPF assembly rejects `char license[]` in section
`license`: “symbol 'license' is already defined” and “license changed binding
to STB_GLOBAL”. No guest runs. Naming the actual global `parser_license` while
retaining the required `license` section repairs emission; attempt 05 admits
all four forms and executes the separate-native comparison. This is an ELF
symbol/section collision, not a verifier rejection. The archived failing
object command and final frozen source preserve that distinction.

## Internalization erased a checked reader's entry contract, 2026-10-14

The [RT segmented-list group/CSV](../archive/experiments/rt-component-runtime/segcblist-group-analysis.md)
first internalizes every non-exported function. This includes a generated
read-only helper with an untrusted BTF argument. Two focused KVM loads reject
a reloaded list tail's following dereference after 180 processed instructions;
the newer type pass alone reaches the same stop. No component request runs.
Keeping Linux members static is useful for their actual caller context, but
that does not justify making independently checked readers static too.

The C++ context packager now retains the compiler's checked-reader globals
alongside the requested exports. The verifier checks each reader independently;
source provider and runtime executable sections match the rejected baseline.
The final separate native/eBPF KVM histories match through eight held switches
and eight partial publication reversals. Raw attempts
`results/rt-segcblist-group-20261014-{02,03,05}/` retain the failed and successful
boundaries. This preserves an existing read-only interface, granting no stored
pointer write authority, new lifetime or general pointer-storage proof.

## Independent scalar computations in a complete component, October 14

[RT's high-resolution timer group/CSV](../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md)
records that making every source helper static repeats a bit-scan branch tree
inside its loop. Two KVM loads hit 8,193 jumps before source execution. The
retained recipe also lacks the current source-proven bitmap progress rule;
applying scalar outlining alone does not fix that loop stop. The runner now
uses the existing bitmap rule and the existing scalar-calculation outliner.
The C++ context packager retains public memory-free scalar computations as
globals, together with checked readers. Their all-input checks grant no pointer
authority; source timer functions remain static. Host controls keep memory or
pointer computations in caller context and preserve reader tags. Both prior
fair component executables remain unchanged.

A later load completes its source checks but returns ENOSPC as its rotating
16 MiB verbose diagnostic buffer fills. Compact level-one output permits the
unchanged BPF objects to load and execute in the separate native/eBPF pair.
It retains only the last global success name: count visible names honestly,
keep the full-log attempt's reader/two scalar successes separate, and do not
credit its failed load with a program handle or execution. Final scope is
private timer state, with 144 requests/eight switches and zero failures each.

## A private hold callback lost its return bound, October 14

The [real BusyBox entry switch/CSVs](../archive/experiments/rt-component-runtime/rseq-entry/switch-analysis.md)
repeats the context problem for compiler-generated private loop helpers.
Two KVM loads refuse after71 processed instructions because the outer bpf_loop
callback calls an independently checked global whose result is not bounded
to0..1. Atomic polling alone leaves the same refusal. Applying the existing
context packager and subprogram finalizer makes the generated private helper
static, retaining the original Linux entry as an independently checked global.
Both source objects then verify at387/388 processed instructions and execute
in eight real-entry switches. Raw attempts03/04 remain failures, attempt05
stops on a missing negative-control BTF symbol before registration, and the
final06 pair supplies execution evidence. This changes packaging, not verifier
semantics, and does not justify internalizing checked readers or public roots.

## Preserve the interface until its read ABI is formed, October15

The [RT original-member step/CSVs](../archive/experiments/rt-component-runtime/native-entry/anon-member-analysis.md) makes a diagnostic copy private before the common read/argument ABI pass. LLVM removes its constant Boolean formal; the original interface description no longer matches, and a scalar dereference at88 rejects after192 processed instructions in run03. Keeping the copy visible through that pass retains its two-formal source description; the existing final context pass then makes it a static member with real ELF FUNC and BTF records. Both final left callers admit at6121/6132 under the unchanged1000000 budget, and a right unobserved direct member stays804. The private helper receives its actual caller context, not a guessed standalone pointer contract. No new pointer trust or source guard is added. Raw results/rt-busybox-anon-member-20261015-03/ and -04/ retain both stages; original source/authority tables stay exact, while the observation code intentionally changes the left executable. This is diagnostic staging, not a new WK admission.

## Call-cost private helpers, 2026-10-15

The [21-body call-cost study](../experiments/proto/archive/performance/admitted-call-cost/README.md)
repeats the linkage mismatch: private LLVM helpers without local debug scope
receive independent global checking with a nullable frame. Attempt 07 admits 15
forms and rejects 37 at frame access, including the budget error path. Emit
`SPFlagLocalToUnit` for the actual private helpers; keep global frame entries'
explicit NULL guards. Attempt 09 then admits all 52, followed by 156 timed loads
and zero differential errors. This changes the stated checking boundary, not
verifier semantics or limits. Raw `results/proto-admitted-call-cost-20261015-01/`
retains both sets of objects/logs and the exact source recipes. The two guarded
input objects still contain NULL checks, but their loaded JIT instructions
match the plain forms except the return-jump displacement; this fixture does
not establish a price for a surviving runtime NULL check.

The [October16 scheduler class/CSVs](../archive/experiments/u-imports/unit-local-functions-20261016/analysis.md) repeats the visibility distinction across independently compiled units. Strong generated storage-call helpers share a symbol despite belonging to different units; merging them could discard different captured constants or caller contracts. Mark compiler implementation roles and namespace those definitions before linking, while retaining external LLVM/global BTF linkage, NoInline, all bodies and parameter tags. Original exports and native declarations keep their names. Twelve symbol controls, two production-linker pairs and72 existing storage controls pass. All33 measured duplicate refusals advance to a missing sched_balance_rq BTF binding in KVM;0 named admissions or real-entry executions are claimed. This is symbol scope, not permission to internalize independently checked functions.

The [October31 IMAGE packager refresh](../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
finds valid physical BTF and a direct component entry, but the shared KVM
fixture still requests the legacy caller name. Loading stops with ENOENT
before JIT execution. The fixture now reads the actual emitted ELF entry
through the same reader used by AOT packaging, for every object. Direct and
legacy host controls and matching-minimal native/AOT KVM comparisons pass.
Physical BTF without source DI does not recover a C pointee contract.

The rung3 Native36/AOT46 boot exposes the extended-index version of this
trap: a compiler-created helper has exported code and a relocation, but
ELF section movement leaves its symbol on the emptied old section.
Classify ordinary references from encoded st_shndx, then remap their
resolved indices, including newly added symbols above SHN_LORESERVE.
The existing helper-chain regression now exercises this range. Nine
focused checks pass; AOT47 advances to a later virtqueue_add boot fault,
so complete B remains failed. [Rung3 evidence](../../experiments/aot/a3d/rung3/analysis.md).
