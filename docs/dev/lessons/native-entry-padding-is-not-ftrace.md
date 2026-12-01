# Native padding is independent of function tracing

The AOT-linked identity image exposed a counting recurrence: objtool creates
`STT_FUNC` symbols named `__pfx_*` for reserved entry padding after the
replacement step. They are not additional callable Linux bodies. The image
tier comparison now excludes those generated labels while retaining the
original function aliases. The failed pre-boot comparison is retained in
`results/aotlink-a2/identity-boot.log`; the subsequent native/identity KVM
comparison runs without weakening the callable-function comparison.

The [56-function scheduler preparation](../../../archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017.md) reserves 48 ordinary native C entries while keeping existing fentry attributes. Six fastcc bodies, one noinstr entry and one replaceable definition remain refused. A reservation is patch space; it supplies no callable ABI, context lifetime or publication permission.

Clang 18 translates C `patchable_function_entry(21,16)` into LLVM `patchable-function-entry=5` and `patchable-function-prefix=16`. The counters describe bytes after and before the symbol independently. Changing the entry counter must preserve the prefix. Eight host shapes retain all 16 preceding bytes and compare 524,288 result pairs; all 56 source bodies pass LLVM comparison. No original function or kernel entry executes.

All 48 scoped native objects emit `0f1f440008` after ENDBR. Linux's [stock text patcher](../../../kernel/arch/x86/kernel/alternative.c) defaults its emulation instruction to the new bytes, then compares a 5-byte NOP against canonical `0f1f440000`. A future consumer cannot pass LLVM's different NOP as its default emulation instruction; it needs a checked equivalent canonical emulation. This assertion consequence comes from source inspection, with no kernel patch attempt. The adjacent [fact extract](../../../archive/experiments/sc-static-calls/NATIVE-ENTRY-PADDING-20261017-patcher-facts.csv) and raw `results/sc-entry-slots-20261017/` retain exact IR, assembly, bytes and source lines. The L1 slot consumer remains unfinished.

The [L1 consumer/CSVs](../../../archive/experiments/sc-static-calls/NATIVE-ENTRY-SLOTS-20261017.md) now uses the canonical NOP for stock breakpoint emulation while restoring LLVM's actual bytes. KVM recognizes all 48 original reservations and retains 8 refusals. Nine verified diagnostic entries, including one ordinary ftrace entry, switch/rebind/restore with 55,296 result checks and 1,168,515 concurrent calls; a forced ftrace conflict rolls back the native slots. Original admission/linking and 38 trace contexts remain pending. Kprobes are disabled here; enabled-blacklist enforcement and irrecoverable rollback injection are unexecuted. Raw: `results/sc-slot-consumer-20261017/`.


The October17 [RT reserved-entry integration/CSVs](../../../experiments/rt-live/entry-slots-analysis.md) consumes SC728fff134 on the actual RT image. A generic host planner reads the compiler table,recognizes exact native instructions and follows L1's ftrace-first selection;type/context checks remain independent. All48 sites become recognizable,but38 trace argument contracts andone logic graph's variable-offset BTF read still refuse. Nine original logic bodies newly switch,343→352 total/240→249 scheduler,under native-comparison BusyBox KVM with full restoration. Site recognition,compiler preparation andactual admission remain distinct;no per-function adapter or timing claim follows.

## Empty native register interfaces, October17

The [coalesced56-site class/CSVs](../../../archive/experiments/p-asm-files/native-entry-coalesce-20261017/analysis.md) finds3 physically and logically zero-argument `fastcc` bodies behind the blanket convention refusal. On Linux x86-64, their scalar/void return and call stack interface need no argument remapping. The producer retains `fastcc` on the original body and callers; the ordinary entry importer still checks actual image prototypes and contexts. Nonempty/dropped-source interfaces, pointer results and unsupported conventions retain refusal. The whole class reserves51 sites with56 executable bodies unchanged.72 controls and49,152 native C/fastcc return/state comparisons pass in KVM userspace. The3 originals and5 prior CPU-util entries switch together, one object/journal, with forced rollback of8/8. This is8 scoped active entries, not8 new admissions or a sum with RT; individual source hits/cost remain unmeasured. Raw: `results/p-native-entry-coalesce-20261017/`.


