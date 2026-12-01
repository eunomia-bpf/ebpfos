# Parsed BTF does not make a kernel call available

Resolved BTF types and function IDs do not establish that the stock verifier
allows a call at a particular boot stage. Bootstrap needs the relevant
registration as well as type data, and registration still leaves ownership
and execution-context checks intact.

The [IRQ registration differential/CSVs](../../experiments/p-asm-files/native-irq-differential-20261012.md)
finds a build-side registration gap before boot: adding a native-list entry
changes the `__COUNTER__`-derived initcall section from `__419_42` to `__425_42`.
Reusing the old LTO initcall-order script leaves it orphaned despite the existing
flags body and FUNC prototype. Linux's `generate_initcall_order.pl` regenerates
the placement from the changed thin archive. The corrected image admits and
executes the new call in separate KVM, matching all 4,096 native-service pairs.
The original warning and failed setup are retained; no initial guest with the
orphaned registration was run. BTF presence alone did not verify this placement.

The [October15 typed-record boundary/CSVs](../../experiments/p-asm-files/pointer-record-abi-20261015.md)
repeats this trap after a coherent native rebuild: the old original-member
archive supplies stale source counters, including the checked-dispatch initcall.
The first linked image was not booted. Retain the prior source order, resolve
each selector against actual current symbols, and refresh only a unique
same-level/module/function definition; refuse missing, ambiguous, duplicate or
unaccounted ordinary initializers. All281 ordinary selectors and two separate
console initializers are accounted for; only the native-registration counter
changes. Five host controls and the corrected KVM registration run are retained
under `results/p-native-coherent-20261015/abi-frontier/`.

## What happened

The [October16 NULL-ABI bulk/CSVs](../experiments/p-asm-files/native-null-formals-20261016/analysis.md)
repeats this after rebuilding registration metadata. The first diagnostic
uses the compiler subset and changes the counter7732→7479;the kernel boots,
but registration never runs. Keep the complete catalog and append the two
exports,then resolve the retained order against actual archive symbols:
7732→7734,all281 selectors and two console initializers accounted for. The
corrected KVM image registers7,323 IDs with return0. Both the boot-without-
registration and corrected outputs remain in the cited run;BTF presence was
never counted as successful registration.

