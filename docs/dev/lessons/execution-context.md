# A callable prototype did not establish its execution context

The [binding-root review repair](../../../archive/experiments/formal/formal-f8-generic-entry-contexts/analysis.md)
removes the source and LLVM readers' named context guesses. BTF/source discovery
supplies every entry shape, and the existing table reader supplies initialized
callback paths. Unknown entry kinds retain all supported possibilities; the
checker must validate their variants. Explicit fixture scopes test conditional
metadata, while Native probes separately check the live fixture's physical
contexts. Neither a callback registration name nor an operations-record name
establishes physical context or sleepability. Actual kernel dispatch-site kind
narrowing and source/code-generation correspondence remain open.

A typed call can still be invalid in its actual task, interrupt, NMI or preemption context. Names such as irq and program-type eligibility do not supply that context proof.

## What happened

The pinned [execution-model study](../../../archive/history/before-end-state/execution-model.md) shows the old sleepable executor could not be used in IRQ paths. The stopped [eventfd spin audit](../../../archive/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md) found waits/wake/task effects in source lock regions and refused unsafe outlining. The [U context archive](../../../archive/history/2026-10-10-u-imports-rounds.md) records unresolved source scope summaries; [locking](../../../archive/history/idioms/locking.md) states pairing does not prove deadlock freedom.

The [2026-10-05 loop-CFG control](../../../archive/history/toolchain-before-end-state/p-loop-native-entries/CFG.md) made the context problem concrete in `down_read_trylock`: original source rejected for an infinite loop, while stepped source rejected because BPF_EXIT occurred inside its preemption-disabled region. Both emitted, neither admitted or executed; the compiler retained the scope instead of erasing it. Raw: `results/p-loop-cfg-20261005/{down-control,down-scope}/`. A faithful continuation must preserve caller-held context, CPU placement and eventual release across every step. A smaller loop body alone does not establish that protocol.

The October 1 [whole W record in c096bab5](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md) gives the concrete mismatch: its L1 lock was a sleeping mutex, while eventfd's kernel-side signal path could be atomic. The record explicitly declined equivalence. A four-vCPU Linux 7.1.8 KUnit run passed four effect-service tests at `results/w-blocking-20261001/mutex-kunit-guest2/guest.log`; twelve source-derived F probes at `.../f-mutex-12-shim/` lost mutex as their first unresolved import, four reached verification and eight stopped at later imports. None ran as a live component. Static source-derived lock keys still had to agree across programs, and migration had to bind actual owned lock instances.

## Root cause

Inference: service naming and prototype compatibility hid caller-held state and scheduling dependencies. A source-function name matching a verifier-recognized operation does not automatically establish that operation’s abstract state.