## Reserved slots do not imply ENDBR, October18

The [RT link-gap repair](../../../experiments/rt-live/link-gap-analysis.md) selected
619 native slots, but three nocf_check bodies deliberately omitted ENDBR.
The existing L1 reader rejected the complete table. The earlier NoCfCheck
screen is superseded by the compiler-first rule and an offset-bearing table:
reserve space independently of ENDBR and check the emitted slot at link time. With
already-landed empty-fastcc support, the corrected current helper reserves629
sites and all629 actual ENDBR/NOP prefixes match. Four selection tests and73
host controls pass;90 newly reserved names switch and restore under separate
native/compiled/forced BusyBox KVM boots. Patch space grants neither tracing
permission nor admission. Native observer attachment is−16 for this cut;
compiled-only spans cannot establish per-call overhead against native.


## Native notrace is not permission to attach a BPF observer, October18

The [RT reservation batch02](../../../experiments/rt-live/link-gap-analysis.md)
first panicked through BPF trampoline and preempt_schedule_thunk recursion
while switching. Its sampler had selected reserved preempt_schedule_common;
native source explicitly documents why that function must not be traced.
Exclude reserved-instruction entries from automatic observation, preserving
the direct publication set. The same119 emitted objects then link108 with
normal/forced restoration and native-equal completed BusyBox bodies. All119
observer exclusions remain explicit; reserved costs stay unknown. Empty
sample plans need empty CSV schemas rather than indexing a nonexistent row.
Three selection controls and the real replay pass; no kernel or verifier
permission was relaxed. The failed boot remains in the replay archives.

The [October18 WK prefix entry checks](../../../archive/history/wk-runs/wk-prefix-entry-check-20261018T1555Z/analysis.md) retain this distinction after five real admission gains. Three names were already linked;task_rq_unlock has a compatible native C/BTF interface butnormal shared preparation refuses no_entry_trace_site. Its .4934 clone refuses missing_source_or_native_entry. All five therefore add0links;there is no new KVM orswitch from these host checks. Existing authority rows andnative-site/context checks remain,withno manufactured reservation ortracing permission.

The [October19 switch-pricing attempt](../../../experiments/eval/entry-switch-trace/analysis.md)
repeats this distinction for instrumentation:entry_switch andits native-entry
publication routines have real ELF symbols butareabsent from the image's
available_filter_functions list. The first real guest refuses before linking,
not at a body verifier. Use the actual traceable-function list for a stock
ftrace measurement. Stock stop_machine andmulti_cpu_stop remain observable;
this doesnot make the L1 publication routines traceable ormeasure their whole
uninstrumented pause. Preserve the failed setup alongside the corrected runs.


## Closed nonempty native interfaces, October19

The [U scoped entry check](../../../archive/experiments/u-imports/entry-spans-20261019/analysis.md)
keeps three nonempty scheduler fastcc entries refused until the native compiler
changes both each definition and every direct caller to C. Complete source
parameter order, scalar/pointer register layouts and absence of escaped
addresses are required. Retagging an entry alone would leave its existing
native callers on a different register interface. The reservation table then
keeps the C address observable through IPO. Protected/weak entries and all
cold verifier/authority checks remain independent.21 controls and16,962 host
return/full-state pairs include recursive and aliased callers; these are host
evidence, not original scheduler execution. CloneFunction leaves recursive
calls pointing to its source: rebind only the temporary comparison clone to
itself before comparing instruction payloads.


October19 [split-record caller switch/CSVs](../../../archive/experiments/p-asm-files/split-records-20261019/analysis.md): __update_reg32_bounds emits ENDBR,an LLVM reservation,andasecond ELF fentry NOP. The live journal reports activation butthe descriptor's second NOP remains native;the unchanged byte check rejects androlls the whole request back. Nine previous controls still switch/restore. A complete body load andnative entry reservation do not establish that an ELF fentry address is the actual running-kernel patch site. Preserve this refusal andboth restoration receipts;do not suppress the byte check orcredit either new admission as linked.


