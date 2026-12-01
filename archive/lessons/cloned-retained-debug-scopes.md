# Cloned retained debug variables still belonged to the original function

STORAGE's [original-allocation controls](../../experiments/p-compiler/storage-symbols/analysis.md)
exposed the same ownership loss for function statics. Replacing a function's
debug linkage left its static variable under the old subprogram; DWARF emitted
an empty function scope. The BPF frontend lacked the native variable linkage,
so source matching failed and exchanged compiler suffixes bound wrong data.
The common native producer now rebases the static's C scope together with the
function. The shared storage matcher resolves names as a batch and retains
its declaration and unique-allocation checks. Weighted native/runtime/AOT
KVM comparisons pass; the unweighted XOR fixture had masked the swap.
Raw failures and repaired controls remain under `results/storage-symbols/`.

EXTRACT's W2 preparation repeats the ownership problem in constant-formal
metadata. Copying an imported function's metadata nodes directly can leave
global or callback operands in the original module. IR verification accepted
the cut, but BitcodeWriter crashed. Remap these nodes through the same value
map and materializer as instruction operands, following the new function and
global references until both worklists are complete. The recorded crash and
its repaired serialization are in `results/extract/extractor-crash.log` and
`results/extract/extractor-crash-repair.log`. Global and callback constant
formals now have extraction, serialization and unchanged-body controls. The
bounded compilation replay preserves completed groups if a later group fails.

The October27 [P scope-record repair/CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/scope-metadata-repair/analysis.md)
finds the same function-replacement boundary dropping non-debug metadata:
`copyAttributesFrom` does not copy `ebpfos.verifier.scope`. Scalar argument
blocks and address-word interfaces preserved source ABI records while losing
the scope record. Copy that exact record at both replacements of the existing body,
including empty or invalid records; absent metadata must stay absent. Paired
controls reproduce both losses. The compiled-unit replay checks both frozen
lists and compares bitcode after removing only scope metadata; complete
compiler replays cover the omissions that arise only later in preparation.
These are metadata and compiler diagnostics, not verifier admissions or
in-place bindings. An early replay skipped x86 inputs because the pass is BPF
only; explicit diagnostic retargeting now records that distinction and does
not claim a complete compiler replay.

The [October 20 WK witnessed-call fixture/CSV](../experiments/eval/witnessed-pure-20261020/analysis.md)
repeats this during separate caller/body compilation: deleting a definition
also clears its source/transport metadata, while reusing definition-only
`AllCallsDescribed` on a declaration invalidates debug info. The fixture
preserves those records and creates a prototyped declaration scope. Typed
imports still refuse the one incomplete source contract; no check is bypassed.

Cloning a function while retaining local-variable tuples from its original debug scope can crash LLVM's debug emitter. The instruction clone is valid, but its retained metadata still describes a foreign owner.

The [October 20 SHA layout migration](../archive/experiments/rt-component-runtime/sha-init/layout-analysis.md)
exposes the same metadata-graph obligation in a retained source contract.
Relayout updated the instruction debug type while a distinct
`ebpfos.source.value-abi` record still named the old layout; the typed import
checker correctly refused the new caller. Tail and value relayout now map
all function metadata and reconcile only complete structurally identical
copies of the old source type, preserving qualifiers and annotations. Actual
SHA KVM publication passes with the new caller and the old caller refuses;
six host controls separately cover tail/reordered layouts and native values.
This repairs compiler metadata, without weakening source contracts or the
verifier. Raw failed and repaired attempts are cited in that analysis.

The [active October 13 adoption readback/CSV](../history/wk-runs/wk-20261013T184705Z-callback-metadata-adoption.md)
records all seven prior DWARF crashes returning codegen exit 0 in the frozen
full batch, including `tnum_sbin` and both VGA functions. This
confirms observed emitter recovery after the paired metadata repair without
claiming recovered admission before KVM or isolated attribution of the new
compiler context.