Inference from [W's recorded boundary](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md): sharing lock/unlock signatures and testing a native mutex service does not retain source IRQ state, atomic entry eligibility or actual object lock identity. A source key and a live lock binding are different facts.

## Options and trade-offs

Sleepable general routes are convenient but invalid for IRQ/NMI and add wrapper cost. Native fallback preserves a context temporarily but fails P1. Compiled context-typed entries and exact scope lowering require caller/callee analysis, CPU-stable re-entry and faithful barriers; they fit P3/P4/P7. Proving pairing is cheaper than proving liveness, so both scopes must remain explicit.

A native handle mutex simplified the sleeping-path prototype and cleanup, but could not substitute for source IRQ spin behavior. Refusing unresolved atomic paths preserved the stated coverage limit. Compiling the original lock, IRQ and wait protocol costs context and object-identity analysis; erasing the critical section or permitting a sleep in atomic context changes Linux behavior. The [W controls](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md) measure service tests and import progress, with no live synchronization correctness, complete stock-admitted closure or runtime performance gain. Today's [Design Execution and Verification](../../design.md) requires the actual compiled caller protocol.

## Decision and rule location

[Design Execution and P7](../../design.md) require typed contexts; [locking/RCU idioms](../../../archive/history/idioms/locking.md) detail source obligations.

## Notice it early

Follow the real caller, scope open/close paths and possible sleeps. Verify IRQ/preemption/RCU state at every re-entry and call boundary.

Enumerate every entry that shares the source lock, including kernel-side signal and callback paths. Check whether it can sleep and whether every program resolves the same live lock instance. Keep service KUnit success separate from source-provider execution. [Whole W boundary record](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md).

## Related lessons

[percpu delta](../../../archive/lessons/percpu-delta.md), [llvm fence](../../../archive/lessons/llvm-fence.md), [global scope effects](../../../archive/lessons/global-scope-effects.md).

## Bounded compiled work at actual NMI entry (2026-10-11)

The [NMI context prototype](../../../archive/experiments/proto/archive/native-abi/nmi-context-contract/README.md)
executes a small compiled body during 256 real APIC NMIs, with 256 native body
calls on four KVM vCPUs. Sixteen local words, trusted current-task PID reads,
CPU/time helper results and completion counts match. All handlers observe NMI
context and disabled IRQs, and preserve measured preemption/RCU state; there
are zero recursion misses. The positive program has 243 translated
instructions and 1,280 JIT bytes, with an unchanged verifier work limit.

An initial expectation that the sleepable flag would reject the raw program
at load was wrong: this image admits the two-instruction empty program. Its
actual attachment to the ordinary non-faultable tracepoint rejects with
EINVAL. Separately, a non-sleepable program's user-copy helper rejects during
verification. Both controls remain unexecuted. The frozen kernel source
permits sleepable raw programs in `can_be_sleepable()` and checks tracepoint
faultability in `bpf_raw_tp_link_attach()`. Program admission and the actual
entry therefore establish different facts; a load-only entry test can miss
that distinction.

The [analysis and adjacent CSV](../../../archive/experiments/proto/archive/native-abi/nmi-context-contract/analysis.md)
cite all four raw attempts: incomplete header preparation, GCC indentation
errors, the failed load expectation with successful body execution, and the
corrected final control. Final raw is
`results/px3-nmi-context-contract-20261011-04/`; all attempts stay compressed.
Guest Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GCC 13.3.0, Clang 18.1.3 and
QEMU 8.2.2. No whole-image run or verifier/JIT change.

Inference: the trusted task pointer establishes the tested memory access,
while entry eligibility and non-sleeping helpers do not establish safety for
arbitrary NMI callees. The source closure still needs interrupted lock
ownership, reentrant storage, CPU stability and permitted fault/RCU behavior.
The carrier's mutex is never acquired by the NMI body. There is no active
outer BPF instance; the earlier [same-program work suppression](../../../archive/lessons/private-stack-nmi-work-suppression.md)
remains a separate measured limitation. NMI nesting and full compiled
entry/return remain open. The existing Design execution-context rule owns
these obligations; this control proposes no new verifier extension.

The [October17 ordinary-memory agent loop](../../../experiments/eval/agent-evolution/analysis.md) verifies both PID/TGID-helper14 routers but the existing cold native-entry check refuses them at-95. The selector's type was not sufficient native-context eligibility. Reusing the already-permitted current-task-BTF helper158 plus a verifier-checked32-bit TGID read from the actual native BTF succeeds without changing the helper set,kernel or verifier. The final process fixture demonstrates different bodies for two held processes at the ordinary predicate's original entry,then restores native before teardown. A separate2-VMA-budget control rolls back the verified candidate because its measured region has3 VMAs. Code restoration and later ordinary coalescing remain distinct;this bounded loop does not prove arbitrary task/shared-object routing or an inverse for prior state effects.


The [October17 native-boundary source contracts/CSVs](../../../archive/experiments/p-asm-files/native-context-contracts-20261017/analysis.md) expose a previously missing may-sleep duty on `put_timespec64`. Adding stock `KF_SLEEPABLE` makes non-sleepable replacement and RCU-held callers reject;valid sleepable calls retain4096 matching native comparisons. The entry framework currently refuses sleepable replacements,so withhold the complete `__x64_sys_sched_rr_get_interval` closure and correct this lane's11-entry count to10. The common ten-entry object switches and rolls back under BusyBox. Neither a valid pointer nor native ABI compatibility proves context safety. Initial controls used a non-sleepable syscall,then raw tracepoint,then ordinary fentry;the existing component and native-set filters correctly refuse those contexts before the intended check. The final non-sleepable control uses load-only `BPF_TRACE_REPLACE`;unsafe paths are never executed. Locking,RCU-required pointers and reference ownership remain open.


The [October17 source RCU boundary contracts/CSVs](../../../archive/experiments/p-asm-files/native-rcu-contracts-20261017/analysis.md) distinguish an API entry obligation from a requirement satisfied by its own RCU scope. Blind source/native-call propagation initially marks14 APIs,including do_exit;exclude local scopes and inlined/native-edge-only evidence,then infer2 actual entry contracts. Stock KF_RCU_PROTECTED enforces protection;KF_RCU instead broadens pointer acceptance and is never added. After unlock,stock fault-safe scalar reads may still admit;the real negative control is reacquiring a reference from the expired pointer. A reference acquired while protected remains usable after unlock and must be released. Both valid paths match8192 native PID/input comparisons per image.

The same step catches a relink regression:an unchanged aggregate machine object contains older registration data. Applying only2 newly inferred flags loses170 prior sleepability checks even though the generated declaration list retains them. Emit all185 required contexts and reapply the complete supported flag set to the derived image. The final8518-entry table differs only by the2 new RCU requirements;21 controls include inherited-context restoration. Initial-image KVM runs are retained without final-image credit. Raw results/p-native-rcu-20261017/ records both defects and their corrected checks.


The same [RCU contract report/static scope CSV](../../../archive/experiments/p-asm-files/native-rcu-contracts-20261017/analysis.md) bounds its KVM claim to sleepable syscall programs. Stock `in_rcu_cs()` also accepts non-sleepable verification's implicit entry context. The bare-entry closure walk permits kfunc calls after ordinary verification and does not itself establish that implicit scope;task-view binding currently selects non-sleepable replacement programs. This is source inspection,not an executed unsafe-entry test. An arbitrary per-process candidate still needs its actual binding context discharged,for example through stock admission in both relevant contexts with matching graphs. The explicit RCU/reference family cannot stand in for that proof.


The [October17 native-entry context rule/CSVs](../../../archive/experiments/p-asm-files/native-entry-context-20261017/analysis.md) turns the earlier static warning into a cold restriction. Retain consumption of non-sleepable verification's implicit RCU assumption per subprogram and follow direct/callback closure edges;an unrelated diagnostic loader supplies no duty to a safe export. Stock answers,states,budgets and BPF code retain. Real KVM refuses three implicit-context shapes,retains nested explicit RCU/reference handling,and matches12288 PID/input pairs per image. Relocking does not revive an expired borrow. All10 actual scheduler bodies still verify,but print_dl_rq's rq->rd walk lacks a bare-entry protection proof:withhold it and link the other9 together. Report the loss of one previous binding explicitly. Pure/task consumers compile;this does not complete mixed-context,mutable callback or shared-state compatibility proof.


The [October17 native-entry argument composition/CSVs](../../../archive/experiments/p-asm-files/native-entry-arguments-20261017/analysis.md) catches a second boundary omission:direct-entry preparation called the C-ABI matcher without the argument requirements already checked by function/task views. Real KVM accepts all four unsupported scalar-bound shapes before the fix,including a bound present only in the name-resolved second generation. Put the existing argument check inside the common callable matcher;all four now refuse before publication while the unconstrained shape and nine scheduler entries retain. A valid diagnostic caller does not establish that original native callers satisfy extra bounds or context requirements. The synthetic bodies are never installed. Full mixed-context and mutable callback composition remain open.


The [October17 native reference-contract family/CSVs](../../../archive/experiments/p-asm-files/native-reference-contracts-20261017/analysis.md) distinguishes task usage from rcu_users:original get_task_struct and stock bpf_task_acquire return the same pointer type but acquire different counters. Inherit an existing stock release contract only from an exact identity-argument forwarding body and complete image prototype/contracts. The8518-entry scan proves bpf_task_release forwards to put_task_struct_rcu_user;one pinned-reference graph now verifies and executes,while seven lifetime negatives refuse. Final task-context comparisons32768/0diff;full locking and mixed hardirq/NMI composition remain open.


The [October30 checked release-chain extension](../../../archive/experiments/formal/formal-f8-native-release-chains/analysis.md) applies that same proof at every forwarding edge, preserving the original stock release witness. A valid prefix can establish a Native contract while an inner changed argument or reserved argument-name mismatch stops further inheritance. Same-type pointers and counters still supply no reference domain. Focused host controls and real KVM execution of the inference compiler pass, including repeat application; toy release bodies do not execute and new endpoint verifier admission remains unproved. This does not close general reference acquisition or lifetime derivation.

The [acquired-return extension](../../../archive/experiments/formal/formal-f8-native-acquire-forwarding/analysis.md)
uses the same exact forwarding edge: an acquired pointer must be returned
directly, with identical logical/physical prototypes, argument contracts and
LLVM return attributes. Preserve nullable results and already recorded context
requirements. A struct pointee or counter still establishes no reference domain.
Read the matched image's existing verifier-special kfunc table before applying
ordinary acquire semantics; allocator/graph protocols are not described by
flags alone. Linux BTF_ID_LIST symbols can have zero ELF size: per-ID labels
are elements, while following lists or sets bound their storage. Missing
special-protocol facts leave acquisition inheritance unresolved. KVM executes
the inference and metadata application tools, not acquire/release bodies or
new endpoint verifier admission.
The [parameter-extent repair](../../../archive/experiments/formal-f8-vla-extents/analysis.md)
finds a source completeness counterexample: Clang emits evaluated parameter
VLA bounds into LLVM but its body CFG omits them. An entry-time IRQ disable or
release can disappear, leaving metadata accepted by the common C checker.
That baseline checker acceptance is not unsafe body execution. Inspect original
parameter declarator types rather than adjusted pointer types, and withhold
complete source certificates while their entry evaluations lack a faithful
CFG. Keep the unresolved obligation through callers. Fixed/unevaluated bounds
and local VLA CFG events remain distinct; type-dependent scalar loads alone
still need a future parameter-entry model. Do not invent an effect order or
assume a pure bound proves complete source coverage.
The [evaluated-selection controls](../../../archive/experiments/formal/formal-f8-evaluated-selections/analysis.md)
distinguish value normalization from use classification. Clang already unwraps
nondependent `_Generic` and `__builtin_choose_expr` values. The source local-use
walk must also follow only the selected association and recognize its lvalue
parent as transparent; traversing unevaluated control/alternatives can invent
mutations or escapes. Actual selected effects, pointer-address publication,
unbound loads and release/reacquire invalidation still need their existing
checks. Selecting an address adds no ownership or lifetime fact.
The [reference CFG controls](../../../archive/experiments/formal/formal-f8-reference-cfg/analysis.md)
keep the same exact sequence across unconditional LLVM blocks. A one-block
shape is not a semantic requirement: follow the real branch chain to one
call/return, while cycles, conditional dispatch, extra operations and unvisited
blocks retain obligations. Preserve the per-edge BTF/argument/return/context
checks and stock domain witness; a pure control-flow repair cannot grant
ownership from a pointee type. KVM runs inference and metadata application,
not the synthetic reference bodies or a new verifier endpoint.
The [recorded-requirement integration](../../../archive/experiments/formal/formal-f8-recorded-reference-requirements/analysis.md)
closes a later metadata loss: source-context construction must retain existing
`KF_ACQUIRE` and `KF_RET_NULL` requirements even under sleep-only or RCU-only
selection. Keep them on the recorded Native boundary; a source alias, caller
or equal pointer return supplies no ownership. Nullable-only contracts stay
non-owning. Test the context output as the direct flag-applier input, because
a subsequent reference-inference pass can otherwise hide an omitted requirement.
Pending pre-export facts still grant no registration permission.



The [matched release-context controls](../../../archive/experiments/formal/formal-f8-native-release-contexts/analysis.md)
allow that existing release proof when the stock wrapper also requires sleepable
or RCU-protected entry and the Native declaration already records those exact
requirements. Check every forwarding edge; a missing inner context stops that
root's propagation. Keep complete context requirements and all declaration
flags when reapplying retained-image metadata. Other stock flags remain
unmodeled, including the permissive RCU pointer flag. This adds no context
assumption or root reference. KVM executes the inference compiler, with new
endpoint verifier admission and release-body execution still unproved.


The [October17 boundary-contract composition/CSVs](../../../archive/experiments/p-asm-files/boundary-contract-composition-20261017/analysis.md) catches the next consumer after source inference:the explicit compiler-catalog selector rejects newly required stock flags before a native import can be built. Preserve all old flags,export choices and argument contracts,then admit only additional sleepability,RCU-protection or release requirements;an inline selection gaining these duties becomes a checked native call. All141 such entries renew in an8224-entry matching cohort. Do not auto-adopt the29 separate argument-contract changes,including arg:address:they need their own source proof. KVM rechecks12288 reference pairs and9 retained scheduler bindings,not8224 compiled source bodies.


The [October17 source-scope retention/CSVs](../../../archive/experiments/p-asm-files/stock-source-scopes-20261017/analysis.md) finds that retaining native call prototypes does not retain inlined Linux RCU scopes:all4 scheduler source units previously emit0 stock scope calls. Derive an alias only from an exact stock void/no-argument wrapper,its actual native source definition,physical image prototype and stock registration;then match the actual local primitive definition and retain direct calls before optimization. Revoke stale synchronization/memory promises transitively. Address-taken,ambiguous and conflicting targets defer. The source-compiled family has12288 KVM comparisons/0diff and7 lifetime refusals,while28 scheduler source bodies retain scopes. Source preparation is not their admission:only the existing9 scheduler entries are linked together. Full mixed-context and shared-state compatibility remain open.


The [October17 configured-scope repair/CSVs](../../../archive/experiments/p-asm-files/configured-source-scopes-20261017/analysis.md) corrects22bdc2dda:an unchanged source-header checksum does not identify its configured inline implementation. Changing a macro inside an inline dependency still produced two stock substitutions and KVM semantic output202 instead of original220. Retain final expanded definition tokens,inline dependencies,kernel configuration,target and selected language properties in compiler-only metadata;missing,legacy,conflicting or different evidence leaves source intact. Translation-unit local state/function addresses defer. Final KVM output220 matches;all28 actual scheduler source bodies retain their scopes,with no extra BPF instructions. Clang has one setTokenWatcher slot:two automatic frontend actions overwrote the capture and produced empty digests. A single explicit before-codegen action now handles both inventory and metadata modes. Initial failures and final69 host controls are retained;neither configured identity nor the existing9-entry KVM link establishes full mixed-context/shared-state compatibility.


The [October17 resolved-source recurrence/CSVs](../../../archive/experiments/p-asm-files/semantic-source-scopes-20261017/analysis.md) repairs5014819a08b0:expanded function tokens and inline dependency tokens can stay identical while enum values,record offsets or typedef sizes resolve differently through another header. Two wrong native scope substitutions produced KVM semantic output214 instead of original252;including resolved expression types/constants and member layouts makes the final output252. Both actual stock RCU mappings and28 affected scheduler source bodies remain;57 host controls pass. Clang builtin-function references have a placeholder type with no object layout,and static-assert diagnostic strings can lack expression types during top-level parsing. Do not call getTypeInfo on the former or treat the latter as a runtime expression. Compressed real-header crashes and final source/KVM receipts retain the evidence. This bounded equivalence restriction adds no verifier fact or runtime instruction and does not complete the mixed-context/ops PoCs.


The [October17 macro scope retention/CSVs](../../../archive/experiments/p-asm-files/macro-source-scopes-20261017/analysis.md) finds an actual boundary gap:the old compiler admits an unmatched preempt_disable probe through a native counter call without exposing its context effect. The control is load-only and never executed. An exact source-derived macro importer now retains ordinary stock preemption calls;the same probe rejects,all11 invalid graphs reject,and12288 composed RCU/reference PID comparisons match native. Scope configuration must be captured at macro definition:CONFIG_MAX_SKB_FRAGS,defined by a later unrelated header,otherwise falsely changes an earlier scope fingerprint. Still check final expansion tokens and resolved dependencies so relevant later changes defer. Original scheduler source conversion covers33 originals+one helper,but does not prove their admission or cross-call held-context contracts. The attempted direct preempt_count probe retained40 unsupported GS reads in the frozen lowerer;it remains a failed diagnostic,not a counter-state measurement. Mixed hardirq/NMI and mutable-ops acceptance remain open.


The [October17 dependency-closure repair/CSVs](../../../archive/experiments/p-asm-files/scope-dependency-safety-20261017/analysis.md) catches a hole in the macro-scope guard:an inline helper can hide a non-const caller-frame builtin. Apply the restriction to every cached function body,so both macro and function forwarding defer,including consumers of old inventories. Two host negatives now refuse;38 controls pass,all4 real mappings retain,and the scoped KVM family matches12288 native PID/input pairs with11 invalid graphs refused. A blanket unevaluated-builtin refusal was withdrawn because it removed actual preemption/RCU opening scopes:per-CPU arithmetic itself uses builtin_constant_p,which Clang marks const. Const is not a universal compilation-context independence proof;that obligation remains open. This is a bounded restriction,not arbitrary-C equivalence or full mixed-context/ops acceptance.


The [October17 external-constant repair/CSVs](../../../archive/experiments/p-asm-files/external-constant-scopes-20261017/analysis.md) closes one concrete compilation-context recurrence without blanket builtin refusal. An unchanged header queries an external constant whose initializer is visible only to the compiled caller;the KVM userspace C control returns4 originally,0 after the old binding,and4 after repair. A const-qualified external object reference now defers anywhere in the cached inline dependency closure,including consumers of old inventories. All4 real scope mappings retain;40 host controls and12288 kernel PID/reference pairs pass,with11 invalid graphs refused. The current kernel’s existing context-analysis Kconfig requires Clang22.1 and its late-attribute parsing;the actual Clang18.1.3 rejects that option. BTF effects and configured source fingerprints must not be reported as that analysis or as full locking/mixed-context/ops proof.


The [October17 call-site composition/CSVs](../../../archive/experiments/p-asm-files/rcu-call-composition-20261017/analysis.md) replaces the blanket any-local-RCU-scope exemption. A call before the lock,after unlock,on an unprotected predecessor,or following an opaque call/assembly still carries its entry duty. Minimum source-CFG depth recognizes nested scopes and all-predecessor protection only for exact configured stock primitives;legacy/unmatched identities cannot erase duties. Six missed host-family requirements now become ordinary KF_RCU_PROTECTED checks,with31 controls and unchanged four scheduler objects/821-body native-cut output. The expanded existing kernel family carries scopes and borrowed/acquired task pointers across actual BPF subprogram calls:24576 native PID comparisons match,14 invalid graphs refuse,and9 retained scheduler entries link together. The first attempt also corrected a bounded-test interpretation:stock verification permits an untrusted probe read after unlock;the stronger acquisition boundary rejects the expired pointer. Those2 probe graphs remain load-only,not executed or promoted to lifetime/source-equivalence proof. Mixed task/hardirq/NMI locking and mutable-ops acceptance remain open.


The [October17 registration integration/CSVs](../../../archive/experiments/p-asm-files/native-context-registration-20261017/analysis.md) carries configured source effects through the shared image builder into actual stock kfunc checks and the exported compiler catalog. The821-body native scheduler cut adds5 sleepability requirements;complete context/reference requirements grow186→191 while all8518 interfaces retain IDs/prototypes and every old flag. One generic no-argument boundary admits6 caller contexts before repair;the final image retains the sleepable caller and refuses the other5,including RCU,preemption,IRQ-disabled and nested scopes. Controls are load-only. Native executable/BTF bytes retain;the valid caller has the same29-byte JIT and one direct E8.8192 user-copy and49152 PID/reference comparisons match across both images;9 scheduler entries retain together per image. These are explicit scope controls;actual mixed task/hardirq/NMI locking and mutable-ops acceptance remain open.


The [October17 source-summary composition/CSVs](../../../archive/experiments/p-asm-files/rcu-preservation-20261017/analysis.md) finds an implicit-call gap:Clang represents C cleanup handlers outside CallExpr,and its CFG omits their exit edges unless AddImplicitDtors is enabled. The failed option-disabled control retains local_rcu_held=true after an actual unlock cleanup;the corrected control requires entry protection. Include cleanup callees in source effects and clear unproven context at their CFG edges. Preserve incoming RCU through only fully summarized forced-inline C helpers with balanced paths and no opaque calls,nonlocal writes,assembly,recursion,weak binding or cleanup;separately callable helpers can change independently and retain their boundary. The full source cut repairs91 scheduler summaries but changes no applied native requirement;39 controls and retained9-entry KVM pass. This is a compiler source summary,not a new verifier or complete mixed-context/lock/lifetime acceptance.


The [October18 caller-scope composition/CSVs](../../../archive/experiments/p-asm-files/entry-rcu-composition-20261018/analysis.md) reproduces two false cold refusals:an independently verified global records implicit RCU even when its compiled caller supplies an explicit scope. Record the existing call-site state on every verifier visit,then close duties across unprotected direct calls and all address edges after verification. Stock state equality already distinguishes RCU/lock scopes;no verifier answer changes. Mixed paths,unseen calls and callbacks cannot discharge a duty. This supplies no missing native caller-held lock,IRQ or CPU-lifetime proof;PoC2 remains unaccepted and headline gain0. Final10-case paired controls recover2 cold shapes,while12 scheduler entries retain together. Tracing test-run returned ENOTSUPP;the separate runnable source RCU/reference family supplies the49,152 actual comparisons.


## libbpf section defaults are part of the tested context, October18

The [RT file-resize delta controls](../../../experiments/rt-live/file-resize-analysis.md)
initially expect a nominal non-sleepable syscall component to reject,but it
loads: libbpf's syscall section handler adds BPF_F_SLEEPABLE before submission.
This is a failed test expectation,not evidence that the kernel accepts an
unsafe context. A final prepare-load callback records and sets the actual
flags: ordinary syscall access refuses−13,non-sleepable and non-syscall
components refuse−22,and the authorized sleepable component returns native
EBADF. Kernel/verifier semantics are unchanged. The old expectation and raw
logs remain alongside the four final actual flag/load receipts.


The [October18 whole binding-class replay/CSVs](../../../experiments/p-asm-files/binding-class-20261018/analysis.md) finds that retaining195 old context requirements is insufficient after adding native interfaces: `wait_for_common_io` reaches `might_sleep()`, but its ABI export has a different debug name. Compose the complete registration catalog with explicit compiler source mappings, seed existing requirements, and close positive sleepability over source aliases and native calls. Retain source RCU obligations without blindly propagating across locally protected scopes; retain release only on the same target. Add4204 stock checks to the actual image, withdraw51 provisional bindings, and publish only143 jointly linked functions. All295 body admissions retain;332 affected real KVM load triplets replay and50 host source-effect controls pass. Native code/BTF stay identical. These additional requirements do not prove native caller-held lock, IRQ, RCU or per-CPU entry floors; PoCs2/4 remain unaccepted.


The [RT named-link launch correction](../../../experiments/rt-live/link-interface-analysis.md)
retains separate setup failures:system() cannot start without /bin/sh;the old
batch marker protocol cannot complete without /tmp. Later,chrt is absent from
the installed BusyBox and a semicolon-separated shell masks its failed command.
Final launch installs BusyBox links and creates /tmp;the final workload uses
supported applets with sh -ec and is rerun against native. Initial failures,
incomplete serial logs and the uncredited provisional workload remain outside
the final cohort. None is a compiler/verifier failure or a passing applet claim.


The [October18 source-scope intake comparison/CSVs](../../../archive/experiments/p-asm-files/scope-intake-20261018/analysis.md) withdraws automatic profile discovery after5 complete-load losses across33 real scheduler bodies. Stock scope substitution alone does not model native preemption transfers;do not add guessed cleanup or native caller floors. A required argument check can move before exact stock no-argument openers only across pure instructions in the same straight-line block. Opaque calls,memory and CFG edges stop motion;loaded pointers remain checked at use. The matched guard change advances2/admit1/lost0,links1 scheduler body with0 new names;66 actual verdicts replay. Default5 admissions/11 object bytes retain. Record explicit source profiles,resolve their paths before changing compiler cwd,and distinguish this source cut from WK optimized IR.


## Source admission and replacement registration are separate (2026-10-18)

The [RT instruction-context replay](../../../experiments/rt-live/runtime-refusal-20261018-01-analysis.md)
retains49 successful source admissions whose replacement loads reject an existing
KOperation ID. Resolving the actual image IDs separates28 MSR operations,15
per-CPU operations and six core instructions:the first filter is syscall-only,
the per-CPU filters also permit raw tracepoints,and some core sets have no
replacement registration. An error saying not registered can therefore describe
an execution-domain restriction rather than an absent descriptor.

A checked replacement-domain extension for existing descriptor/proof-service
members subsequently links26 functions together,with native-equal bounded
workloads and exact rollback. Sampled entries record zero calls,so this is
linking evidence,not new witnessed execution or a timing result. The verifier
and cold closure checks remain unchanged;the91 historical pointer-result
refusals and remaining per-CPU/core restrictions are not bypassed. Source
admission in a different program context cannot replace the live load check.

The [October18 complete-word compiler rule/CSVs](../../../archive/experiments/u-imports/typed-words-20261018/analysis.md) retains two representative execution refusals after successful admission: the existing L1 test-run boundary rejects terminal-effect programs with EPERM even when the input mask makes the failure path unreachable. Prove the complete allocation bound and omit the terminal instruction only when every possible displacement is valid; do not weaken the runtime gate or invent an error return. The final2,048 read-only CPU-mask records match the separate native oracle;27 unproven real-body access checks retain the terminal instruction and use the common named-entry service instead. Ten actual compiled CPU-hotplug entries complete there with matching workload output; neither this observation nor admission establishes failure-path equivalence or per-call cost.


The [October18 semantic-entry acceptance attempt/CSVs](../../../archive/experiments/p-asm-files/semantic-entry-20261018/analysis.md) finds that source `__must_hold`/shared/excluded requirements disappear when optional context diagnostics are off,and the cold matcher ignores function-level context tags. At that checkpoint,source preconditions were matched against the native interface and transfers required identical declarations;candidate preconditions could weaken. KVM now refuses14 unmatched first/second-generation preparations and retains3 weaker-precondition controls and33 existing links. This is interface checking only:two bodies declaring the correct runqueue acquire/try-acquire,but performing neither,still cold-prepared. They are never installed or executed. Record the acceptance failure rather than promote matching strings to lock,IRQ,RCU or reference facts. All33 scheduler source roots are compared;3 native preemption-transfer stops remain,and65 source caller edges provide no closed floor. The [context-transfer follow-up/CSVs](../../../experiments/p-asm-files/context-transfer-20261018/analysis.md) now rejects unsupported transfers in the common compiler/L1 boundary even when declarations match. Both false transfers load but cold-prepare−91;the other18 cold controls and33 pure joint entries retain. The104 transfer-bearing native interfaces intersect46 historical linked names (3 scheduler/13 BusyBox);this safety tightening does not establish zero whole-image losses or positive state-effect proofs.

### 2026-10-19: an unflagged legacy pointer still consumes the RCU assumption

The [complete context-class binding replay/CSVs](../../../archive/experiments/p-asm-files/rcu-field-duty-20261019/analysis.md) withdraws a bookkeeping shortcut before any candidate guest or native publication. In verifier.c the RCU-available branch can clear trusted modifiers into deprecated plain PTR_TO_BTF_ID, while its no-RCU alternative adds PTR_UNTRUSTED. Absence of MEM_RCU therefore does not establish absence of a permission depending on RCU. Comparing old/new flags under the same ambient assumption missed this:36,864 host cases matched, but removing the assumption changes permissions in117 cases (first:flags0,nonnullable,untagged field,inside0/outside8). The replayable negative control now challenges every removed duty against that counterfactual; it rejects the unsafe shortcut. The original kernel source/guard remains. The separate generic registration of10 actual missing providers advances11 roots/admit10/lost0 and links1 new name;14 context refusals remain. Neither the bounded host differential nor matching metadata proves a native caller-held scope.

The October29 [verifier-first W2/CSV](../../../experiments/wk-whole-kernel/w2-tiers/analysis.md) checks source components with implicit runner RCU unavailable before ordinary pointer analysis. Their diagnostic tracing caller never executes at the native entry. Explicit locks still supply their scope. This rechecks permissions with the ambient assumption absent instead of clearing a duty after verification inside that assumption. The existing native-context refusal remains intact; the full KVM transaction then publishes and restores every entry with native-equal BusyBox output. Raw: `results/tier-w2/w2-transaction-v10/`.


October19 current-task continuation: the [whole-getter proof/CSVs](../../../archive/experiments/p-asm-files/current-producer-20261019/analysis.md) finds no global debug record for the retained current_task extern. The complete native GS-read→cast→return graph andgetter return DI agree with the actual per-CPU VAR/type/offset,andcan select the existing stock typed helper without binding writable storage. Check the caller logical ABI too. Six call sites change,but the45-name cut stays23 admitted/9 linked because context refusals persist. All49152 bounded native/helper pointer comparisons match;this task-context family does not prove hardirq,NMI,nested locking,field lifetime or caller-held RCU. Existing derived-field RCU duties remain mandatory. Ordinary tracing observers cannot call the component-only native boundary;the valid comparison uses the existing component syscall/test-run interface.

The [bulk-memory entry check](../../../archive/experiments/v-verifier/ENTRY-BULK-NULL-20261019/analysis.md) retains a native file-handle workload returning ENOSYS in both compiler arms. The canonical runtime358 configuration disables CONFIG_FHANDLE,so those syscalls cannot exercise the newly linked namespace/process filesystem entries. Their zero call counts remain unmeasured execution;the separate witnessed BPF-load workload does not establish their differential. The exact failed native outputs and configuration fact are extracted in[filehandle-controls.csv](../../../archive/experiments/v-verifier/ENTRY-BULK-NULL-20261019/filehandle-controls.csv).


The [October19 checked-import continuation/CSVs](../../../archive/experiments/p-asm-files/pointer-entry-20261019/analysis.md) finds source acquire/release annotations on two proposed providers andthree missing stock sleepability flags. Match source scopes by line andMD5,retain enforced sleepability,andreport unresolved duties at the actual selected native interface. The generic selector withholds the2 new imports with unsupported transfers;the14 others retain complete declarations and2 new sleepability requirements. All15 old/new registered sleepability flags already match in the linked image;53 source and12 selector host controls pass. This is conservative boundary selection,not proof that absence of annotations permits atomic calls or that shared-state compatibility is closed.


The [October19 cpumask public-API differential/CSVs](../../../archive/experiments/v-verifier/ENTRY-RECORD-BOUNDS-20261019/analysis.md) first refuses BPF workload loading because forward-only record declarations do not match the image kfunc prototypes in the retained libbpf. Dumping every image type instead reaches malformed unrelated generated dispatcher declarations. The shared workload helper now emits only requested genuine BTF types through libbpf into the compiler stream;no fake descriptors or canonical BTF copy is needed. BPF_PROG_TYPE_SYSCALL test-run also rejects a nonzero repeat field:use its normal zero default and repeat calls in the driver. Retain these setup refusals separately from the final24 matching KVM workload windows;only the sampled repeat establishes544 calls to each new compiled body.

The [RT original-credential follow-up](../../../experiments/rt-live/scheduler-arrivals-20261019-01-analysis.md)
loads andverifies3 original credential graphs,butin_group_p/in_egroup_p refuse
native cold binding with EOPNOTSUPP/execution_context. Source inspection finds
the implicit-RCU duty recorded when stock non-sleepable verification queries
the BPF runner's scope;the guest reply does not expose the finer auxiliary
flag,so retain that distinction. The final read helper contains a direct load,
not the initially suspected probe_read_kernel call. Do not add a helper
exception orerase a scope obligation based on the coarse errno. Corrected
native/compiled permission traffic passes12020 checks while these functions
stay native;that output is not their compiled execution. Source admission,
context eligibility andpositive original-entry hits remain separate.

The [October20 credential batches](../../../archive/experiments/rt-live/credential-batches-20261020/analysis.md) reproduce the implicit runner RCU refusal at actual getter entries, then repair the generated code: scalar pointer/current-task queries with no stores or potentially blocking calls acquire stock RCU protection and release it before every return and retained terminal failure. The compiler leaves plain scalar reads, pointer returns/escape, unknown calls, writes, existing scopes and atomic/volatile access unchanged, and invalidates callers' earlier memory-effect promises. Four published objects verify and bind afterward; ordinary non-root credential syscalls produce3,092 observed compiled entries and8,224 matching getter results across native/compiled workload windows. The native-context check and its RCU duty remain unchanged;17 compiler controls and375,000 existing context-path comparisons are bounded checks, not a proof of arbitrary query closure. The [October21 terminal/file batch](../../../archive/experiments/rt-live/pty-flag-source-batches-20261021/analysis.md) extends the same nonblocking class to plain integer stores while retaining pointer-store/escape, atomic/volatile and unknown-call exclusions. Independently verified `vfs_setpos` first refuses native publication with -95, then publishes with explicit stock RCU acquire/release around its unchanged reads and scalar stores. Twenty-five host compiler controls are bounded checks; seven KVM boots pass 21 native comparisons, but all four new entries remain cold and receive compilation/publication credit only. The [capability-writer batch](../../../archive/experiments/rt-live/capability-source-batches-20261021/analysis.md) exposes the same omission for a constant-size nonvolatile memset. Treat that intrinsic as nonblocking byte stores while retaining ordinary bounds/field checks; dynamic or volatile fills and unknown calls still refuse scope insertion. Thirty-two controls pass; the repaired writer publishes and records452 actual calls with native-equal capability transitions. The initial context refusal and unchanged pre-entry input remain recorded. The [inode-link batch](../../../archive/experiments/rt-live/inode-links-source-batches-20261022/analysis.md) finds source admission omitted the same interval for single entries, void returns and registered single-instruction atomic operations; READ_ONCE also prevented insertion. Add ordinary RCU acquire/release to these nonblocking bodies while retaining volatile loads exactly, pointer-store/escape exclusions and unknown-call checks. Forty compiler controls pass, and all four unchanged compiled source bodies verify and publish; actual new-entry counts remain zero, so filesystem comparisons receive no compiled-helper execution credit. The [directory-cookie batch](../../../archive/experiments/rt-live/directory-cookie-source-batches-20261022/analysis.md) extends the same check through an acyclic closure of outlined scalar readers, inlining their ordinary bodies so terminal paths release the entry interval. Noninterposable ODR definitions permit equivalent inlining; replaceable weak definitions, helper writes, blocking calls, recursion and pointer escape remain excluded. Fifty-five compiler controls pass; the seek body publishes and records1,536 actual calls with separate-native matching directory positions and resume cookies.

The [October20 constant-body measurements](../../../archive/experiments/eval/witnessed-constants-20261020/analysis.md) find witnessed return-only bodies without LLVM memory-effect attributes. Missing attributes are conservative information, not observed memory effects: the fixture inspects instructions without changing the Linux body or compiler passes. Loads, unknown calls and invalid NULL-pointer contracts remain excluded; native/BPF relocations and stock-JIT readbacks retain each priced source call.

The [real-file context trial/CSV](../../../archive/experiments/rt-linking/object-contexts-20261025/analysis.md) distinguishes task selection from object ownership: a held `/dev/zero` file retains its resolved callback in a workqueue and hard timer interrupt after selection clears; a kernel-worker open resolves globally. Both native and verified equivalent versions pass16,384 calls. Capture the actual operations-slot target before invoking it, retain the file through interrupt completion, and restrict the fixture to the known non-sleeping operation. Normalize `in_hardirq()` with `!!`: it returns a mask, not necessarily1. The fresh U reader retains operations-table callback returns and refuses0→7, so equivalent-body dispatch evidence cannot stand in for a semantic-change or benefit claim.

The [October 31 deferred-origin counterexample](../../../experiments/v-linking/l9/deferred-origin/analysis.md)
shows why retained callback ownership does not establish the queuing operation's
version. A Source-created object still executes Source callbacks when a Native
peer queues it, while an object initialized before publication stays Native
when queued under the selected rule. The required queue-origin control fails
after successful loading and publication. Constructor/lifetime controls remain
useful, but do not satisfy L9 inheritance. The same run exposed duplicated
stdout inherited across fork; the existing controller now line-buffers its
observations and prints the actual deferred results before checking them.

The [October27 V concurrent epoch/CSVs](../../../experiments/v-linking/concurrent-execution-20261027/analysis.md) adds two real Linux getter callers outside the replaced bodies. Each diagnostic thread owns its buffer and compares the initial logical value, avoiding direct layout reads while migration runs. Cold publication must retry a found frame or an unreliable busy stack before touching data; fourteen combined refusals retain a false snapshot flag, then the run completes 335 assertions and 246,001 measured iterations without value errors. These are controlled getter contexts on a dormant hardware driver, not a proof for active hardware, NMI/MCE or arbitrary future users. No check or counter is inserted into a Linux body.


The [source sleeping-marker regression](../../../archive/experiments/formal/formal-f8-sleep-order/analysis.md)
reproduces a certificate-order error: a function-level `might_sleep` marker
checked at entry misses a later held spin lock. Matching only the outermost
macro expansion also moves an empty `might_fault` call before a lock inside
the same macro. Bind diagnostics in the original CFG and retain exact token
positions for calls inside macros; unbound and conditional markers stay
unresolved. Focused host and KVM controls pass generated certificates through
the existing C checker. The guest executes that metadata checker, not an
unsafe source body, and this does not demonstrate whole-image admission.
Raw failing controls are `results/verifier-f8-sleep/before.log` and
`results/verifier-f8-sleep/nested-before.log`.
The [call-summary control](../../../archive/experiments/formal/formal-f8-call-blocking-states/analysis.md)
finds the same loss across a call: a may-sleep bit before exit releases rejects
unlock-then-sleep, while exit-only ownership hides a transient callee lock.
Retain the union of held resources across all blocking sites and keep inherited
release/reacquire losses. The unchanged C checker checks the resulting
permissions; the Lean union/frame lemmas assume faithful source transfer.


The [empty compiler-barrier control](../../../archive/experiments/formal/formal-f8-empty-barriers/analysis.md)
finds an unresolved resource summary for a balanced source lock because its
empty `asm volatile` barrier clears inferred ownership. Empty GNU assembly
without operands or branches and with only memory/condition-code clobbers
has no context transfer. Retain its ordering and clobber facts while carrying
resource state through it. This fact grants no SMP or lifetime proof and
removes no barrier from executable IR. Operand-bearing, branch and nonempty
assembly still need their actual effect contracts. Clang puts `asm goto` in
the CFG terminator; visiting only CFG elements omitted its effect entirely.
Use the same event handler for both placements. Generated host/KVM
certificates check balanced locks and preserve the rejection of sleeping
under a held lock; the guest executes the metadata checker only.


The [declared source-duty control](../../../archive/experiments/formal/formal-f8-declared-contracts/analysis.md)
reproduces a missing RCU obligation: the source join preferred a visible empty
body and lost its `__must_hold(RCU)` declaration. The unchanged checker then
accepted a certificate without that duty. Keep declaration requirements and
exclusions at entry even when a body is available, and check promised
acquire/release effects against the derived body. Do not manufacture ownership
from an annotation on an empty body. External primitive effects remain Native
trust premises. The focused host/KVM controls use the actual kernel context
annotation header and generated certificates; they execute the existing C
metadata checker, not the source functions or BPF bodies.


The [shared-annotation control](../../../archive/experiments/formal/formal-f8-shared-context-tags/analysis.md)
finds that the kernel context header retained exclusive annotations but dropped
shared acquire/release and conditional-acquire annotations when warnings were
off. RCU source APIs use the shared forms. Retain distinct shared BTF tags in
both annotation modes and decode them once with the shared BTF context decoder,
keeping the shared bit in source effects, argument-role readers, member
forwarding and atomic-region derivation. REVIEW-009 found that the old exact
prefixes in the other readers silently withheld argument contracts. The
[call-boundary regression](../../../archive/experiments/verifier-call-boundary/analysis.md)
uses the same actual kernel-macro fixture for those readers and cold entry
compatibility. Shared acquire/release modes must balance, including retained
regions. Matching transfer declarations still cannot prove an implementation;
precondition weakening retains its existing cold policy. Prefer semantic Clang attributes over their BTF copies
so one acquisition does not become two. The [resource-list control](../../../archive/experiments/formal/formal-f8-context-resource-lists/analysis.md)
finds that treating a variadic BTF payload as one name loses all listed duties.
Bind each direct identifier and retain empty or compound elements as unresolved.
Validate an atom before declaration lookup, so an empty name cannot bind an
unnamed parameter. A caller holding only one required scope still fails. Conditional ownership still needs its
return-path proof; a shared annotation grants no exclusive write authority.
Focused source and KVM certificate controls preserve the missing-scope
rejection. Executable LLVM graphs match with context tags suppressed; no
source body or BPF body executes in that guest control.


The [source alias controls](../../../archive/experiments/formal/formal-f8-source-resource-aliases/analysis.md)
find both a lost read-only lock alias and an incorrectly complete summary
after a pointer parameter's address escapes. Substituting every initializer
would also misbind changed, skipped-initializer and shadowed locals. Use
Clang's read/escape facts and initializer dominance, keep declaration identity
within a capture, and leave missing evidence unresolved. Resource addresses
must retain their type: argument copies and pointer slots are not caller lock
objects. The shared source binder supplies no lifetime or write permission.
Focused host/KVM controls check generated metadata; source functions and BPF
bodies never execute in that guest control.

The [builtin pointer round-trip controls](../../../archive/experiments/formal/formal-f8-pointer-identities/analysis.md)
reproduce a lost lock identity through `&*p` and a false address escape for
`*&p`. Normalize only builtin opposite unary pairs in the shared binder;
Clang's pointer-use reader must still inspect the final use, so writes and
actual address escapes remain unsafe. A remaining dereference is a load,
not a resource identity. This changes source metadata only and supplies no
pointer lifetime or write grant. Focused host/KVM checks execute generated
certificates through the existing C checker, not source or BPF bodies. The
[zero-index controls](../../../archive/experiments/formal/formal-f8-zero-index/analysis.md)
extend that same binder: typed builtin `p[0]` selects the same object as
`*p`, so address/member round trips can reuse the original resource. Bind the operand once before normalization; substituting caller
arguments again confuses argument positions. Keep unknown/nonzero indices,
array-object bases, copied parameter storage and unproved loads unresolved.
Zero offset does not supply ownership, bounds, lifetime or write permission;
actual index effects and partial overlaps remain obligations.

The [source IRQ-assertion controls](../../../archive/experiments/formal/formal-f8-irq-requirements/analysis.md)
find that IRQ-disabled assertions stayed unresolved while IRQ-enabled
assertions disappeared from otherwise complete summaries. Capture both
existing Linux assertions and carry their duties through source CFGs and
calls into the same context checker. They check its current state, without
changing it or assuming that the assertion made it true. An empty nested
macro still has CFG points from its own expansion; trace exact expansion
ancestors instead of merging every token in an enclosing macro. Original
entry facts and opaque Native effects remain premises. Focused KVM checks
execute the metadata checker, not source assertions or physical IRQ changes.

The [capability-assumption controls](../../../archive/experiments/formal/formal-f8-source-assumptions/analysis.md)
find that function `assert_capability` annotations and statement assumptions
could disappear while their summaries remained complete. Retain assertion
BTF metadata in both annotation modes; treat the semantic attribute and its BTF
copy as one required caller capability, never an acquisition. For statement
macros, bind the actual typed AST expression by its source argument endpoints
and keep its original CFG point. This covers nested macro arguments and lock
fields/aliases without parsing display names. Missing evidence, escaped slots
and loaded pointers stay unresolved. Focused KVM controls check generated
metadata; no source function or BPF body executes.

The [cold-entry integration control](../../../archive/experiments/formal/formal-f8-assertion-entry/analysis.md)
finds that the distinct assertion tag added by that source change is unknown
to cold entry matching, so even matching unchanged metadata fails. Emit the
existing caller-precondition tag for the same duty instead. Keep Clang's
semantic assertion attribute and the existing cold restrictions on added
requirements and transfers. The compiler/kernel matcher tests now also read
actual source-header BPF ELF inputs; the same test code runs in guest userspace.
This is metadata integration evidence, not kernel publication or BPF execution.

The [global IRQ-sharing controls](../../../archive/experiments/formal/formal-f8-global-irq-sharing/analysis.md)
find that a task function retained an ordinary lock kind while a separate
interrupt handler used the same global lock. Join known source uses by scoped
global storage and overlapping ranges, following typed call bindings even
when resource effects remain incomplete. Keep identical header-local names
separate across units; unknown extents are not proof of disjointness. A
visible empty exclusion body proves no use, while an opaque exclusion
contract alone does not. The existing checker enforces the stronger IRQ-state
duty; metadata execution does not prove physical IRQ or NMI behavior.

The [typed lock-diagnostic controls](../../../archive/experiments/formal/formal-f8-lock-diagnostics/analysis.md)
find unbound held markers and missing held-once/not-held duties. Use the shared
typed argument binder and original CFG point for the diagnostic family; read
mode remains metadata, not write permission. A local not-held check must not
be exported blindly as entry absence: a preceding release can establish it.
Keep the pointwise exclusion check and infer entry absence from initial
resource assumptions. Conflicting entry duties and still-held exclusions
continue to fail. Focused KVM controls execute metadata checks only.

The [source IRQ-transition controls](../../../archive/experiments/formal/formal-f8-source-irq/analysis.md)
find valid CLI/STI lock scopes unresolved and an entry/exit call summary
unable to describe a brief enable before disable. Share the existing MC
decoder with the source reader; preserve typed callee action graphs in
analysis metadata and follow source-block/IRQ-state pairs through joins and
loops. Retain each intermediate and return state for the unchanged checker.
Executable functions and calls stay intact. Source/MC/code-generation
correspondence remains a premise; KVM executes metadata checks, not privileged
IRQ instructions. Saved-state restoration remains open.

The [source flags-read controls](../../../archive/experiments/formal/formal-f8-source-flag-reads/analysis.md)
find a plain RFLAGS read unresolved and its output field store absent from
source facts. Reuse the existing MC snapshot decoder, keep IRQ state unchanged,
and retain all GNU assembly outputs through normal typed store facts, plus
reads for read/write operands. Do not turn a flags read into IRQ disable or
a saved-state token. Output values, conditional restoration and assembly
memory/lifetime proofs remain unresolved; guest evidence is metadata only.

The [saved-flag value-flow controls](../../../archive/experiments/formal/formal-f8-saved-flag-flow/analysis.md)
find that unrelated source branches cannot establish conditional restoration.
Carry only typed IF-bit facts from the actual snapshot through copied integer
values and source-call bindings. Retain Clang conversions and value precision;
capture reads where they occur, so a later mutation cannot rewrite an earlier
value. Clear declarations and automatic lifetimes, use fresh call analysis
names, and keep escaped/volatile values unknown. Proved predicate truth can
remove a source edge; an unknown mask or unbound argument must retain its
paths. This neither acquires a resource nor proves reference lifetime. The
source/value/pruning correspondence remains a premise; KVM checks metadata.

The [compound-update controls](../../../archive/experiments/formal/formal-f8-source-compound-updates/analysis.md)
find a lost saved IF relation after a bitwise compound assignment and a
missing field input read. Retain the update's read point, Clang computation
and destination conversions, and its observed result through the existing
scalar path. At that stage arithmetic values remained unknown. Unused field result metadata
must not pin values delegated to F7 range checks; a result used by source
control must retain its operator and operands. Paired projection controls
cover both cases. Guest checks execute generated metadata, not update bodies.

The [unsigned arithmetic controls](../../../archive/experiments/formal/formal-f8-unsigned-arithmetic/analysis.md)
use LLVM KnownBits for addition/subtraction only when Clang records an unsigned
expression type. Apply the promoted computation width before the destination
conversion, including `_BitInt` precision and modular wraparound. Do not infer
signed no-overflow from an unsigned destination. Unknown carry/borrow and
missing signedness retain possible paths; arithmetic does not itself disable
interrupts or acquire a saved-state token. Guest checks execute metadata, not
the source arithmetic or IRQ instructions.

The [source-shift controls](../../../archive/experiments/formal/formal-f8-source-shifts/analysis.md)
use the same KnownBits path for explicitly unsigned shifts. C promotes the
operands separately: retain a wide or narrow count's own precision and prove
all represented counts nonnegative and below the left width before calling
LLVM. Its transfer can discard poison shift amounts, so a zero left value or
hardware count masking cannot justify invalid C shifts. Negative narrow signed,
oversized wide and missing-type counts remain unknown. Guest checks execute
metadata; invalid source controls never execute their bodies.

The [increment-result controls](../../../archive/experiments/formal/formal-f8-increment-values/analysis.md)
reuse the captured update path for built-in integer values: postfix returns
the saved read, prefix the converted store. Do not reread a mutated local or
borrowed caller cell for a postfix result. Include the implicit int operand in
usual arithmetic conversions; narrow unsigned storage does not prove unsigned
computation. Keep C++ prefix lvalues unbound. Unused field results remain
F7 range duties, while returned prefix/postfix results retain their distinct
source protocol. Changing literal counters also require an abstract fixed
point: join bits common to incoming paths at each source/IRQ point and
requeue weakened facts, rather than enumerating every counter value. Keep
uncertain edges; neither an iteration cap nor an assumed loop bound supplies
a source proof. Guest checks execute metadata, not increment or IRQ bodies.

The [private flag-memory controls](../../../archive/experiments/formal/formal-f8-private-flag-memory/analysis.md)
find a missing relation across source helpers taking an automatic integer's
address. Stable pointer bits alone do not prove no capture. Close typed
source access/forwarding footprints and revoke them for opaque, escaping,
unknown or incompatible uses. Match actual scalar type, precision, storage
and address domain; equal size is insufficient. Aliased helper arguments
must name the same caller object, and frame setup must not clear borrowed
storage. Keep bare pointer memory unknown. An available helper's real store
replaces the saved value; it is not a read-only promise. Guest checks execute
metadata, and bounds/reference lifetime remain separate obligations.

The [source assignment result controls](../../../archive/experiments/formal/formal-f8-source-assignment-values/analysis.md)
reproduce a missing relation when a plain assignment is used as a value.
Capture its converted result at the actual store, including Boolean, `_BitInt`
and bit-field precision; do not reread the destination after later writes.
Chained results, returns and arguments reuse the compound-update transfer.
A direct short-circuit condition also needs Clang's logical CFG successor
truth labels: statement edges alone leave a false bypass even when the left
value is known true. Unknown branches still retain all paths. Captured integer
results do not publish their destination pointer; their actual store events
still check pointer and unknown-expression escapes. These are metadata facts,
not memory bounds, reference lifetime or a new source/code-generation proof.

The [source cleanup controls](../../../archive/experiments/formal/formal-f8-source-cleanup-calls/analysis.md)
reproduce an unknown effect for C cleanup attributes despite Clang retaining
the exact callback and CFG position. Record the existing implicit call rather
than discard it or add a wrapper. Reuse ordinary call contracts and typed
address binding, keep cleanup before lifetime end, and preserve reverse
order through returns, jumps and loops. Cleanup integer locals still need
the private pointer-use footprint. An integer parameter is copied local
storage, not an unstable pointer or caller ownership; only pointer values
need the pointer-stability check. Unknown callbacks/destructors stay
unresolved, and callback discovery establishes no reference-count proof.

The [object/address identity controls](../../../archive/experiments/formal/formal-f8-object-address-identity/analysis.md)
return to the cleanup control's overlapping resource-expression stop. A
source capability object and its typed address denote the same object;
keeping both as separate tokens loses a valid lock/release relation. Normalize
that exact object relation in the shared resource identity function. Keep
pointer-slot addresses separate from pointees and keep different/partially
overlapping subobjects unresolved. Mixed forms must still expose duplicate
acquisition, and neither by-value copies nor address spelling grant ownership.
This metadata identity establishes no pointer lifetime or write authority.
The [typed member-spelling controls](../../../archive/experiments/formal/formal-f8-member-spellings/analysis.md)
extend the shared binder to built-in arrow/dot/dereference forms after caller
substitution. Keep raw source control expressions and physical offsets intact.
An intermediate candidate exposed a false certificate when a field type hid
an unbound borrowed pointer load; unresolved load status must survive member
selection until a proved private binding supplies its value. Root the negative
fixture so an absent entry cannot hide that certificate. Mixed-spelling
release/reacquire remains a break in continuous protection.

The [read-only pointer-storage controls](../../../archive/experiments/formal/formal-f8-readonly-pointer-slots/analysis.md)
require both stable initialization and a closed read-only source footprint.
Use the existing pointer-use solver for scalar memory and pointer reads;
never substitute a pointer's initializer underneath its address. Keep that
storage separate until a proved load, and substitute caller values once.
Bare borrowed loads retain unresolved resource kinds, while the caller must
still supply lock ownership. Initializers must dominate cleanup CFG elements
as well as explicit uses; casts, mutation, volatile storage and escapes stay
unresolved. Known pointer identity proves neither target lifetime nor a new
reference. Conditional resource joins remain a separate obligation.

The [source pointer-return controls](../../../archive/experiments/formal/formal-f8-pointer-returns/analysis.md)
require every exit path to return the same canonical typed address through
stable inputs. Reuse the existing call resolver, binder and private pointer
footprint; preserve caller indices once and file-local global units. A known
address must not erase an opaque callee effect, an ownership precondition or
a release's lifetime invalidation. Fallthrough, differing returns, casts,
automatic/copied storage and unavailable bodies remain unbound. Returning a
loaded private pointer value does not publish the cell's storage; an unbound
borrowed load still supplies no resource kind or ownership.

The [conditional-address controls](../../../archive/experiments/formal/formal-f8-conditional-resources/analysis.md)
retain a conditional's typed condition and both arms in the existing source
producer. A resource identity needs equal proved pointer-arm identities;
its result type cannot hide an unbound load under a selected member. Keep
the condition's source calls/effects and the common storage extent, so a
known address cannot erase release invalidation or overlap restrictions.
Flow completeness and certificate availability are distinct: a balanced
unbound-load summary still has no proved resource kind or certificate.
Focused KVM checks execute the existing C metadata checker, not source lock
or pointer bodies.

The [ternary CFG control](../../../archive/experiments/formal/formal-f8-ternary-edges/analysis.md)
shows that a typed known condition still cannot prune an edge whose truth
binding is missing. Retain Clang's ternary true/false successors in the
existing CFG path; the existing KnownBits check decides feasibility. Reversed
arms and a deliberate IRQ toggle test successor direction, while unknown
masks and unbound helper arguments retain both paths. A mutation in the
selected arm must not replace the earlier captured condition read. Switch
[case/default controls](../../../archive/experiments/formal/formal-f8-switch-edges/analysis.md)
reuse the same edge-predicate transfer with actual converted case values and
ranges. Bind every source case and successor before filtering. A default is
the complement of covered case predicates, not the selector's Boolean truth;
missing predicates stay unknown. Scope copied predicates with source calls,
and keep fallthrough/goto edges independent of dispatch selection. Balance
the default disjunction instead of adding a case limit. The
[conditional-result controls](../../../archive/experiments/formal/formal-f8-ternary-values/analysis.md)
extend the existing KnownBits transfer: select an arm only when truth is
proved, otherwise intersect both converted arm facts. Preserve actual C
precision, Boolean conversion and signedness; a shared IF bit can survive
other unknown bits, while a truncated or unsupported selected value supplies
no restoration proof. Integer comparisons also need Clang's converted
operand precision/sign, not their `int` result type or the variable's original
declared type. Reuse LLVM KnownBits signed/unsigned comparison transfers;
missing signedness or an uncertain result keeps both paths. The
[comparison controls](../../../archive/experiments/formal/formal-f8-integer-comparisons/analysis.md)
exercise mixed-sign conversion, bit-precise and wide operands and unknown
ranges without assuming a relational entry fact. Guest evidence remains metadata-checker execution, not
physical IRQ execution. GNU omitted-middle conditionals bind an opaque common
value, rather than evaluating the source operand again. For integer results,
reuse Clang's common expression's captured read/call/update cells in both
condition and true-arm facts, retaining the actual true-arm conversion. Bind
the CFG condition through that same relation. The
[GNU conditional controls](../../../archive/experiments/formal/formal-f8-gnu-conditionals/analysis.md)
check a side-effecting call, postfix result, fallback mutation and sleep;
pointer-valued opaque operands remain unresolved. Serializing a common fact
must neither compose another call nor repeat a source update. Integer statement
expressions have a separate final-value binding: use Clang's
`getStmtExprResult()` and the existing captured read/call/update cell, including
trailing null statements. Cleanup can mutate or end the local storage after
that value is captured; forwarding the local cell would lose or change the
result. The [statement-result controls](../../../archive/experiments/formal/formal-f8-statement-values/analysis.md)
retain that order and keep unknown cleanup, sleep effects and pointer results
unresolved or rejected under the existing checker. Compiler
prediction builtins need their actual Clang builtin identity and converted
first argument; a symbol spelling or hint probability supplies no fact. Reuse
one AST binding for values, CFG effects and call discovery. Explicit source
attributes on the declaration or its arguments retain the existing contract
path; builtin identity cannot erase a recorded resource requirement. Preserve
every argument load/update/call at its CFG point. The
[prediction controls](../../../archive/experiments/formal/formal-f8-source-hints/analysis.md)
check mutation and sleep in other arguments, borrowed/private loads, ordinary
lookalikes and uncertain values even with probability one. Returning the
argument's captured read is essential after a later hint-argument mutation.

Immutable callback discovery still needs a dispatch relation. Reuse the existing
operations-table reader's actual target and bit offset; require matching storage
layout, qualifiers, configured unit and fixed source prototype before composing
its source body at the call point. A mutable initializer or signature pool is
not an exact target. Keep external/interposable definitions and unknown bases
unresolved. Callback effects can then retain the caller's IRQ state without
inventing an entry kind from an API or record name. The
[immutable dispatch controls](../../../archive/experiments/formal/formal-f8-immutable-callback-dispatch/analysis.md)
check these distinctions with the unchanged C checker in KVM; source/LLVM/image
correspondence and precise physical context inference remain premises/open work.

Clang `AtomicExpr` is neither an ordinary call nor a binary store. Ignoring it
let an atomic zero write leave a saved-IRQ value falsely intact: the committed
producer emitted restoration metadata that the unchanged checker accepted.
Independent atomic field controls also claimed complete memory-user facts.
Retain every atomic AST event and its typed address/operands at the actual CFG
point. Until its effects are modeled, keep resource flow and memory-user closure
unresolved and revoke private pointer-use assumptions. The
[source atomic report](../../../archive/experiments/formal/formal-f8-source-atomic-effects/analysis.md)
separates baseline metadata acceptance from physical execution; no unsafe body
ran. The earlier pointer-storage draft exposed the same AST omission: its
`__atomic_store_n(slot,&other)` control produced false balanced metadata which
the unchanged checker accepted. That unsafe intermediate producer was not
committed. The separate pointer-storage binding now lands with atomic effects
explicit and unresolved; keep them visible instead of trusting a missing event.

Execution kind and sleep permission are independent fields of the existing
C/Lean context state. The source serializer formerly hardcoded task entries
as sleepable, even when the shared domain fact recorded only a kind. Keep
kind/permission pairs through the shared closure and emit each recorded state;
unknown permission retains both alternatives. Preserve pairs when joining
callers so a sleepable task alternative and a non-sleepable boot alternative
cannot manufacture another permission. The
[recorded-sleepability controls](../../../archive/experiments/formal/formal-f8-recorded-sleepability/analysis.md)
check direct/recursive context closure, partial facts and the unchanged C
checker's sleep rejection in KVM. Controlled fixture permissions remain explicit
assumptions; they do not establish automatic physical entry discovery.

The [Source work namespace control](../../../archive/experiments/v-linking/l9/needed-holders/analysis.md)
first tried to configure `/proc/sys/net/core/bpf_jit_kallsyms` after entering a
network namespace. That global tracing control was absent there. The existing
guest launcher now enables JIT symbols in the initial namespace before the
Native, Source and peer workloads create their contexts. The original failure
is retained separately; the final worker trace and rollback pass in KVM. This
repairs test setup and supplies no verifier context proof.

The [Native result lifetime control](../../../experiments/v-linking/l9/native-return-lifetime/analysis.md) shows why an empty Native descriptor is not evidence that no code address escaped. A typed function-pointer result can remain in an object after the returning frame drains; the old descriptor retired and its provider unloaded. Reuse the existing BTF function-pointer resolver during code retirement. The corrected control keeps the private callback callable after rollback while its scalar peer retires. This conservative result-type rule supplies neither complete Native escape analysis nor automatic release on object close.

## Operation ordinals belong to the running BTF graph (2026-11-16)

CORE's AOT live loads rejected Native-prepared KOperation IDs that named
unrelated types in the image's BTF. A same-version kernel and an existing
operation name do not make numeric ordinals portable. The earlier will
observation is in coordination.md (November 15, 00:36); the phobos recurrence
and actual guest proof are in the [rebinding report](../../../experiments/perf/attribution/analysis.md#koperation-identity-across-native-and-aot-btf-november-16).

The compiler retains symbolic names in nonallocated object records and keeps
them aligned with IDs after Native preparation. The final shared loader binds
those names against the actual running graph. Descriptor-declared embedded
payload IDs move with the call immediate; translating only the immediate is
insufficient. The focused Native-prepared object uses 71262 on Native and
36760 on AOT, with successful execution and clone on both. Removing its names
retains Native execution and reproduces AOT EINVAL. Old objects without these
records require an input refresh through the existing compiler; the loader
cannot infer their names from foreign numbers. This is load relocation, not
an execution-context relaxation, verifier permission or coverage result.