The [October19 offset-validity replay/CSVs](../../../archive/experiments/p-asm-files/entry-site-selection-20261019/analysis.md) resolves the two-slot refusal: stock x86 FTRACE_MCOUNT_MAX_OFFSET is ENDBR size4,while the reservation moves fentry to9. ftrace_location still returns the disabled record anddirect registration can report success without a text update. Both functions are absent from the real available_filter_functions list with ftrace_enabled=1;both NOPs remain unchanged. Apply the stock offset bound before selecting ftrace in L1 andthe host planner,then use the existing immutable reservation. Same12 objects:11 link/restore,including2 new names andall9 prior controls;the existing byte/rollback andobserver exclusion checks remain. No individual replacement-root hit orcost claim follows. Raw:`results/p-entry-site-selection-20261019/`.

The [October20 time batches](../../../archive/experiments/rt-live/time-batches-20261020/analysis.md) admit jiffies_64_to_clock_t but retain no_entry_trace_site despite its real ELF symbol; the three supported entries publish normally. Ordinary times/proc-stat checks pass, yet their replacement counters stay zero and inspected callers contain no direct calls to those public entries. Source admission, available patch sites and executed caller paths are separate observations; surrounding workload success does not establish component execution.

The [static source-ABI run/CSV](../../../archive/experiments/v-linking/static-source-abi-20261024/analysis.md) extends the same distinction to ordinary native versions: promoting a parameterized static definition requires its prepared image entry, C convention, complete source/formal bindings and matching register ABI attributes. Linux SHA-256 keeps those bindings after a stack allocation, so the shared checker skips only static allocas before the bindings. Empty compiler-barrier assembly cannot reference an unrelated static-call trampoline; the barrier itself stays in the body, while nonempty assembly references still refuse.

The [October26 shared scheduler binding/CSVs](../../../archive/experiments/rt-linking/scheduler-20261026/analysis.md) finds another distinction: a static callback has an ordinary ftrace entry but no compiler reservation establishing its source argument transport. The native builder correctly refuses the first attempts. A generic constant-body rule compares the complete C signatures, ABI attributes and the source/image constant results after ordinary local LLVM simplification. It requires that neither body reads arguments or performs work; optimized debug formals may therefore be unused without granting argument transport to a nonconstant body. Changed return values and new argument reads remain refused. The whole-image table-method batch and the separate KVM execution are reported independently; no verifier admission follows.

The [October26 V entry-offset F1 run/CSVs](../../../experiments/v-linking/f1-no-cf-entries-20261026/analysis.md) adds explicit immutable zero/four-byte offsets instead of assuming every reserved entry has ENDBR. Legacy producers still require the four-byte landing pad. The October30 callback-source fixture repeated the reservation setup mistakes: Native programs loaded, but journal create returned `-ENOENT`. Its producer needs the immutable function/offset table, offset four after ENDBR on IBT, and Linux kprobe exclusion for each reserved entry. `results/v-l5-callback-users/guest02/` and `guest03/` retain failed creates before the complete setup; neither demonstrates entry switching. The corrected producer switches the source-derived callback publication in `guest05/`; the harness waits for asynchronous retirement before module unload. Adding generations must extend the offset array as well as the function array: the first normal-prefix host control caught a short array, while zero-offset padding could mask it. Body aliases skip the actual five/nine-byte prefix. A provider without ENDBR retains a separate BTF prototype domain and is refused for an indirect view in real KVM; direct patch space grants no new indirect-call permission. All 14,635 historical prepared selections have complete switched entry sets, with both frozen lists losing zero names; body invocation is measured separately. R1 later removes the body-alias tool's duplicate compiler-report requirement: it already decodes the emitted prefix and checks the real reservation. Both prefix forms preserve seven C arguments in the current host control, and an alias into the patch slot still refuses. The immutable reservation offsets and direct-only BTF restrictions remain; see [R1's report](../../../experiments/refusals/analysis.md).


The October27 [whole-image native preparation/CSVs](../../../archive/experiments/u-linking/native-entry-preparation-20261027/analysis.md) confirms that ordinary `.noinstr` C bodies can reserve five bytes while retaining their section and all instrumentation attributes. The generic rule gains 67 reservations (18,212 to 18,279 of 20,965), with zero losses on that image and both frozen name lists. Early-boot sections and unsupported ABIs remain refused. This preparation does not authorize linking or prove execution context; the low-level native-link PoC is reported separately when executed.