The [returning-step check](../archive/experiments/u-imports/returning-steps-20261012.md)
recurs on 2026-10-12 with an added continuation parameter. Newly described
parameters initially had no retained variables/debug values; BTF rejected
unnamed arguments. Adding names alone then dropped existing argument
contracts: the bitmap step rejected nullable pointer arithmetic and the
allocator step rejected an incomplete pointee. The final compiler retains
parameter descriptions and merges their existing annotations at unchanged
argument indices, including artificial formals introduced by ABI lowering.
Both steps and groups then load with their real read helpers on the same L1
image. These are finite implementation admissions, not completed source calls;
no new nullability assumption or field annotation is introduced.
When merging descriptions, BTF tag tuples are ordinary metadata nodes;
LLVM18's typed DINodeArray iterator asserts on them. Read the tuple's raw
operands instead. The final four core objects retain their tested bytes.

The [October 13 joined compiler readback/CSVs](../history/wk-runs/wk-20261013T084455Z-compile-context.md)
retains a related emitter failure in `check_fastcall_stack_contract`: codegen
exits −11 with `DIE::getUnitDie` and `DwarfDebug::finalizeModuleInfo` frames.
This locates the failing emitter phase, not the producer of bad metadata or
a causal commit. Keep the exact failed command and stack; no retry or debug
stripping is credited as compilation. Forty-nine host reporting controls
normalize the crash separately from semantic LLVM errors; the active batch's
compiler, instructions and verifier remain unchanged.

The [completed October 13 load preparation/CSVs](../history/wk-runs/wk-20261013T084455Z-load-preparation.md)
exposes 28 linked `refine` aborts after successful own-body compilation. LLVM
reports that an inlinable call in a function with debug info lacks a `!dbg`
location; the logs also identify bounded-loop callback refinement. This is
phase-based U triage, not an isolated causal commit or established bad metadata
producer. Retain the full diagnostics and label these unchecked preparation
failures separately from verifier rejection. Fifty-one host reporting controls
pass; the active compiler and image stay fixed, with no debug stripping or retry.

The [next joined compilation/CSV](../history/wk-runs/wk-20261013T140427Z-compile-delta.md)
recurs in seven original bodies: `bpf_mprog_pos_after`, `bpf_mprog_pos_before`,
`copy_map_value`, `swiotlb_init_io_tlb_pool`, `tnum_sbin`, `vgacon_adjust_height`
and `vgacon_do_font_op`. Each actual `llc-18` stage log returns −11 and retains
DWARF-finalization frames. Named comparison and archived stage-log readback
verify these compilation losses; only `tnum_sbin` had prior own-body/closure
admission. The producer and causal commit remain unisolated. Preserve the full
failed diagnostics and route emitter triage to WK; no debug stripping or retry
counts as compilation, and the active batch stays fixed.

The [seven-body callback repair/CSV](../history/wk-runs/wk-20261013T140427Z-callback-metadata.md)
locates this recurrence in callback-wrapper parameter selection. Saved stage
outputs already retain physical ABI formals without debug intrinsics; the
callback pass ignores those and synthesizes duplicate descriptions in the same
source scope. Reuse the retained formal when the intrinsic lookup is empty,
keeping its type and annotations. Seven paired host controls change codegen
from −11 to zero, retain BTF/BTF.ext and preserve executable IR. Their frozen
19-file project include graphs differ only in the parameter-selection patch.
This identifies the U callback producer, not the first causal regression commit
or recovered admission. The active batch remains fixed; KVM is pending.
The failed control setup also shows that pass JSON reports on stdout cannot
share the bitcode stream: keep stage output files separate. Follow the actual
function's `!dbg` scope rather than assume its BTF debug name is unencoded.
Both failed readbacks remain beside the successful controls, with no guest.

## What happened

The [October22 short-loop fixtures/CSV](../experiments/p-asm-files/short-source-loops-20261022/analysis.md) repeat incomplete entry metadata after normal caller ABI lowering changes an unused context parameter to an integer. A separate test entry calls that unused parameter with zero, supplies its own named pointer parameter, and reuses the existing BTF function naming helper after renaming the generated caller. Initial ABI/BTF refusals are retained separately; they establish no kernel-function execution. The final separate KVM runs compare 4,096 cases for each unchanged Linux body.