The [early BTF prototype](../../experiments/proto/archive/native-abi/bootstrap-btf-kfunc/analysis.md)
parsed the native test kernel's 2,418,571-byte BTF before workqueue
initialization. Both RCU function IDs had already been resolved at image link
time. A two-instruction constant component admitted and executed at all seven
boot observations, so the allocator, verifier and JIT could perform this small
load throughout the test.
On 2026-10-10 [71f5e770](https://github.com/eunomia-bpf/ebpfos/commit/71f5e770)
recorded Clang/LLD 18.1.3 and pahole 1.25, source kernel `c8da94d59`,
guest `Linux 7.1.8-px3-boot-btf #1 SMP PREEMPT`, four-vCPU KVM/512 MiB.
The native carrier uses image-linked BTF IDs and existing `bpf_check`/JIT,
executing admitted programs directly without descriptor publication.

Nevertheless, the four-instruction balanced RCU component rejected with
`-EACCES` and `calling kernel function bpf_rcu_read_lock is not allowed` at
each of the five points preceding the stock common-call registration. The
same bytecode and BTF IDs admitted immediately after that registration inside
`kfunc_init`, and its 37-byte JIT returned 74565. The later observation agreed.

Availability and ownership remain separate requirements. After registration,
the unowned unlock rejected with `unmatched rcu read unlock`, and the unfinished
scope rejected at `BPF_EXIT`, both with `-EINVAL`. Registration did not bypass
the verifier's RCU state checks.

One four-vCPU KVM boot produced 28 admission observations and nine admitted
executions. The print-only verifier diagnostic observer changed no admission
rule, analysis or budget. Exact source/compiler identity, overlay and compressed
serial evidence are in
`results/px3-bootstrap-btf-kfunc-20261010-02/`.
All nine admitted executions preserved IRQ/preemption state; invalid scopes
never executed. The [history report](../history/2026-10-10-proto-bootstrap-btf-kfunc-rounds.md)
retains the full controls. Initial native build failure remains in run `-01`.

The port-I/O MC rule encountered the same distinction on 2026-10-10 in [23a0c901](https://github.com/eunomia-bpf/ebpfos/commit/23a0c901).
Its matching image exposed all six new descriptor signatures in BTF and the
compiler found 68 bindings, but the first KVM load rejected at zero processed
instructions: `kfunc btf_id 32686 is not registered as a KOperation`.
The omitted L1 initialization registered neither the new descriptor sets nor
their typed proof-service sets. Adding both registrations and the existing
component filter bindings repaired availability; stock admission processed
560 instructions and 1,024 separate native/eBPF cases matched. No verifier
analysis or limit changed. The first rejected producer object was not retained;
its logs are diagnostic evidence only. The separate [failure-path retention lesson](failed-producer-object-retention.md) records that evidence gap and the family runner repair. Final objects, paired outputs and both
attempts are in `results/p-port-io-20261010.tar.gz`; the short
[assembly report and CSV](../../experiments/p-asm-files/BATCH.md) identify
13 independently admitted original bodies, rather than promoting pre-body
stops to admission. Native userspace I/O also required the actual image's
`CONFIG_X86_IOPL_IOPERM`; root permissions alone do not enable that API.

## Root cause

BTF describes a callable type, while allowed-call registration determines
whether this program kind may invoke it. The before/after observation keeps
bytecode and IDs equal and isolates that registration dependency. Ownership
checks then distinguish balanced scopes from unowned or unfinished ones.
The observed late initcall position is Linux's existing initialization
order, not proof that registration needs every preceding boot service.

## Options and trade-offs

Waiting for stock registration preserves acceptance and scope checks but
cannot establish an earlier bootstrap handoff. Moving registration earlier
could preserve its semantics only after establishing actual dependencies;
that was not tested, especially for pointer-taking or sleepable calls.
Pre-admitted self-contained code avoids this load-time dependency but does
not admit new components. A native loader witness helps isolate dependencies
at experimental effort; it is not the compiled verifier/runtime required
by [Design P1/P3/P7/P8](../../docs/design.md). Weakening allowed-call or RCU checks
would not meet that design. Console diagnostics make boot timestamps
unsuitable for latency comparisons; no bootstrap speed claim is made.

## Decision and rule location

[Design Bootstrap and context typing](../../docs/design.md) owns the end-state
handoff and compiled runtime; [AGENTS.md](../../AGENTS.md) keeps stock
semantics unchanged. Registration remains in place in this diagnostic.
Native multi-instruction RCU witnesses are not KOperations. Complete
bootstrap dependencies and an all-eBPF verifier/JIT remain unestablished.

## Notice it early

Check call allowance at the actual stage and program kind, separately from
BTF parsing and symbol IDs. Use balanced, unowned and unfinished scope
controls before/after registration, execute only admitted objects and retain
the real image identity. Avoid treating initcall order as a proven dependency.

## Related lessons

[Pre-admitted code versus loading](bootstrap-code-and-loader-dependencies.md),
[descriptor publication dependency](bootstrap-file-descriptor-publication.md),
[inherited protection versus local release](inherited-protection-and-local-unlock.md),
[instruction format](native-bpf-instruction-array.md).

[Failed producer retention](failed-producer-object-retention.md), [mixed compiler snapshot headers](../../docs/dev/lessons/frozen-compiler-header-layout.md#partial-source-snapshot-mixed-headers), [configured feature probes](feature-probe-configuration-mismatch.md).

## Existing-image hook filter, October 11

The [reference prototype](../../experiments/proto/archive/runtime/entry-object-reference/analysis.md)
rejected `bpf_obj_new_impl` in raw and typed tracepoint attempts `-02`/`-03`.
The old #63 image's project component filter ignored the function ID and
rejected unrelated generic services in the shared tracing hook. The source
hook is shared by tracing and raw tracepoint programs; these observations do
not establish that stock raw tracepoints categorically lack object allocation.
Switching to the separate stock TC hook reaches allocation/reference checks
without changing the image, registration sets or verifier. After independent
fixture repairs, final `-08` admits 130 programs and rejects the deliberately
unreleased reference for ownership, then executes native and compiled boots
separately. BTF presence, actual hook availability and ownership remain
separate facts. No new product permission flag or context rule follows.

## Caller registration after a native bulk, 2026-10-13

The [debug-register/XCR bulk/CSV](../../experiments/p-asm-files/native-xcr-debug-20261013.md)
registers all selected originals, but the actual debug-restore caller still
stops at the existing per-CPU read KOperation. Binary readback confirms FUNC
35152 is `bpf_ebpfos_kop_percpu_area_read64` in the same image; the guest says
it is unregistered before processing instructions. Registration of a declared
native set does not establish availability of unrelated compiler-required
operations. Preserve the actual image/program-type failure for U rather than
crediting emission or changing verifier semantics. The xstate caller separately
fails an ordinary `cr4_update_irqsoff` extern whose image FUNC exists (39816);
its real compiled body or declared native registration is still required.
Raw BTF queries, registration and caller logs:
`results/p-native-xcr-debug-20261013/`.

The [CR4 dependency bulk/CSV](../../experiments/p-asm-files/native-cr4-update-20261013.md)
registers that original dependency and the paired source load moves past it.
The next `__tracepoint_write_msr` extern failure has a different layer:
image VAR 30394 exists, but the caller object has no corresponding VAR BTF.
Registering more functions cannot restore missing caller object metadata.
The canonical control also retains its real `__do_trace_write_msr` dependency;
its image FUNC alone does not satisfy the ordinary caller. The unchanged
verifier sees neither body yet. Actual image/object readback and both source
arms are in `results/p-native-cr4-update-20261013/`.

## Shared instruction filters rejecting native dependencies, October 15

The [RT RNG-entry check/CSVs](../archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md)
recurs after the declared native set is registered for component replacement.
Both registrations return zero, but `get_random_u64` still refuses after 139
processed instructions. Temporary KVM tracing records the native filter's
correct replacement context and zero verdict, then the existing per-CPU store
filter's one verdict for the unrelated RNG ID. The arithmetic filter has the
same unconditional context check by source inspection. Each now checks its own
ID sets before enforcing the unchanged context restriction. No instruction
implementation, memory proof, verifier budget or allowed store context changes.
The final KVM pair executes original address randomization through the checked
native call; 12 load-only controls preserve per-CPU template rejection in allowed
contexts and registration rejection in unmarked raw/ordinary tracing contexts.
The initial control fixture's missing scalar argument remains raw and gets no
template-check credit. Final BTF numeric IDs change on relink; the preceding
comparison is rerun on that same image instead of reusing older numeric IDs.
Raw `results/rt-random-filter-diagnostic-20261015-02/`,
`results/rt-busybox-random-link-20261015-02/` and
`results/rt-random-filter-contexts-20261015-02/` retain the separate observations.

The [WK common-native handoff/CSV](../history/wk-runs/wk-common-native-handoff-20261015T1530Z.md) initially finds zero registration rows in P's retained serial console, which booted with `loglevel=3`. The same actual guest's captured kernel log contains one successful5,895-ID registration. Read the recorded dmesg/kernel-log output before inferring registration failure from a quiet console; retain both observations and the actual boot/BTF identities. This is a host readback and queued matching-image transition, not another bootstrap or source admission.


## A newer native aggregate needed its original prototype additions, 2026-10-16

The [PP field-policy integration/CSVs](../archive/experiments/pp-process-versions/field-analysis.md)
reuses P's surviving aggregate after the older borrowed aggregate is retired.
Its compiled registry contains7,374 entries, but the retained RT BTF lacks
five newer boundary functions. The image boots and native PP passes;
registration returns-22,118 compiled loads refuse, and only154 of272 shared
bindings activate. A successful boot and byte-identical compiled sections do
not establish call availability. Preserve that failed guest, append the new
aggregate's missing original function/type closures against immutable old
BTF, and use its complete catalog. Seven missing FUNCs add16 deduplicated
records without changing old IDs or contracts. The corrected pair registers
all7,374 IDs with return0 and restores all272 shared bindings. The runner
now reports a short active set before attempting to read the absent PP
result, rather than obscuring registration failure as a missing output file.
No verifier rule, budget or native interface is relaxed. Raw failed and final
guests remain under `results/pp-field-20261016-02/` and `-03/`.


The [October17 formatted-list adapter](../experiments/p-asm-files/native-formatted-lists-20261017/analysis.md) repeats the stale-selector trap:30 added bindings move native_init’s counter8882→8912. The first scoped boot omits registration and its eight disallowed-call verdicts receive no progress credit. Rebinding actual archive symbols with retained_order preserves all282 ordinary/two console initializers;only that selector changes. The corrected KVM registers8,501 IDs with registration=0,replacement=0,and only its paired body verdicts are credited.


The October17 [RT native direct integration/CSVs](../../experiments/rt-live/native-direct-analysis.md) repeats initcall loss when rebuilding an already-merged native IR member. Linux's source-object generator keys initializers by counter within each object;merged source counters collide,leaving197 selectors and omitting rootfs. The actual first KVM boot fails to start /init. Retaining the original source order and validating every current selector through the existing retained_order helper accounts for281 ordinary/two console initializers. The corrected image registers8459 interfaces and switches/restores343 entries under BusyBox. Both recipes and the failed boot remain raw;unchanged BTF records alone did not establish boot initialization.


The [8517-image scheduler queue/CSV](../history/wk-runs/wk-runtime-progress-20261015/linked354-scheduler-refresh.md) distinguishes compiler-definition metadata8252 entries from8517 actual live registrations;the preceding values were8194/8459,and both deltas are58. A host equality assertion confused these counters. Preserve the actual metadata andcite the matching-image KVM registration result rather than inventing265 entries orreusing the oldboot log. The follow-up canreference the published RT execution after its rawserial isretired;17 host controls cover that path without another registration boot.


The [8518-image queue and exact input CSV](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255/scheduler8518-queue.md) repeats this distinction: the matching registration control text emits8518 metadata entries,266 more than the preceding queued definition, while actual live registrations rise only8517→8518. Equal current totals do not make the counters interchangeable. The actual image archive also confirms the reused native frame input byte hash; no canonical frame IR is extracted again.


The [October17 NULL-dispatch registration/CSVs](../experiments/p-asm-files/null-dispatch-registration-20261017/analysis.md) repeats the counter trap:three entries move the native initializer8929→8932;the first real KVM boot never registers its native set. Resolve the retained order with the existing retained_initcalls tool against actual rebuilt archive symbols before LTO:all283 ordinary and2 console initializers remain,one selector refreshed. A separate duplicate-type failure still prevents the next scheduler load;only the final graph-repaired image registers8521 bindings and retains9 scheduler links. Keep both failures distinct from the passed handoff.


The [October18 bulk-adapter entry scope/CSVs](../experiments/p-asm-files/variadic-bulk-20261018/analysis.md) distinguishes another availability cause from missing prototypes:both RDMSR descriptor IDs exist in actual image BTF,and their source bodies admit in the syscall scope,but native tracing-entry loads reject them as unregistered KOperations. Native disassembly of rdmsr_context_filter confirms its exact SYSCALL(31)-only comparison;the shared source filter retains that policy. Preserve the context distinction before adding more bindings. This readback adds no kernel change,execution or admission;pure-instruction context compatibility and native caller scope proofs remain follow-up work.

The [October27 V journal epochs/CSVs](../experiments/v-linking/journal-epoch-20261027/analysis.md) repeat stale selectors when only the machine archive receives rebuilt `function_entries` IR: the initializer's counter/source-line suffix changes and its section becomes an orphan. Put that same rebuilt object into the source initcall archive too, preserving its original position, then let Linux regenerate the order before LTO. The corrected image registers the ordinary journal functions used by the real stock-loaded negative-control manager. The unresolved newer native-result helper in an earlier mixed-header attempt is a distinct host link failure; the executed overlay uses its frozen base's matching native-contract headers, with a separate current-header object compile.