## AOT entry instructions and minimal configurations, October 30

The [LIVEAOT PoC](../../../experiments/aot/liveaot/analysis.md) repeats the
distinction between entry publication and function tracing. The supplied
startup guest loaded source programs but returned EOPNOTSUPP at link creation:
its configuration could not enable the entry journal without dynamic ftrace.
The upstream JIT already emitted its entry patch instruction. Retaining that
instruction's identity and allowing the journal to build without ftrace
enables L1 without adding padding. Unpadded native entries use the existing
per-view mapper. A later real transaction also found the cold context checker
rejecting the native-sequence opcode after privileged loading and JIT success.
It now recognizes that class under the existing trusted-source assumption;
pure binding, missing trust, RCU and helper restrictions remain. Native/AOT
source, BusyBox and virtio replacement/rollback controls pass. The original
unsupported image and both failed attempts remain in the raw evidence.

The Linux work-constructor experiment repeats this in a linked property made
from individual kernel objects: stock objtool mcount records had not yet been
produced there, so discovery over-expanded the private caller paths. Applying
the ordinary mcount recording step restores the actual patchable entries
without adding padding. Export-registration data is also not an executable
caller; the MC reader now keeps those records separate from real instruction
and stored-callback references. See the [Linux work holder PoC](../../../experiments/v-linking/l9/linux-work-holders/analysis.md).

The [October 31 shared-text ownership continuation](../../../archive/experiments/v-linking/l9/shared-text/analysis.md)
separates retaining an original ftrace instruction from changing it. Independent
preparations can share read ownership, while a journal which patches text still
needs exclusive ownership. Releasing a reader must preserve ftrace disabling and
kprobe exclusion until the last reader leaves. The existing ownership modules
now carry that distinction; focused unit and real KVM controls exercise
overlapping readers and original-byte preservation without adding patch space.
This protects the requested instruction ranges, not every mutable byte of a
copied code page, and does not establish queue-origin inheritance.

The [October 31 text-update continuation](../../../experiments/v-linking/l9/text-updates/analysis.md)
keeps neighboring instructions current in copied binding pages. Holding a
selected entry does not freeze unrelated stock text updates. Mirror each
existing x86 patching phase into unselected regions, read the Native physical
backing, and verify that backing rather than the caller's selected mapping.
Final view removal can occur during page-table teardown and cannot acquire a
sleeping mutex. KGDB's full stop may interrupt a cold snapshot or mirror: the
existing copy loop retries from Native backing when that happens, and a newly
published snapshot refreshes its unselected bytes if preparation was interrupted.
The focused host test models such an interruption; real debugger concurrency
is not claimed. The stock text_poke_set primitive acquires text_mutex itself;
a fixture must not hold that mutex across the call. The interrupted guest's
raw serial output is retained with the corrected KVM controls.

The [ordinary function-view continuation](../../../experiments/v-linking/l9/function-views/analysis.md)
found another real discovery mismatch: a linked module has the stock
`__mcount_loc` section without the core linker boundary symbols. Read that
section through the existing ftrace decoder instead of classifying its
functions as unpatchable or manufacturing bounds/padding. The existing default
component catalog then supplies the ordinary entry binding. Task-owned
publication does not give that entry syscall-only sleepable authority.
The focused guest loads complete component table maps but publishes function
roots alone, then checks direct calls as well as the original callback object.
A reused staged Native alternative and an observer assuming every callback had
no entry were test-input errors; matched compiler-produced eBPF alternatives
and the real stock-entry control pass. A saved syscall controller also needed
its current deferred-result diagnostics before its assertions could pass.

The [weak-definition continuation](../../../experiments/v-linking/l9/weak-entries/analysis.md)
shows why ELF binding and callable ABI must be separated carefully. A resident
weak definition retains the public ABI; rejecting it solely because it is not
STB_GLOBAL refused already verified code. The existing lookup now accepts weak
definitions with the same uniqueness, residency and type checks. Private
definitions require more information: the retained host diagnostic has source
parameters `unused` and `value` in BTF, while optimized LLVM IR removes the
unused parameter and changes the calling convention. The machine function
consumes the surviving value in the first argument register. Blanket acceptance
of private symbols would not supply that ABI information and was not landed.
Use actual Native ABI facts or private-holder replacement when extending it.

