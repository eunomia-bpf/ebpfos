# Equal physical arguments did not supply a typed source import

EXTRACT's W2 replay reached an existing libbpf refusal for an imported
function prototype before publication. Presence in native BTF was insufficient;
the preparation resolver had compared data imports but not function imports.
It now uses the loader's compatibility, exact-type, source scalar-ABI and
retained `_impl` comparisons during the same component binding step. An
incompatible import keeps its entire component native while other components
continue. Optional weak imports keep the loader's existing treatment. The
first failure remains in `results/extract/w2-kvm/linked/owner.stderr.gz`;
matching, incompatible, weak, opaque-pointer and retained-C-prototype controls
exercise the shared comparison without changing its admission rules.

The same full transaction then reached a native variadic-call refusal during
program loading. Extraction and object emission do not establish JIT support.
For initial images, the explicit `--keep-native` preparation option now keeps
the complete refused object native, records its final raw error, and allows
independent components to publish together. Default transactions and changed-
member updates remain strict. This happens before publication, without a
call-path fallback. The whole-object and shared-member receipt controls
keep these failed components separate from loaded or verified source copies.

After all objects loaded, entry publication found a compiled scalar argument
whose width differed from the native callable BTF. Reuse the existing kernel
entry-address contract after JIT preparation during component program loading;
publication still applies that same contract. Its raw load refusal can then
keep the entire component native before independent components are assembled
into one transaction. No separate host ABI gate or per-function exclusion is
needed. The failed full publication remains under
`results/extract/w2-kvm-retain/`, including the kernel's named diagnostic.

The trusted source loader also needs the original C prototype when
`resolve_btfids` removes implicit arguments from a public BPF kfunc signature.
Use the retained `_impl` prototype for native C calls and trusted entry ABI
comparison. Its lookup must cover every registered hook: a socket load root
cannot see sched_ext-only kfunc flags through its own program-type lookup.
The W5 full-image transaction exposed this at `scx_bpf_dsq_move_to_local`,
before publication (`results/wk-w5-canary-full-01/`). The shared
`btf_native_func_proto_id` lookup now searches registrations for that metadata;
ordinary per-program call permission keeps its own flag/filter lookup.
[The regression](../../runtime/tests/test_native_kfunc_proto.py) covers the
restricted-hook case and preserves the public prototype.

The [October25 projected-argument repair](../experiments/p-asm-files/projected-records-20261025/analysis.md) finds that source optimization can remove an unused pointer to an incomplete record while the logical signature retains it. Check layout completeness against a unique, ordered projection of retained source arguments, equal in caller and provider; require every surviving layout and physical pointer description to match. Only a vanished, unannotated record pointer may lack layout. Equal private argument packets also need the existing one-way narrow integer input reconciliation; retain the caller promises and provider instructions, and still refuse new callee preconditions. Keep the full original source comparison, other register attributes, native-call boundaries and stock verifier checks. Accepting the erased argument can reveal a later ABI refusal; count bindings only after KVM replay.

The [October19 native-boundary repair](../experiments/v-verifier/ENTRY-NULL-OPERANDS-20261019/analysis.md)
confirms that retaining a definition's address still lets IPO poison unused
native call operands. Make direct native calls opaque before IPO, preserving
their actual source operands and prototype; retain original bodies and stored
addresses. Named extraction cuts arbitrary function metadata, so an extra
marker alone left10 emitted callers unresolved. Deterministic source names
resolve only through the current native selection and ordinary image/prototype
checks. Converting a definition's debug scope to a declaration must clear
DIFlagAllCallsDescribed; otherwise LLVM drops invalid debug information.
The final30-root check advances10,admits2,lost0;shared RT adds one actual RCU
link with203 compiled invocations. Raw:`results/v-entry-refusals-20261019/`.

The [October16 scheduler intake](../archive/experiments/sch-file-link/admitted-intake-20261016/analysis.md)
finds the same issue after constant specialization: `wait_for_common_io` has
two physical arguments but three original source formals, including its fixed
sleep state. C export retained the full source type while dropping the mapping
of original formals to physical arguments/constants. Preserve that existing
record through the export and compare complete types, every formal mapping,
equal constants and actual direct-call attributes before changing Fast to C.
The private `DW_CC_nocall` marker does not describe the established C export.
Seventeen controls retain different-constant, missing-map, invalid-index,
escaped-address and call-attribute refusals, with4097 host return/store pairs.
Both actual I/O completion callers then emit but retain a real KVM pointer-store
rejection for a stack wait-list node. Source composition establishes neither
the stack object's kernel-visible type nor its lifetime in a kernel wait list.

