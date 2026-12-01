# A private native call referenced an unavailable module thunk

L6 repeated the export-file mismatch after adding its task-decision API:
the completed image and `vmlinux.symvers` exported the symbol, while an older
`Module.symvers` made fixture modpost report it undefined. Running the normal
kernel `modules` target refreshes the combined table. The initial failure
and repair remain under `results/latebind-l6/{fixture-task-final-build,kernel-task-modules-build,fixture-task-retry-build}.log`.
No modpost error was suppressed and no substitute export was invented.

The AOTLINK call-probe build initially reported ordinary exported functions
as undefined because a `bzImage vmlinux` build supplies `vmlinux.symvers`,
not the combined `Module.symvers`. Supplying that actual kernel export file
through `KBUILD_EXTRA_SYMBOLS` resolves the imports without suppressing
modpost errors. A second missing prerequisite, `scripts/module.lds`, needs
the normal `modules_prepare` target. Both failures and the resulting module
build remain under `results/aotlink-a2/call-probe-build*.log`.

A callable native address is not sufficient for a module call: generated mitigation thunks must also be available through the configured module interface. Matching the image's compiler version does not supply an unexported dependency.

## What happened

On 2026-10-10 [363b5e11](https://github.com/eunomia-bpf/ebpfos/commit/363b5e11), the first build of the [nofault store prototype](../experiments/proto/archive/native-abi/nofault-store-prefix/README.md)
attempted a private call to unexported `copy_to_kernel_nofault`, with temporary
kprobe address discovery and a non-ENDBR indirect-call declaration. Module
modpost failed on `__x86_indirect_thunk_nt_rax`, which this configured image's
`Module.symvers` does not export. It exports the ordinary
`__x86_indirect_thunk_rax`. No module loaded, no probe registered and no KVM
execution occurred in that attempt. Matching GCC 13.3 to the image did not
make this private call site linkable.

## Root cause

The generated call site's thunk dependency was outside the image's exported
module interface. The recorded failure establishes the missing symbol, not
which compiler or objtool transformation chose it, and not an IBT runtime
failure. Address discovery alone cannot supply a linkable native call ABI.
Adding an export or changing mitigation settings would enlarge this test
kernel's interface merely to study store effects.

## Options and trade-offs

The successful control instead compiled the small C store body locally using
Linux's existing exception-table macros. This avoided the private call while
retaining the store sequence being studied, at the cost of narrowing the
claim: it measures the local source body, not execution of the core function.
No kernel export, mitigation setting or product code was changed. Other
private-call prototypes must assess their own actual module dependencies.

Keeping the private call preserves a direct core-function observation only if its whole native module ABI is linkable. Adding an export or changing mitigations takes kernel effort and changes the diagnostic environment. The local-body control is smaller and preserves the studied store sequence, but narrows fidelity evidence to that source body rather than executing the original core function. Stock BPF verification is unaffected; no product import or native coexistence mechanism follows under [Design P1/P4](../../docs/design.md), and runtime cost was unmeasured.

## Decision and rule location

`results/px3-nofault-store-prefix-20261010-01/` retains commands and compressed
host build failure. `results/px3-nofault-store-prefix-20261010-02/` retains the
successful KVM control's build and instruction evidence. The prototype README
analyzes both, and its neighboring [CSV](../experiments/proto/archive/native-abi/nofault-store-prefix/measurements.csv)
includes the explicit modpost failure row as well as measured guest results.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful execution scope;
[Design P1/P4](../../docs/design.md) owns product architecture and source semantics.
This is a native test-carrier fact, not a new product bootstrap mechanism.

The [scheduler-source file regression/CSV](../archive/experiments/rt-linking/scheduler-source-preflight-20261024/analysis.md) hit a missing build input rather than an unavailable thunk: a bzImage-only tree had vmlinux.symvers but no Module.symvers or scripts/module.lds. Normal modules_prepare supplies the linker script, and KBUILD_EXTRA_SYMBOLS can supply the actual generated vmlinux export table. Keep modpost enabled; missing generated inputs and genuinely unexported dependencies require different repairs. The initial failures and successful KVM module run are retained. The STORAGE
startup-AOT integration repeated this in
`results/storage-symbols/kvm-rung-startup-aot{,-v2,-v3}/`: without the
module linker script, an old `.ko` survived a nominally successful incremental
build and failed the kernel's `struct module` size check. Removing superseded
module outputs and running ordinary `modules_prepare` exposed and repaired
the missing final-link input; modpost remained enabled.

## Notice it early

The [V private-import run/CSV](../experiments/v-linking/private-native-imports-20261024/analysis.md) exports an unchanged private helper with a source GNU alias before optimization, then imports that original kernel function rather than copying its private storage. Regenerating exports requires stock modpost's configured flags, including `-M` for CONFIG_MODULES: omitting it returned success with an empty export table. Exporting the local symbol itself instead failed modpost; the public alias succeeds, preserves all 4,447 prior exports and adds one. LLVM can materialize only the public alias name; that experiment reserved and checked its actual prepared C ABI. Raw failed builds remain with the successful KVM run; no verifier or kernel source change follows.

Notice this before launching a guest: complete the actual module link and
inspect the emitted relocation's availability in the configured image's
export table. A usable target address and a matching compiler version do not
establish that the generated module call can be linked.

## Related lessons

[Store-prefix effects](nofault-store-prefix-effects.md), [native instrumentation](native-instrumentation-on-bpf-target.md), [native oracle stack alignment](native-oracle-module-stack-alignment.md), [JIT return bindings](jit-return-thunk-closure.md).

The [October26 scheduler scalar-import batch/CSVs](../archive/experiments/rt-linking/scheduler-imports-20261026/analysis.md) finds the other export-file direction: a retained `vmlinux.symvers` lacks the ten new exports while the current build writes them into `Module.symvers`. Feeding those same ten records back through `KBUILD_EXTRA_SYMBOLS` fails modpost as duplicate exports. Omit only records identical to ones in the standard file; retain conflicting providers, CRCs, export kinds and namespaces for ordinary modpost refusal. The complete twelve-method module then builds with all four original data bindings. No modpost check is disabled.

The [scheduler private-import class/CSVs](../archive/experiments/rt-linking/scheduler-private-imports-20261026/analysis.md) separates an original callee's C ABI from replacement-entry reservations. An ordinary exported alias can preserve the former without the latter: imports check actual final registers, original formal positions and source types, while the reservation-based entry route retains its existing checks. Eight original private callees serve nine complete-source methods without copying helper storage. Exporting two callees that also occupy immutable scheduler fields exposes the alias-name recurrence: name-only lookup stops the retained 1,484-name preparation batch at `update_curr_dl`. The table ABI reader follows the same immutable field and original C declaration, retaining the full ABI checks and refusing an unrelated declaration. This establishes no exclusive ownership for an exported helper; shared-object ownership refusals remain separate.

The [RT alias-planning class/CSVs](../archive/experiments/rt-linking/scheduler-alias-plan-20261026/analysis.md) finds the same canonical-name change in dependency discovery: the planner traversed original private callees after their definitions and ELF symbols moved to the exported alias names. Matching the configured original C declaration and an actual strong exported alias restores five prepared methods across all seventy scheduler candidates, with no losses. It does not supply final ABI or storage admission by itself. A complete 21-method generation then builds with eight original function imports and four original data bindings; no new export or kernel rebuild is needed.

The [public-data preparation and CSVs](../archive/experiments/rt-linking/scheduler-public-data-20261026/analysis.md) repeat that name change in archive source selection: eight already-exported private helpers have no definition under their old names. Resolve an existing import alias only when the original name has no archive definition, retaining original-name precedence and ambiguity refusals. The C exporter still checks the requested definition, and the native importer still checks its ABI. Using whole-image IR as the private original object also creates two ambiguous helper imports; keep the configured object for private callees and supply a separate image input for public data definitions. All 171 host controls and both frozen lists pass without losses; seven prepared scheduler methods are gained, with one new native body exercised across four CPUs. No verifier permission follows.

The [exported-assembly preparation and CSVs](../archive/experiments/rt-linking/scheduler-assembly-20261026/analysis.md) distinguish a genuinely missing thunk from an existing module export. The configured image already defines and exports `preempt_schedule_thunk`; the native planner still refused every raw assembly reference. Resolving only actual exported image functions through the ordinary module linker preserves the source template and its own calling convention. Record those imports separately from C prototype checks. Raw data references, unexported functions, symbolic operands and directive templates keep their refusals. An old configured object can also lack newly retained helper aliases, so hold both source and configured-object inputs fixed against the same image when measuring the rule. None of this admits eBPF assembly or proves execution of every branch that contains a thunk call.

The [original-callee closure step/CSVs](../archive/experiments/rt-linking/scheduler-callees-20261026/analysis.md) completes that prepared group through the existing exporter: two private function aliases and one ordinary export increase the built generation from 29 to 32 methods. Sixteen private callees and four private data objects stay in the original image; no helper state is copied into the version. A fresh configured-source plan, final module ABI checks, both frozen lists and the whole-image ownership reader retain their separate scopes. Rebuild modules after the image changes, even when the kernel configuration and source layouts are unchanged, because the split BTF base belongs to that actual image.

The [RT shared-inode step/CSVs](../archive/experiments/rt-linking/owned-callers-20261027/analysis.md)
exposes another extra-export-file case: after the needed helper is an ordinary
image export, an empty request serializes as a blank line. Modpost rejects
that line with a symbol-dump parse error. The generic builder drops blank
records and omits KBUILD_EXTRA_SYMBOLS when no records remain, while preserving
all nonidentical records for ordinary conflict checks. A focused blank-file
control and the existing identical/conflicting-record control pass; the
successful module supplies two unchanged-source shmem_unlink generations.
A separate observer attempt references unexported ftrace_location and stops at
host modpost. The corrected diagnostic reads the reserved entry confirmed in
the retained ELF, without exporting that helper or changing runtime entry
checks. Both host failures remain raw; neither failed attempt ran a guest.

The [RT fixed-directive preparation step/CSVs](../archive/experiments/rt-linking/native-directives-20261027/analysis.md)
finds that a blanket directive refusal also blocks Linux's ordinary SMP lock
records. Fixed emitting directives can use stock LLVM MC and normal module
relocation while retaining all undefined-symbol checks. Conditional assembly,
macros, inclusion and symbol assignment still refuse: a representative register
choice must not hide another dependency. A raw data reference in a record
still refuses, while an existing exported ELF function can bind. The complete
20,965-name native planning comparison gains 788 without losses, and both
frozen planning lists gain without losses. The extracted SMP host control
updates the original storage; this step alone supplies no KVM execution or
new eBPF admission. All selected callbacks still need their actual native
module link and existing cold ABI/storage checks.

The [follow-up CPU-hotplug execution/CSVs](../archive/experiments/rt-linking/scheduler-hotplug-20261027/analysis.md)
retains sixteen actual SMP lock records and relocations in two complete native
generations, with eighteen original function imports and four original data
bindings. Three new exports expose the original helpers; no storage or source
body is copied into a helper replacement. The library and command each observe
2,496 calls to the four new methods across both generations, matching separate
native per-CPU counts. The .smp_locks records survive ordinary module loading
and removal; execution of every recorded lock branch is not established.
The rebuilt image retains every earlier prepared name and ownership record.

The [public-definition preparation step/CSVs](../archive/experiments/rt-linking/public-definitions-20261027/analysis.md)
finds an ordinary exported-data reference misclassified as private after source
IR linking exposes its definition. Existing public symbol identity does not
make a private storage alias necessary. Carry the original exported name and
compare both physical storage and the complete C type before removing that
definition's initializer for native optimization. Mutable state remains in
the original allocation; changed read-only initializers, bitfields, union
alternatives, pointer pointees and field permutations still refuse. The exact
whole-image native source plan gains 2,288 without losses and both frozen
plans gain; 195 host controls pass. This is not an installed binding or new
eBPF admission. Private-storage restrictions and ordinary declarations keep
their previous scope.

The [pidfd/public-data execution step and CSVs](../archive/experiments/rt-linking/pidfs-data-20261027/analysis.md)
then builds two full-source generations across three C units using that rule.
Both original mapping sentinel definitions bind as ordinary exports before
optimization. A diagnostic worker calls each selected mnt_idmap_get on both
original pointers and observes the original counts stay one, while actual
pidfd inode getattr calls use the two private views and their ordinary linked
anon-inode callees. Module removal succeeds after pidfd close while both
creators and children remain alive. The carrier changes only diagnostic
bootstrap code; all six Linux object files remain identical. This checks the
sentinel identity branches, not allocated mapping increments or every helper
path, and supplies no new eBPF admission.

The [public-definition owner fallback and CSVs](../archive/experiments/rt-linking/public-owners-20261027/analysis.md)
finds the same allocation issue when an ordinary export does not yet exist.
The declaration route can already select its owning C file, but linked IR
retains definitions and incorrectly sends them through private shape checks.
Use the same strong public allocation and real native source-unit selector,
request the ordinary export and bind the definition before optimization.
Keep existing private requests unchanged: the initial broader rerouting was
unnecessary. All three final prepared-name sets equal that candidate while
all original private requests remain equal to before. Conditional whole-image
plans gain 1507 without losses and both frozen sets gain; 200 host
controls pass. Complete Linux-source preparation retains its actual failures,
including any read-only initializer refusal; an export plan does not bypass
that check or establish a callable binding. No kernel link or guest runs.

The [proc root execution step and CSVs](../archive/experiments/rt-linking/proc-root-data-20261027/analysis.md)
completes that rule's native execution check for one mutable public record.
Two ordinary exports expose the original object and helper; both native
generations bind the definition before optimization. The source initializer
has nlink two, while the guest observes seven, ten after adding three proc
directories, then seven again. Both the actual inode method on a worker and
ordinary stat see the original live value. Separate native boots retain their
own process counts and check nlink equals the actual base plus nr_processes.
All source-plan and requested ownership decisions survive the export-only
image rebuild. No private proc-root table or new eBPF admission is claimed.

The [read-only function-address rule and RT execution/CSVs](../archive/experiments/rt-linking/function-address-20261027/analysis.md) isolate unsupported null/function leaves after the complete public storage/type checks pass. Compare exact original public symbols; private addresses also retain the owning public allocation, C unit and declaration, without shortening numeric names. This gains 176 allocation checks and clears the storage class for 87 conditional image plans without losses. Data addresses and offset expressions remain refused. Removing a public table initializer before the existing private-method ABI check also erased that check's input: record the same result before data import, rather than relaxing the ABI. The actual unchanged RT source then builds two generations using the original class object and passes real priority preemption, restoration and retirement through both public interfaces. All versions remain native staged exceptions.

The [mergeable read-only byte continuation/CSVs](../archive/experiments/rt-linking/readonly-bytes-20261027/analysis.md) separates insignificant literal addresses from named data identity. Compare complete equal byte arrays only when both targets carry global unnamed_addr and retain their storage properties; local_unnamed_addr alone is insufficient across C units. This gains 25 configured allocation checks and fourteen conditional image storage passes without losses, while 220 host controls retain changed bytes, embedded-zero suffixes, named arrays and mutable-target refusals. Fresh unchanged fs/namespace.c then passes mntns_operations storage, but the full proc namespace plan still stops at a private inode-table shape. A public initializer gain does not supply that separate private-storage contract or establish installed execution.

The [record-padding rule and actual symlink execution/CSVs](../archive/experiments/rt-linking/record-padding-20261027/analysis.md) distinguish undefined padding from undefined live values. Derive byte offsets from LLVM storage and require them outside every complete C member extent in both original and source records; keep entire nested records/unions live and explicitly refuse poison, which subclasses LLVM undef. This clears seventeen public tables and eight image storage subchecks without losses. Per-unit declarations alone do not exercise the value check: retain the actual full-source definition in the linked plan, then bind it before each separate C unit is optimized. The old extractor refuses that same request; the new extractor builds two unchanged-source generations that execute real bpffs symlinks through both interfaces. No new export, kernel image or eBPF admission follows.

The [private-record padding continuation/CSVs](../archive/experiments/rt-linking/private-record-padding-20261027/analysis.md) distinguishes storage shape from initializer values. Map every C field to its physical cell and allow extra LLVM byte arrays only in proven gaps, retaining all earlier field/pointee and identity checks. Preserve existing descriptions and keep newly described public records on their ordinary export route. The whole-image source plan gains thirty and the older frozen list two without losses; the full namespace plan requests its real private inode table. A GNU alias compiled from the unchanged C source then reaches the existing read-only initializer refusal. A prepared shape or export request does not waive that later contract or establish execution.

The [private read-only value continuation/CSVs](../archive/experiments/rt-linking/private-values-20261027/analysis.md) reuses original-allocation null/function/literal/padding equality only after the genuine private alias and full storage contract establish identity. An original private allocation anchors callback units just as a strong public allocation does; neither grants a callable ABI. The whole-image private-value subcheck gains 289 without losses, while all actual source-plan records stay exact, including the current 1,997-name list. Real namespace C needs the actual external callback definition before its function-address comparison, then normal optimization before its existing entry ABI check. The isolated private inode table prepares, but the complete request still refuses named data addresses. A frontend-only diagnostic refusal or passed value predicate is not installed kernel execution. Host controls must follow the actual LLVM storage definition when optimization retains its GNU alias name.

The [exact public data-address continuation/CSVs](../archive/experiments/rt-linking/data-addresses-20261027/analysis.md) keeps address identity distinct from contents. An actual strong public definition anchors its allocation; a source definition also retains the full existing storage contract and recursive read-only values. Checked active symbol/type pairs close cycles without skipping later fields or preserving failed branches. Ten whole-image private-value subchecks and four public-storage checks gain without losses. A source declaration supplies no changed initializer, but a declaration-only original supplies no allocation. The complete namespace C preflight now prepares both genuine private aliases, while kernel export installation and execution remain separate. Host pointer-load controls must prevent Clang constant folding when they intend to exercise the imported pointer.

The [namespace binding continuation and CSVs](../archive/experiments/rt-linking/namespace-bindings-20261027/analysis.md) find that taking a genuine GNU data export can make LLVM retain the export as the global allocation name. Source and native owner strings then falsely describe two objects, and the source symbol may disappear from kallsyms. Resolve actual typed aliases or the existing C-identified export, preserve every source owner/caller barrier and pass the retained allocation name through cold table registration. This restores two whole-image ownership records without losses and exercises the private symbol in both namespace and prior procfs KVM cases. Diagnostic readiness uses the existing 64-bit PID contract. Open probe descriptors pin their own module; cached proc namespace inodes created while selected also retain a view until that PID exits. Clear selection before creating an unrelated reference inode. For module targets, code_units_alive observes loaded BTF, not a module reference count: check stock removal and later source-lease retirement, and query absence after removal. The original failed boots and host-report correction remain raw.

The [private data-address continuation and CSVs](../archive/experiments/rt-linking/private-addresses-20261027/analysis.md) compare direct local targets within original imported allocation graphs. The enclosing object anchors each target to its own C unit; complete target storage/type and read-only value checks retain identity even after real LLVM symbol renaming. Mutable targets retain original live state. The complete conditional private-initializer subcheck gains 62 roots and the older frozen list four, without losses; actual source-plan records stay exact. Equal named bytes alone cannot substitute another private allocation. Full unchanged pidfs C then prepares its original xattr-handler array through genuine C aliases. Its isolated native reference also needs the actual public callback definitions for the existing function-address check: stopping first at a neighboring super/dentry table does not refute or establish the array rule. The initial missing-definition fixtures and two superseded host refusal expectations remain raw. This step is host preparation only, with no kernel link, KVM execution or new eBPF admission.

The [bounded constant-address continuation and CSVs](../archive/experiments/rt-linking/constant-addresses-20261027/analysis.md) compare byte offsets into an already checked original allocation. LLVM may turn a byte GEP into a typed array/record GEP and establish inbounds; identical index spellings would reject the unchanged address. Prove each multiplication and intermediate addition fits the target index width and stays in the allocation, then compare offsets and retain the original base contract. Do not turn an inrange subobject promise into a whole-allocation fact or a pointer equality into field authority. The complete conditional private-initializer subcheck gains 21 and all three frozen lists one without losses; unchanged full timekeeping C prepares its original offsets array through a genuine C alias. That export is still absent from the running SDK, so this is host preparation only. Host refusal controls must check the actual retained LLVM recipe: one negative-index expression normalized to the valid original address before the linker saw it, while a retained wrapping recipe still refuses. The earlier resident F1 image also lacks the current module-BTF and table-configuration entrypoints; its binding result cannot simply be transferred to the current RT image.

The [pointer/integer initializer continuation and CSVs](../archive/experiments/rt-linking/pointer-casts-20261027/analysis.md) compare matching full-width integral pointer casts and then retain the original operand comparison. Pointer-sized integer fields and integer pointer markers do not justify stripping casts, accepting width changes or granting access authority. This clears five whole-image conditional private-initializer checks, thirteen canonical/ten configured allocation checks and six public definitions, with zero losses. All frozen results remain unchanged and 325 host controls pass. Full unchanged ramfs C then prepares and compiles an original parameter-table import against actual SDK native IR. Its isolated native C unit repeats the earlier missing-callback-definition limitation: both compilers still refuse the stored external callback there. Supplying the real image definition fixes the reference input while preserving that check. The final object contains only the selected entry and calls original public helpers; the table is not yet exported to modules. No kernel link, KVM execution, installed binding or eBPF admission follows from this host preflight.

The [filesystem parameter-table execution and CSVs](../archive/experiments/rt-linking/mount-parameters-20261027/analysis.md) install the two genuine original ramfs/shmem array aliases after the pointer/integer comparison change. Each normal native-build generation contains both complete unchanged C units, imports original arrays and uses original public callees. Both public interfaces then match 240 mount observation rows against separate native boots, including numeric markers, mode/ownership/limits, expected errors, file data, restoration and code release. Source comparison counts are not binding counts: the first two-method journal compares twice against baseline; the second compares four times against baseline and the first journal. A host report initially assumed two for both and was corrected against saved successful guest data without rerunning the guests. Fresh regression providers use the actual new SDK BTF base. The existing combined diagnostic also uses the internal module name rt_sched_private; a .ko filename does not rename its provider, so an unused build with the wrong configured name was stopped before any guest. The collector also initially read the generated export wrapper as if it were the pre-export C input; following the retained original file restored exact-byte checking. All host setup/report failures remain raw. The actual per-object inode/socket and shared-class regression retains its own finite scope; no new verifier permission, general shared-state proof or performance claim follows.

The [private union/bitfield continuation and CSVs](../archive/experiments/rt-linking/private-aggregates-20261027/analysis.md) imports original file-scope storage after complete physical and recursive C type comparison; a source-record marker is only a request for that later comparison. This gains 570 complete image source plans and 110/20/17 frozen-list plans without losses, preserving all older prepared records. A real same-header, same-name, same-type alias from another C unit still addressed a different allocation: the provisional record comparator and even the unchanged scalar baseline accepted it. Require the private variable and its owning function to share a C unit for every private data type, preserving the complete existing storage, pointee, declaration and read-only-value checks. Reject weak/interposable record definitions rather than creating a new fallback. All 334 final host controls pass; unchanged full vector C compiles two lock entries against an isolated genuine original alias. That alias is not installed in the SDK. These are host source plans and preflight, with no new KVM, installed binding or eBPF admission; initial compiler/test failures and all accepted wrong-allocation counterexamples remain raw.

The [proc lookup-array continuation and CSVs](../archive/experiments/rt-linking/proc-base-bindings-20261027/analysis.md) reaches an ordinary LLVM ConstantMerge case: a replacement literal carries global unnamed_addr but equal original bytes have become address-significant through merging. Require that promise on the replacement source, not again on the original target; complete equal byte arrays, alignment, sections, immutability and every existing type/identity/ABI check remain. Source significant or only locally insignificant addresses still refuse. This gains thirty complete configured SDK initializer comparisons and zero canonical comparisons without losses; all frozen source-plan records stay identical and 340 host controls pass. Cross-image inventory also exposed APInt equality on different widths: compare integer types first and refuse a mismatch. Genuine retained data aliases need exact C-variable descriptions in the diagnostic, not guessed shortened names. A copied C filename can also make the existing planner classify an available helper as inline; the original Kbuild source path requests the actual helper and avoids its residual non-C ABI refusal. Two unchanged proc lookup generations build against genuine original arrays and helper in SDK #22. The subsequent real KVM replays pass both interfaces with 48 native rows and 3,072 asynchronous worker lookups each. Their first cleanup attempts returned EBUSY while creators were still alive; explicit handles closing alone did not establish full reference drain. Drain creator jobs before requiring stock waiting module removal and final source-lease retirement. The same-image inode/socket/shared-class regression also passes. These are two new native source names and zero new Linux-source eBPF admissions. All initial source/reference, compiler assertion, module, partial guest and cleanup failures remain raw.

The [component BPF-object run and CSVs](../archive/experiments/rt-linking/component-objects-20261027/analysis.md) encounter asynchronous BPF retirement after every controller handle and pin closes. All 93 component checks pass, but immediate module removal returns EAGAIN. After the creator exits, retry stock waiting removal and retain each return code; later runs remove the module after three and two retries. This is a diagnostic cleanup wait, not a new kernel retirement rule or a check on the replacement call path. The original failed guest remains raw.

The X2 native field-range fixture repeated the bzImage-only build case: its first module lacked the core export table, and the next lacked `scripts/module.lds`. Supplying the generated `vmlinux.symvers` through `KBUILD_EXTRA_SYMBOLS` and running ordinary `modules_prepare` fixed these separate inputs while keeping modpost enabled. The attempts remain under `results/u-x2-fields/{kvm-consumer,kvm-native-btf}`. The X4 permanent-result fixture repeated this missing-export-table case; `results/u-x4-native-readonly-results/module-build-attempt*.log` retains the failures. Its final build uses the actual `vmlinux.symvers` and ordinary `modules_prepare`, with modpost checks enabled.