The [private module-holder continuation](../../../experiments/v-linking/l9/private-holders/analysis.md)
uses the existing partitioner instead of weakening Native ABI lookup. Keep the
physical entry record, mark a module-local definition private to its holders,
and compile it into each caller/table component. The actual compiler still
decides whether those components can be emitted; this does not make the body
Native or reject it before compilation. A stock ftrace entry alone cannot make
a specialized private ABI a public callable ABI. Focused discovery and verified
KVM table publication/rollback exercise that route.

The [Native convention continuation](../../../archive/experiments/v-linking/l9/native-conventions/analysis.md)
also reads the original emitted DWARF calling convention during the existing
owner traversal. An explicitly non-normal convention is a private-holder
obligation even outside modules. A changed private body can then use a formal
which the original optimized body discarded, because its republished caller
retains the call expression. The host control uses Linux objtool to annotate
real Clang fentry calls; Clang 18 does not accept GCC's `-mrecord-mcount` option.
The guest proves module caller execution and restoration; the core-style
metadata control does not establish core-private runtime replacement.

The [rule-scope continuation](../../../experiments/v-linking/l9/rule-scopes/analysis.md)
separates a rule's enforced context scope from version ownership. An address
conflict alone cannot forbid independent rules over disjoint cgroup subtrees.
Retain the cgroup from the rule link's target FD and enforce its ancestry in
the existing cold resolver, including for constant-return policies. Updates
retain that scope. Only then may link-time overlap checks skip disjoint scopes;
equal, ancestor/descendant and global scopes keep their conflict checks. The
shared C API now takes the optional scope FD, and existing callers explicitly
pass zero for global rules. KVM composes function/table views and checks scope
closure, updates and independent rollback; no per-call selection is added.

The [ambiguous-entry continuation](../../../experiments/v-linking/l9/ambiguous-entries/analysis.md)
keeps repeated resident spellings private to their holders even when every
physical definition has a stock entry. Configured header instances need their
unit identity too: one declaration location can denote distinct IR bodies.
Separate represented physical definitions while retaining true inline copies
and missing-unit intake records. Otherwise the holder graph forms cross-unit
cycles and can hide a wrong body behind equal fixture constants. Distinct
configured results and verified KVM image publication/rollback exercise the
fix. The old manual probe's named contract is not a substitute for the actual
private callback contexts; that separate original storage regression still
passes. No Native code-escape or queue-origin proof follows from this test.

The [promotion continuation](../../../archive/experiments/v-linking/l9/promoted-holders/analysis.md) uses LLVM extraction to reproduce the same loss after internal definitions acquire external IR linkage. Retained source-local debug records still identify each owning C unit and static table. Use those records in the existing holder join and static-storage resolver; external IR linkage alone neither makes a private body global nor supplies a Native table symbol. The first KVM input lost table section offsets and failed before publication; the corrected reader retains the original storage coordinates.

The October31 [AOT container demonstration](../../../experiments/aot/aotdemo/analysis.md) exposed a recurrence: task-view publication searched only ftrace records and returned EOPNOTSUPP for an original AOT entry, although the changed program verified normally. Reuse L1's existing immutable AOT/native-site lookup for both publication paths, and reserve tracing ownership only for actual ftrace records. The original AOT component then supports concurrent container versions and independent rollback in KVM without inserted entry instructions. A startup-only AOT control had passed because its exercised overlay body was still Native; require the workload component itself in the linked AOT records.

The [November4 finite state-writing syscall](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#finite-state-writing-syscall-publication-2026-11-04) distinguishes a standalone private helper from an actual syscall root. A helper without a recorded text entry cannot be published on its own; an actual syscall binding can use the existing syscall-table route without added padding. The original Source `umask` body loads after the real native-sequence verifier refusal, publishes in the trusted tier and matches native mask/file-mode effects. Its trusted load log still says no resident native target, so that sentence alone cannot diagnose a publication failure. Use the actual cold-binding/detach receipt, and retain sibling inline-holder limits rather than calling this finite result complete runtime acceptance.