The [SC native-prototype check/CSV](../archive/experiments/sc-static-calls/NATIVE-PROTOTYPES-20261013.md)
finds that source discovery refused declarations lacking a canonical FUNC,
including native imports retaining a registered logical debug signature.
Recover that signature in the source BTF graph with the existing complete type
and physical ABI checks; native-image BTF numbers cannot be reused there.
Seven scalar calls recover prototypes in a paired two-body source check, while
three `get_current` calls with abbreviated record graphs remain unresolved.
The imported immutable ops-slot control and the old compiler comparison are
retained in `results/sc-native-prototype-20261013/`. A type establishes no body,
lifetime or admission.

A compiler control can produce the same packed machine arguments for two functions while retaining a source prototype for only one. That is insufficient to establish that separately compiled units implement the same Linux call contract.

## What happened

SC's [mask-dispatch check/CSV](../archive/experiments/sc-static-calls/NATIVE-MASK-20261013.md)
recurs on a stock kfunc return: forward-declaring `bpf_cpumask` makes libbpf
reject `bpf_cpumask_create` as `func_proto incompatible`, before verification.
Using bpftool's C types from the actual descriptor repairs all six affected
controls without changing their executable bytes. The initial failures and
`type-header-executable-comparison.json.gz` remain under
`results/sc-native-mask-20261013/`; final span, reference and permission
controls pass. The shared runner now consumes configured types and retains
frontend diagnostics; it does not invent a record layout or relax matching.