On 2026-10-05, a51b063a diagnosed LLVM 18.1.3 DwarfDebug::endFunctionImpl crashes in tlb_flush_mmu and create_init_stack_vma after a boot-feature fold. Foreign retained scopes changed the scope vector while LLVM iterated it. Remapping tuples to the clone preserved local variables, labels, locations and BTF; 08be9d61 separately preserved source metadata during ABI scope repair. Both roots then emitted and failed later stock KVM checks, zero admissions. The incremental repaired census was 871/146 ordinary admissions, reusing 1,029 earlier rows; its sole new admission was probe-only and source-bearing admissions fell 79→77. Raw: results/q-feature-effect-canonical-20261004/repaired-two/. [Complete debug-scope census record](https://github.com/eunomia-bpf/ebpfos/blob/a51b063a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [ABI metadata follow-up](https://github.com/eunomia-bpf/ebpfos/commit/08be9d61).

The [recovered October 4 Q archive](https://github.com/eunomia-bpf/ebpfos/blob/ab192b244a23d8665d483afd9e0b6d01bfef969b/docs/history/data/q-feature-effect-canonical-20261004.tar.gz.md) separates the initial feature-only census from the two repaired loads. All 1,031 rows in each named table agree on stage outcomes except these two roots: compilation recovers 869→871, admissions stay 146. The other 1,029 outcomes are reused, so this is an incremental repaired census. The [guest extract](../history/data/q-feature-effect-canonical-20261004.tar.gz.guest-and-attempts.csv) identifies the actual later failures: stock denial of `flush_tlb_mm_range` for `tlb_flush_mmu`, and libbpf's bad `__tracepoint_mmap_lock_start_locking` map relocation for `create_init_stack_vma`. Completed cases precede the init-exit panic; neither a repaired host build nor the terminal guest marker establishes source execution.

## Root cause

The dated record locates retained tuple ownership, not source instruction semantics. Inference: cloning instructions without their complete metadata ownership graph deferred the defect to codegen. [Complete debug-scope census record](https://github.com/eunomia-bpf/ebpfos/blob/a51b063a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [ABI metadata follow-up](https://github.com/eunomia-bpf/ebpfos/commit/08be9d61).

## Options and trade-offs

Remapping retained nodes at the LLVM clone preserves source and type information with compiler effort. The [October20 CRC component/CSV](../experiments/eval/git-crc-agent-20261020/analysis.md) repeats this when an already-internal loop helper retains a public debug scope: libbpf drops its unmatched global FUNC and emits function-info type ID zero. Applying the existing scope normalizer after context internalization preserves instruction bytes and exposes subsequent pointer/loop failures honestly. Deleting all metadata can diagnose the crash but does not yield the required typed object. A textual-IR retry was discarded. Correct cloning leaves the stock verifier and source operations intact and fits today's typed compiled functions. The repaired objects gained no admission, and the mixed incremental census supplies no performance claim. [Complete debug-scope census record](https://github.com/eunomia-bpf/ebpfos/blob/a51b063a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [ABI metadata follow-up](https://github.com/eunomia-bpf/ebpfos/commit/08be9d61).

## Decision and rule location

The entry-inline/ABI scope repairs kept source descriptions with their cloned owner. [Design Compilation](../../docs/design.md) assigns emission to LLVM; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest build failures and measured scope. The crash was repaired; full faithful source admission remains **open**. [Complete debug-scope census record](https://github.com/eunomia-bpf/ebpfos/blob/a51b063a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [ABI metadata follow-up](https://github.com/eunomia-bpf/ebpfos/commit/08be9d61).

## Notice it early

Compare the retained tuple's direct and lexical-block owners before emission. The complete [a51b063a C++ repair and regression](https://github.com/eunomia-bpf/ebpfos/commit/a51b063a) remaps local/label owners and checks actual BTF emission. The saved [executable comparison](../history/data/q-feature-effect-canonical-20261004.tar.gz.executable-comparison.csv) reports equal executable bytes against a metadata-free diagnostic for both roots; that comparison cannot make the metadata-free object a typed loadable control. These are retained historical observations, not a new compiler run.

Test direct and lexical-block retained scopes, labels and type nodes through actual debug/BTF emission after cloning and inlining. Distinguish a metadata-free diagnostic from a loadable typed output. [Complete debug-scope census record](https://github.com/eunomia-bpf/ebpfos/blob/a51b063a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [ABI metadata follow-up](https://github.com/eunomia-bpf/ebpfos/commit/08be9d61).

## Outlined predicate scope ownership

The current source transformation is [3061e803](https://github.com/eunomia-bpf/ebpfos/commit/3061e803)'s [immutable record predicate lowering](immutable-record-sentinel-predicates.md); its debug repair is an instance of this metadata-ownership trap, not a separate admission route.

On 2026-10-10, replacing only the subprogram and instruction locations of an LLVM CodeExtractor predicate left inlined variables and loop locations owned by its earlier scope. LLVM verification rejected the ACPI extraction. The existing `rebaseDebugSubprogram` remaps the full ownership graph and preserves the source debug inventory with the physical helper prototype. Bare-IR host controls also exposed a missing Debug Info Version flag; generating that flag keeps the new prototype from being discarded on re-read. Final host checks retain metadata and are idempotent; the real KVM control independently admits its outlined predicate. Evidence: `results/v-acpi-regression-20261010.tar.gz`, `outline-retry-0.log`, `record-test-outlining/fixed-object.log`, `record-test-final/` and `differential-complete/stock-verifier.log`; [analysis and CSV](../../experiments/v-verifier/ACPI-REGRESSION-20261010.md).

The [finite-recursion follow-up/CSV](../experiments/p-asm-files/finite-recursion-20261020/analysis.md) hits both wrong-owner locations and an unlisted compile unit when LLVM prunes a cloned body. Use local-change metadata mapping, then rebase retained original and cloned locations into one private subprogram while preserving compile-unit identity. LLVM verifies the full prepared image and final objects retain BTF;17 recursion refusals move to later stops, with no admission gain. Initial failures remain in `results/p-recursion-20261020/`.

## SHA diagnostic compile-unit identity

On 2026-10-10, [a265c896](https://github.com/eunomia-bpf/ebpfos/commit/a265c896)'s
generic LLVM `MapMetadata` used to internalize the SHA diagnostic
cloned a `DICompileUnit` outside `llvm.dbg.cu`. `llc-18` reported
`DICompileUnit not listed in llvm.dbg.cu` and discarded all debug/BTF even
though the earlier `opt -passes=verify` invocation returned zero. Its two
metadata-free KVM loads did not test typed contracts. Using the existing
`normalizeDebugLinkage` preserves compile-unit/type identity while rebasing
local scopes. Final objects retain BTF, report static root linkage and admit
in canonical stock KVM; the original-source differential matches 256 cases.
The global object remains rejected by the instruction limit. Require actual
emitted metadata and distinguish static execution from independent globals.
[Analysis/CSV](../archive/experiments/u-imports/sha-source-control-20261010.md),
raw `results/u-sha-source-control-20261010.tar.gz`: `static-1-build-final.log`,
`debug-scope-payloads/`, `stock-btf/`.

The first input also lacked the direct call's debug location; later cloning
the compile unit was a separate remaining metadata defect. The final static
objects retain the typed source inventory and expose the actual encoded BTF
name. Their one/two-block admissions and execution do not turn the two
earlier metadata-free admissions into typed controls, or make the original
global pass. Preserve the real compile-unit graph and emitted BTF rather
than rely on an earlier IR verifier return code. This keeps source fidelity
at metadata-repair effort without changing stock verification; no runtime
speed was measured. [Complete attempts and final build](../archive/experiments/u-imports/sha-source-control-20261010.md).

## Related lessons

[Immutable record predicates](immutable-record-sentinel-predicates.md), [debug fragments](debug-fragment-whole-variable.md), [physical result prototypes](physical-void-result-btf.md), [complete debug graphs](recursive-debug-graph-construction.md).

## Fixed-field branch clones

The 2026-10-10 typed-store diagnostic's `CloneBasicBlock` followed by general
`RemapInstruction` cloned a subprogram/compile-unit graph while the new blocks
remained in their original function. LLVM verification rejected foreign debug
ownership. `RF_NoModuleLevelChanges` retains the original metadata graph when
only local instruction operands change. The repair keeps BTF/source metadata;
the real LRU writer admits and matches 64 native snapshots. A later independent
NULL-destination counterexample stops model rollout. [Analysis/CSV](../archive/experiments/u-imports/typed-store-source-views-20261010.md);
raw `results/u-modeled-store-20261010/field-source-prepare.log` and
`field-source-retry.log`. No metadata deletion or verifier-budget change.


The [October 5 returned-import archive](../history/data/lk-import-returned-20261005.tar.gz.md) adds a parameter-ownership instance. Unoptimized producers already supplied formal variables through debug intrinsics or records without listing them in `retainedNodes`. Synthesizing a second variable for the same parameter left an unattached DWARF DIE; host Clang and BPF llc crashed in `DIE::getUnitDie`/`DwarfDebug::finalizeModuleInfo`. [Failed attempts](../history/data/lk-import-returned-20261005.tar.gz.host-attempts.csv) preserve failures with call-site emission disabled and provider linking omitted, so neither option repaired the metadata defect. [d3d7c33ae](https://github.com/eunomia-bpf/ebpfos/commit/d3d7c33aec5b5fb56a3acaa4a428fe5882119e99) retains the existing named parameter variables from both producer representations before synthesizing absent ones. Final controls preserve BTF prototypes, equal intrinsic/record objects and repeat finalization; successful guest scalar-fixture execution remains separately scoped. Stripping debug in the old host wrong-result oracle was a diagnostic workaround, not a faithful typed product repair.

## Allocation diagnostic linkage, 2026-10-11

The [allocation-order boundary prototype](../experiments/proto/archive/native-abi/zone-order-call-boundary/analysis.md)
reencountered this graph-ownership trap when changing only a diagnostic
root's linkage. Replacing all uses of its permanent `DISubprogram` asserted
`Expected temporary/replaceable node`; assigning a pointer directly to the
metadata tracking reference then failed compilation. After using the
reference's `reset`, general `MapMetadata` again cloned a compile unit outside
`llvm.dbg.cu`; module verification rejected it. All three host attempts are
retained and ran no guest.

The final C++ transformer creates a distinct local-to-unit subprogram, maps
each existing compile unit to itself, remaps retained nodes and the full
function's local scopes, and retains the remaining source/type metadata.
LLVM verification and actual BTF emission complete: roots have the intended
global/static FUNC linkage, and their first four emitted bodies are equal.
One canonical stock KVM run makes five loads, admitting two in caller context;
neither global root admits, and no entry executes. Repairing debug ownership
is separate from establishing the source contract or admission.
[Attempts CSV](../experiments/proto/archive/native-abi/zone-order-call-boundary/attempts.csv),
raw `results/proto-zone-order-call-boundary-20261011/`, including the failed
`2-shape.log.gz`, `retry/shape-build.log.gz`, `final/2-shape.log.gz` and successful
`final-corrected/` build/load output.

## New loop-step ABI and call locations, 2026-10-11

The [bitmap cut prototype](../../experiments/proto/bitmap-loop-step/analysis.md)
clones a two-argument/i32-return source body into a four-argument/i64-return
step. Its first LLVM-verifier attempt retained loop metadata with locations
owned by the original subprogram and cleared locations on copied calls.
After repairing those, a separate attempt still omitted locations on the new
four-call wrapper. Both host failures precede every guest; they are not stock
verifier rejections or negative admission results.

The diagnostic now gives the physical step ABI four retained named parameters,
assigns copied/new calls to their own diagnostic scopes, and removes loop
metadata only after removing the corresponding backedge. Original source
inventory remains in the selected raw input. It deliberately describes the
new ABI rather than pretending its formal arguments are the original source
formals. This is prototype metadata preparation, not a product source-scope
preservation or write-authority scheme. Full product cloning still needs the
complete source ownership graph described above.

Raw: `results/proto-bitmap-loop-step-20261011/attempt-2/` and `attempt-3/`;
[attempts](../../experiments/proto/bitmap-loop-step/attempts.csv) separate
LLVM host rc 9 from final KVM outcomes. The earlier missing-header/enum-spelling
build failure is retained separately. A valid instruction clone or a new
subprogram alone does not repair every call and loop-location owner.

The [copy-nullability ordering control/CSV](../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) replaces an inline assembly call with its real bound register variant. The first direct calls omit `!dbg`, so LLVM rejects all three controls: `inlinable function call in a function with debug info must have a !dbg location`. Assigning the caller’s source scope fixes this host metadata error; 29 final controls pass. Raw `results/v-copy-nonnull-order-20261012/before-direct-call-debug-*` preserves the input and failures, separate from the completed native differential.

The [returning-call compiler/CSV](../archive/experiments/u-imports/returning-calls-20261012.md)
exposes a physical-prototype recurrence: joining independently lowered caller
and callee units mixed a scalar-tail call with the callee's original pointer
interface. Preparation failed before KVM. Joining their actual source bodies
before lowering keeps the physical ABI consistent. Private inferred non-null
tags also require every emitted caller's grounded proof; they survive cloning
as checked BTF contracts, are withdrawn for a new unproved caller, and add no
LLVM assumption. A real later NULL caller rejects in L1. Raw
`results/u-returning-calls-20261012/` retains the failed preparation and loads.

The [scalar-step group/CSV](../archive/experiments/u-imports/scalar-loop-steps-20261013.md)
recurs when outlining arithmetic from a generated callback. Its function has
BTF debug information, while its cloned arithmetic has no instruction source
location. Copying that missing location onto the new direct calls produces
LLVM's same `inlinable function call ... must have a !dbg location` rejection.
The compiler now falls back to the caller's own scope when the arithmetic has
no location. The final named last-bit admission and a location-stripped host
control verify that repair; the failed module and compiler diagnostics remain
compressed in raw. This changes debug metadata, no pointer or budget contract.

The [scheduler priority-loop prototype](../experiments/proto/archive/performance/sched-priority-loop-cost/analysis.md) repeats the callback-scope trap on October15: an inserted direct callback call has no location, so InlineFunction leaves cloned argument variables without an inlined-at owner and LLVM reports conflicting debug arguments. Preserve the original call location, or construct a location in the actual caller subprogram when the generated helper call has none, before cloning. LLVM verification and normal BPF emission/load then pass without stripping metadata. The rejected host form, corrected C++ source, shape controls and exact-object replay remain under results/proto-sched-priority-loop-cost-20261015-01/.

The October16 [runtime allocation diagnostic](../../experiments/rt-live/direct-storage-analysis.md)
finds a related source-unit registration failure: a generated leaf reads an
internal global owned by another compile unit. Cloned debug scopes refer to
that CU, but it is absent from `llvm.dbg.cu`; LLVM verification refuses before
emission. The scalar test driver now registers all referenced source CUs,
without deleting metadata or changing instructions. Five mixed-CU host
comparisons pass within1,572 total pairs. The later KVM probe stops separately
at its incompatible fixed context result write, executes zero reads, and is not an
admission recovery claim. The first CU error remains raw.


The October16 [erased callback export](../experiments/p-asm-files/native-erased-callbacks-20261016/analysis.md) repeats the unlocated-call failure after stripping cloned debug information and assigning a new native scope. Give cloned instructions that generated scope's location, and remove the old logical signature/constant-map metadata from the newly projected entry. The compressed initial rejection and final normalized-position controls are retained in the cited raw run.

The [2026-10-17 ABI replacement/CSVs](../../experiments/p-asm-files/code-address-abi-20261017/analysis.md) also needs the generated inline call's debug location to belong to its new subprogram scope; the initial omitted location produced LLVM wrong-subprogram/conflicting-argument diagnostics during development. Those initial terminal diagnostics were not captured as raw files and supply no independent negative-control credit. The corrected16-control family passes LLVM verification and BTF emission, retaining unaffected formal annotations in their physical owner. Native-entry definitions remain excluded from this compiled-body ABI change.

The [October17 chosen-process agent loop](../../experiments/eval/agent-evolution/analysis.md) initially inlines original/proposed source bodies into one router without call-site debug locations. LLVM rejects foreign subprogram attachments and conflicting argument variables. Giving each inlining call its real caller location retains the distinct source scopes and emits valid BTF;no debug stripping is used. Two routed graphs then load in real KVM. Complete source/native-layout checks precede inlining,and the checked final tool reproduces the exact executed ELF bytes. The failed source and LLVM diagnostics remain under `results/wk-agent-evolution-20261017T072943Z/`;[actual attempts](../../experiments/eval/agent-evolution/attempts.csv) keep host rejection separate from later runtime eligibility.

RT sleeping-frame follow-up (2026-10-17): a callable ELF wrapper can inherit its inlined zero-argument callee DISubprogram, so pahole omits the wrapper FUNC even when the physical wrapper still accepts an unused register frame. Recover the missing interface from the retained actual homogeneous table VAR/FUNC_PROTO only after checking live ELF cell, physical ABI and unused pointer arguments; append IDs without changing existing types/flags. Table metadata alone grants no admission or activation. The paired cold/actual-frame evidence is in `experiments/rt-live/task-sleeping-analysis.md`. The [October25 scheduler/file composition](../archive/experiments/rt-linking/scheduler-file-20261025/analysis.md) repeats the missing-FUNC stop when reusing a file-only image: selecting its actual syscall-table callable type is an image prerequisite, not permission to bind an unchecked target.


The October19 [variadic boundary follow-on/CSVs](../experiments/p-asm-files/variadic-bindings-20261019/analysis.md) retains distinct clone scope objects but still loses four original native FUNC records:the private va_state prototype and the genuine C prototype share the same DWARF function name. Native ELF instructions remain present. Rebase the disposable clone’s debug name,linkage and retained variables before changing its ABI. Allfour complete original graphs return;all114 prior interface graphs/flags retain,and137 native bodies are byte-identical. Sixteen family controls and12,288 KVM return/store pairs pass. Metadata identity affects interface availability;it supplies no caller locking or lifetime proof.

The [V cgroup-entry intake and CSVs](../../experiments/v-linking/cgroup-entry-20261027/analysis.md) repeat the missing zero-argument syscall-wrapper FUNC in a freshly linked Clang/LLD 18.1.3 image: getpid/getppid exist in ELF but have no BTF FUNC records. The first KVM guest stops at intake before creating a link. L6 repeats this in `results/latebind-l6/kvm-{6,7}/`: converting libbpf's negative lookup to an unsigned ID before testing it hid the intake error until link creation. Test the signed lookup result before using it as an ID. The final interface controls use getpgid/getsid, whose actual FUNC and register-frame prototypes are retained. No prototype is guessed, no record is appended, and no missing-alias coverage gain is claimed; the existing generic table-entry completion route remains the appropriate image preparation step.

## Source-scope records outlive debug stripping, 2026-11-05

`rebaseDebugSubprogram` records a function's source ownership in
`ebpfos.source.scopes`/`ebpfos.source.scope.gaps` before installing the revised
scope (`bb86fb9528`). Plain function metadata survives `StripDebugInfo`, so a host
fixture comparing the whole module before and after its pass saw those records
appear and aborted on its "executable IR unchanged" assertion: `test_global_writes`,
`test_null_results` and `test_typed_readonly_results` failed this way from 11-03,
while `test_readonly_kernel_results` had already cleared both records in its
comparison copy (`333ade69fc`). `ebpfos::stripSourceScopeRecords` is now that one
convention; a pass is still checked for unchanged instructions, but the comparison
ignores bookkeeping instead of asserting on it. These three failures were routed to
the object-packing commit `234cd85765` in
`results/test-main-20261105T0829Z/failures.md`, which is not their cause.