On 2026-10-10 [6cd1e811](https://github.com/eunomia-bpf/ebpfos/commit/6cd1e8114bf1445984f7ce5587becfd514930ed4) repaired variadic register pressure. Its first host import used a C extern without a declaration DISubprogram, while the definition retained its logical source prototype. Both lowered to five pointer arguments, but linking failed with `component unit source type mismatch: shared`. The corrected control supplies the declaration's actual debug prototype; matching units link, while a different fixed scalar width still rejects. [Analysis and CSV](../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md), raw `results/v-varargs-fixed-20261010.tar.gz: host-untyped-import-attempt/` and `host-fixed/`, [authored control](../../tools/componentizer/idioms/test_varargs_fixed_scalars.py). This failure and repair are host diagnostics, distinct from the separately executed 4,096-pair KVM fixture.

## Root cause

The control omitted the source declaration description supplied by real image extraction. Packing erased the distinguishing integer parameter from the physical signature, so physical equality could not replace logical type compatibility. The report identifies the missing description; no verifier failure or product source-type defect is inferred from it.

## Options and trade-offs

Ignoring logical descriptions would make the test link cheaply but permit different source contracts behind equal pointer arguments. Supplying the exact declaration metadata costs fixture work and preserves the actual source comparison; inventing types from names would not do so. The existing ABI marker additionally distinguishes packed field positions, widths and extensions. These compiler checks catch actual unit incompatibility without runtime overhead or weakened stock verification, fitting [Design P2/P3/P4 and Loading](../../docs/design.md). No measured performance gain follows from repairing the control.

## Decision and rule location

The corrected test above retains both matching and mismatched imports. Source descriptions and physical ABI checks remain in the compiler/linker; [Design Compilation and Loading](../../docs/design.md) own the contract. This did not relax linking to make the fixture pass.

## Notice it early

Inspect the declaration and definition before packing, then compare their retained logical descriptions and actual physical arguments. Include a different-width negative that still has the same physical pointer count. A bare extern with no source description is a different input from a typed image import.

## Related lessons

[Debug type recovery](debug-type-recovery.md), [variadic register pressure](variadic-state-register-pressure.md), [generated call declarations](generated-call-btf-declarations.md).

## RT scalar-reader packages, October 12

[RT's boundary producer](../archive/experiments/rt-component-runtime/boundary-analysis.md)
recurs on the distinction between logical type and verifier ABI. In attempts
`rt-boundary-records-20261012-01` and `-02`, the reader definition emits `void *`
while its separately emitted declaration retains the logical `const record *`.
The source type remains in `ebpfos.source.value-abi` LLVM metadata, but the
typed ELF matcher sees different prototypes and layout dictionaries and
refuses. Both compiler paths refuse; neither attempt runs KVM. The retained
contract reports establish the actual disagreement, rather than assuming an
untyped frontend was its sole cause.

The following known-closure test assembles source units before lowering,
preserves actual source calls and stock-admits the complete result. Final
task-entry production matches 117 complete native/compiled snapshots and
48 original Linux calls; it does not repair general separate ELF packaging.
That packaging still needs both retained logical compatibility and an agreed
actual verifier ABI. No signature/layout check is weakened to admit it.

## Original assembly prototype versus inline-call outputs, 2026-10-13

The [BusyBox boundary bulk/CSV](../../experiments/p-asm-files/native-core-boundaries-20261013.md)
registers both original preemption thunks from configured `typeof` declarations
as `void()`. The actual `do_arch_prctl_64` inline call still returns an RSP
constraint result; those are different interfaces. Bulk registration and
source-boundary retention clear ten native sites and compile `__show_regs`,
but cannot justify a fabricated C result or altered direction-flag/context
effect for that inline call. Its scoped first failure stays recorded in
`results/p-native-core-boundaries-20261013/`; caller admission remains unmeasured.

## Registered pointer boundary versus reconstructable frame, 2026-10-13

The [CPU-context bulk/CSV](../../experiments/p-asm-files/native-cpu-getters-20261013.md)
registers original `get_current` with its actual `task_struct *` prototype and
nullable result. The existing restorer supports scalar/void results, so a
canonical pointer frame must remain unchanged rather than abort preparation
or become an integer-to-trusted-pointer cast. Three host controls record old
abort, byte-preserved refusal and checked direct pointer call; actual canonical
frames remain refused under `results/p-native-cpu-getters-20261013/`.

## Opaque forwarding into a trusted global, 2026-10-14

[U's typed-input comparison/CSV](../archive/experiments/u-imports/native-trust-contracts-20261014/analysis.md) recurs at the verifier ABI: an address-only source pointer kept a FWD after gaining a checked trusted contract. The stock resolver rejected it with `reference type('FWD task_struct') has no matches`. Completing that parameter through the matching native prototype and existing BTF importer retains its original executable operands; source field accesses cannot use this opaque case. A host regression control checks the complete emitted record, and the representative admits in thirty processed instructions with2,048 separate-native records. This is not a field-lifetime or whole-image caller proof; all29 original loads still reject. Initial missing component permission and owned-map update refusals remain recorded too: the final fixture uses the existing component loader and a scalar syscall context, preserving both protections.

## Packed address packets behind equal pointer registers, October 14

[RT's inode/deletion differential/CSVs](../archive/experiments/rt-component-runtime/dentry-group-analysis.md)
admits both versions in L1 and completes every request, yet makes 68 incorrect
deletion decisions for live processes. A separately lowered callee expects a
pointer to an address packet, while the caller supplies its direct dentry
pointer. LLVM pointer-register types and retained logical source prototypes
match; their lowered argument conventions differ. The generic source comparison
now checks the scalar-tail ABI marker. The observed late import refuses, and
checked IR composition before common ABI lowering repairs all 144 requests in
separate native/eBPF KVM, including eight switches and partial-publication
rollbacks. Admission alone did not establish functional call compatibility.

The same step catches an unsigned packed enum emitted as signed by libbpf's
`mode(byte)` spelling. BTF-driven named enum declarations preserve exact storage
width/sign. Enumerator constants can independently have signed integer metadata;
comparison retains the enum storage contract and compares mathematical values,
so positive spelling differences match but minus one differs from unsigned
all-ones. Fifteen host enum/argument-role controls pass. No source body, verifier
rule or budget is weakened; general boundary composition still needs its actual
source and physical contracts.


## Flexible source bounds and C++ observers, October 14

[RT's VMA group/CSVs](../archive/experiments/rt-component-runtime/vma-group-analysis.md)
first refuses a typed import of `vm_stat_account`: BTF's zero array count
makes the header printer spell the memory descriptor's flexible `[]` as `[0]`,
while the provider retains source count minus one. The same fixed record size
cannot erase the declaration difference. The C++ printer now preserves the
bound from matching named-record/member source debug information, checking the
BTF size and offset; conflicting descriptions refuse. Explicit zero-element
arrays stay zero. C++ report readers use a zero-element view and never access
flexible payload. This supplies no extra allocation extent or lifetime.

Host diagnostics separately expose a C++ observation error: an empty C record
occupies one byte in ordinary C++, shifting the merge/VMA records from136/192
to144/200 bytes. Named empty definitions gain a zero-element member only for
C++ observers; C definitions and emitted BTF stay unchanged. Forty-one actual
C/C++ size/offset facts agree after repair, with33 direct facts checked against
component BTF. Old flexible-bound imports still refuse, and the corrected C
prototype links without relaxing source or physical ABI checks.

The first attempt stops before KVM. Final separate native/eBPF guests match144
requests and720 direct calls through four independently checked originals,
including ten cases where individually compatible neighbors cannot merge with
each other. A separate dentry regression retains all three executable objects
and complete histories. The raw attempts distinguish header-contract failure,
observer-layout drift and passing execution; neither a matching BTF extent nor
a host C++ report alone establishes execution of the proper source contract.

## Bitfield allocation words omitted by BTF, October 14

[RT's signal/wait group and CSVs](../archive/experiments/rt-component-runtime/signal-group-analysis.md)
recurs in a strict task-pointer import. The generated header preserves seven
field bit positions but starts their storage at8224 instead of the original
8256 bits: libbpf's unnamed padding joined two words that Linux separates with
`unsigned :0`. BTF omits that separator. Equal field offsets and opaque pointer
registers therefore do not establish the source declaration's access units.

The C++ header printer retains allocation-unit starts from complete matching
source record/member descriptions and emits the actual member type's
zero-width separator. Source prototype checks remain strict. A bitfield-only
host control isolates the defect from flexible arrays: old output refuses,
repaired output links, and removing separators refuses again. Exact original
imports pass; preceding VMA/load-average headers remain byte-identical. An
initial repair build confused LLVM's storage-offset Constant with its integer
value and stops before execution; that failure is retained too.

Final separate native/eBPF KVM matches144 requests/432 original calls with held
calls, switches and partial-publication rollback. Full5952-byte reconstruction
covers sticky pending flags and neighboring bits. These execution checks do
not make BTF offsets a complete description of C allocation, synchronization
or native calling conventions; preserve missing source facts rather than
relaxing compatibility. Live Linux route integration remains open.

## Discarded source results after internal specialization, October14

[RT's file-lifetime group and CSVs](../archive/experiments/rt-component-runtime/fileref-group-analysis.md)
finds `init_file` physically returns void after LLVM erases an unused integer
result, while its logical source prototype stays int with `DW_CC_nocall`.
The explicit C export wrapper now uses the default C debug convention, retaining
all source types and the original internal body. The compiled-import binder
can discard that result only if every use is a direct non-must-tail call whose
result is unused. It still compares complete logical types, argument attributes,
calling convention and address space; it never supplies an invented result.
Six invalid host controls refuse, two valid discarded-result controls repair
old-tool refusals, and an ordinary Boolean result still matches. The existing
33-entry C-export host regression preserves bodies and rejects other conventions.
Final separate native/eBPF KVM matches144 requests/432 original calls and eight
held-call switches over the complete576-byte file/credential state. A fresh
page-protection pair preserves every prior history and three executable objects.
This repairs checked ABI composition, not missing source return semantics or
live Linux routing; the initializer result remains unobserved.

## A late diagnostic caller bypassed address-packet lowering, October 15

The [read-slice differential/CSV](../../experiments/v-verifier/READ-SLICES-BEFORE-CAPTURES-20261015.md) initially links a source `qstr *` caller after the actual callee has changed to a one-address-word packet. Both LLVM arguments spell `ptr`, so that diagnostic loads but mismatches1,026 of4,096 native results. Compiling the actual caller and original callee together through the existing ABI pass restores all4,096 matches; the old-pipeline control still rejects without execution. The seed also needs the saved kernel module’s two-byte `wchar_size` (`-fshort-wchar`) to link. Both the module-flag refusal and executed interface mismatch remain under `results/v-scalar-read-slices-20261015/differential/`; neither receives passing-test credit.

## Opaque file-handle kind mismatch, 2026-10-15

The [typed dispatch prototype](../experiments/proto/archive/dispatch/btf-checked-file-dispatch/analysis.md) declares only `struct file;` in its caller and libbpf refuses proto_cursor before verification: local FWD and target STRUCT are different BTF kinds. A nominal opaque STRUCT fixes only that kfunc handle declaration. The BPF caller never accesses file fields; a native acquire kfunc supplies the actual referenced file and the ordinary verifier retains its lifetime checks. This is not a fabricated field layout or a general repair for source objects needing complete records. The refused fifth attempt, admitted later caller and96 separate-native results/288 target refusals are compressed under `results/proto-btf-file-dispatch-20261015-05/` through `-10/`, with source-site and measurement CSVs. Full VFS callers are not admitted by that representation change.


The [October17 bulk-boundary recurrence/CSVs](../experiments/p-asm-files/binding-frontier-20261017/analysis.md) reaches the same wait function at registration:live ELF plus its three-formal BTF does not establish the optimized two-input native ABI. Apply the physical-formal mapper before registration. Complete Fast signatures also need real C entries:clone the actual body,retain its formal contracts,and reject ABI-changing attributes;matching C entries keep their address. All75 candidates are processed together,37 C bodies exported,63 controls pass,and8,192 C return/store pairs match in KVM userspace (no BPF-call claim for that family). Both final scoped KVM copies load,but the18-entry cold set still refuses before publication;source ABI repair is neither a context proof nor in-place coverage.


The [October17 complete-interface recovery/CSVs](../experiments/p-asm-files/prototype-recovery-20261017/analysis.md) finds cpupri_find_fitness retains an unchanged public C ABI while its callback debug value describes a loop PHI rather than the incoming SSA formal. Recover that source identity only for an externally callable unchanged C interface with complete formal positions/types and no special calling convention;private entries still require value witnesses. Encode the actual retained C definition,or clone the proved optimized Fast body into a C entry,and check the final source/BTF prototype. All24 residual callees are processed together:five new interfaces,five already registered,ten expiring lifetimes and four absent/incomplete bodies refused. Thirty caller checks advance9/compile4/admit0;real KVM retains the four later pointee/trust/NULL rejections. Forty-thousand-nine-hundred-sixty complete C ABI return/store pairs match in KVM userspace;this is not BPF boundary execution. A fair caller may still carry a promoted physical signature despite matching logical source types;that remains a separate import obligation.


The [October17 promoted-field composition/CSVs](../experiments/p-asm-files/promoted-fields-20261017/analysis.md) finds a checked C body export with a renamed debug scope,while its complete logical prototype and configured file/line remain equal. The explicit registration can compose that identity;equal register widths or a generated-name prefix alone cannot. The name repair alone still projects only1/208 actual mismatches;exact nested source-record matching is also needed. Final three interfaces clear all five caller ABI stops,with0 admissions. Their caller observations remain in place instead of reconstructing a pointer and reloading its fields.


## Erased and promoted native formals remain distinct, October 18

[P/SC’s next binding-class scope/CSV](../experiments/p-asm-files/binding-next-20261018/prototype-refusals.csv) retains three actual prepared-image declarations: __bpf_prog_get drops a bool, perf_event_ctx_lock_nested drops its nesting integer, and add_tracer_options promotes one tracers pointer into two field pointers. Their saved logical source signatures differ from physical registers; debug undef is not a constant or original enclosing address. Existing strict native imports continue to refuse all three. No native scalar, pointer, ownership or context contract is manufactured from a matching register width.


The [October18 configured-source intake/CSVs](../experiments/p-asm-files/source-prototypes-20261018/analysis.md) recompiles every82 non-variadic first stop before native boundary specialization:69 advance,8 complete stock loads,and5 scheduler entries publish together through the shared pipeline. Retaining the declared definition in `llvm.compiler.used` preserves its prototype but does not preserve all unused call operands:three real `__mutex_lock` calls still contain scalar/pointer poison. A checked host alternative using `llvm.used` produces the same poison;no such change lands. The existing entry audit refuses all three mutex bodies. Do not replace missing operands with guessed constants or promote stock load admission to a native-entry contract.


The [October18 actual-operand liveness candidate/CSVs](../experiments/p-asm-files/source-call-arguments-20261018/analysis.md) preserves original native C call operands before optimization rather than guessing values for poison. Across the complete four-entry observed poison class plus five scheduler controls,the same-image shared pipeline gives9→6 complete loads:three mutex wrappers now pass the actualNULL nest-lock argument and fail the existing trusted-pointer contract. All18 raw verdicts replay. The candidate is withheld with no product change or published loss;retaining source operands alone does not establish a nullable native contract. Neither poison nor an arbitrary non-null replacement supplies that missing source/image obligation.

## Named source roots must survive source optimization

The [October18 complete encoded-storage group](../archive/experiments/u-imports/write-once-closure-20261018/analysis.md) replays84 functions from23 configured C units through the shared source pipeline. A private requested definition disappears in the old frontend control even though its callee prototype is needed for replacement. Pass each translation unit's requested list to the existing C++ source-boundary retention before optimization;retain its complete ABI and compiler use without manufacturing an import or runtime registration. Forty host controls and2,048 separate-native KVM inputs retain both the old inlined and new callable form's results. The corrected actual group advances1/admits0/loses0 for that retention change. Three source-intake admissions are initialization functions and all refuse the common live-text entry check;new in-place coverage0. The initial idle.c scope selected the wrong combined C file;actual Kbuild dependencies repair the scope,and neither mistaken run receives paired credit.

The same evidence finds physical debug replacement in the canonical input,not root extraction,erased the source value expression. Source and native optimized value expressions must agree before real byte storage is imported. Matching native DWARF alone is insufficient. Fifty-one retained encoded-read observations still lack a safe checked failure exit because the actual image uses the guess unwinder and has no ORC tables. Retention,read-only section spelling and an i1 stored representation establish no whole-image immutable-field read fact.


The [October18 P remaining-prototype paired run/CSVs](../experiments/p-asm-files/prototype-tail-20261018/analysis.md) exposes the other side of requested-root retention: forcing noinline on every retained helper adds unavailable calls to sibling roots in the same C unit. Keep compiler.used and the complete source ABI for all requested definitions;force noinline only for declared native boundaries. The old plugin fails the strengthened existing control;40 candidate host controls pass. On all97 roots,the same-source comparison changes unresolved externs61→28,advances33,admits0 and loses0 complete loads (109 actual verdicts replay). The newly exposed42 software-node/ACPI table prototype stops remain checked. The2 source-intake admissions must not be attributed to this retention delta.

The [October18 memory-policy continuation](../../experiments/eval/agent-evolution-memory-20261018/analysis.md) encounters the same two-byte wchar_size link boundary;the first failed link and-fshort-wchar repair are retained. Its current source root takes a scalar flag andtransport packet,while the native vma_merge_struct pointer isrecovered inside that packet. The proposal transform uses the actual typed GEP base rather than native argument position0. Native-BTF header dumping also needs mm_struct explicitly: dumping a containing pointer leaves only its forward declaration. Both corrected policy variants prepare through the common entry pipeline;stock/KVM/application verdicts remain separate from these host facts. [Exact host refusals](../../experiments/eval/agent-evolution-memory-20261018/host-refusals.csv).


The [October19 RT callback extraction replay](../../experiments/rt-live/callback-source-20261019-01-analysis.md)
finds a real-source variant: stock recursive extraction retains direct bodies
but drops the source prototype when a function-address callback becomes a
declaration. The existing source-aware extractor now retains both actual C
prototype and physical ABI while cloning direct-callee closures. The strict
round_pipe_size_ul join then passes and exposes the next missing registered
callee;it does not establish that callee's permission or complete component
admission. On the same76 roots,47→48 compile,13 complete admissions retain and
6 existing entries revalidate under KVM;new linked names0. Unknown externs still
gain no invented source contract. Keep prototype loss separate from genuine
source mismatch and from later registration/verifier stops.


The [October19 RT source-provider closure/CSVs](../../experiments/rt-live/source-closure-20261019-01-analysis.md)
shows why independently admitting a callback-taking helper can be insufficient:
its real source caller supplies the concrete callback. A source-checked join
before lowering plus local imported implementations lets ordinary optimization
close that graph,while shared data stays external andall complete-load checks
remain.34 typed joins emit8→9 graphs;u2k_pipe_maxsz newly passes the real KVM
load,but lacks its own native image symbol andgains no entry link or established
linked-caller coverage. Do not promote source composition orcomplete graph
admission to native-entry execution. The incomplete-record source join still
refuses equal physical registers.

The October19 [whole pointer-entry group/CSVs](../experiments/v-verifier/ENTRY-PROTOTYPES-20261019/analysis.md) finds that configured source still retains only mnt_idmap forward declarations in three forwarding bodies. Requiring complete pointee layout there blocks a real native pointer despite no local field access. Audit the complete value-use graph and revalidate each checked native consumer against the actual image prototype and same pointer type;keep every verifier argument obligation. All28 original refusals are offered,three newly link,seven complete admissions remain unchanged and13 compiled shmem_create calls accompany192 native-equal filesystem/procfs readbacks. Loads,offsets,unknown calls and stale witnesses remain refusals;this supplies no field,extent,trust or non-NULL fact.


The [October19 matched import replay/CSVs](../experiments/p-asm-files/pointer-entry-20261019/analysis.md) distinguishes libbpf's local extern-section lookup from kernel resolution. All24 retained objects still fail at open with failed-to-find-BTF section:-2 after14 registrations are added:find_extern_sec_btf_id searches the object BTF before the kernel. Recompile original callers with the checked declarations so the ordinary producer emits .ksyms records. The matched fresh24-name source cut advances8/admit7/lost0;all7 then reach stricter entry argument refusals. A rebuilt native image cannot repair an old ELF's missing local description. Physical adapter names already registered by a source alias are also existing imports,not missing declarations to synthesize.


The [October19 RQ2 opaque-source replay/CSVs](../experiments/eval/overhead/opaque-source-records/analysis.md) permits a source-only join when the real provider uses an incomplete pointee only for equality tests or ignores it. Equal source types, physical registers, argument evaluation and every later verifier obligation remain checked. Loads, stores, ordered comparisons, encoding, forwarding, nonzero address spaces and by-value incomplete records still refuse this rule;ordinary compiled imports keep their existing requirements. Both original ID-mapping helpers now join atime_needs_update,but its complete load stops at the missing time-service import.18 host controls/8194 return-producer-memory states and a separate-native/compiled KVM pair of1025 comparisons pass;all3 earlier admissions retain. Keep the BPF target explicit when invoking the existing argument pass:an x86 module is deliberately unchanged. Proper argument debug names and a nonzero loaded BTF ID catch the observed optional-BTF fallback;an8MiB diagnostic buffer fixes the transient log overflow without increasing verifier budgets. The three initial compiled boot failures remain raw;no new body price or whole-image acceptance is inferred.

The [October19 inode-loss readback andscoped recovery](../../experiments/eval/admission-losses-20261019/analysis.md) compare identical original IR hashes withchanged emitted root interfaces:inode/cap/extra-memory becomes idmap/inode/cap,andunused-address/inode/extra-memory becomes unused-address/idmap/inode. Actual ELF BTF andwrapper states retain the difference between a kernel-global pointer andbounded fixture memory;the pinned epoch stops beforebody checks. V’s later exact-object replay separates the[candidate-cache context](duplicate-native-btf-record-contracts.md),andits shared compiler rechecks complete numeric use graphs before selecting the existing address-word ABI. Both scoped candidates admit;768 capable calls witness one,privileged remains unwitnessed. Stronger declaration contracts andmemory consumers keep their obligations. This adds0whole-image names anddoesnot backfill the fixed full epoch orjustify reusing admission bysource name alone.

The October20 [finite pointer-loop replay/CSV](../experiments/p-asm-files/pointer-loop-iterators-20261020/analysis.md) repeats prototype mismatch during incremental lowering: inserting numeric iterators after a saved unit’s type stage leaves seven links refusing `bpf_iter_num_new` or `bpf_iter_num_destroy`. Run the existing BTF type, ABI, argument and subprogram preparation after the source idiom, as the normal compiler pipeline does. All seven then prepare without relaxing the source-type comparison. Preserve `results/p-linked-loops-20261020/after-initial/` as preparation failures; the completed matched replay uses `after/`.

The October20 [RT BTF batch/CSV](../experiments/rt-live/array-query-batches-20261020/analysis.md) retains refused void-pointer and incomplete-record fixture declarations. A scoped libbpf dump of the genuine BTF record plus the kernel unsigned-char convention makes the complete type-count prototype match without relaxing the linker. The named-query export still transports an address word and refuses that separate C caller. The type-count test subsequently loads but receives EPERM before invocation; a source join is not execution.

On October30, SECTION also found direct assembly declarations with no local BTF function record. The existing physical-signature writer now supplies registers and storage layout from LLVM IR for those declarations, keeping pointers opaque and preserving existing source DI. This lets kernel preparation decide the trusted export without inventing a C pointee contract or claiming static admission. The assembly call remains an exact native relocation in real KVM and final linked execution. The distribution backend still decides unsupported aggregate returns. Controls are recorded in [SECTION results](../../experiments/aot/section/results.csv).
