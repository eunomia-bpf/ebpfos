# W: original GS RMW write scope

## Question

Can the existing strict MC decoder expose original GS-relative RMW writes to the shared authority reader without granting an ordinary-pointer capability or changing emitted code? The motivating historical E6 observations were six field refusals at a per-CPU counter span. The fresh matched replay has only one such refusal in each arm; the historical six is not its baseline. This is supporting evidence for E6 and the agent self-change story; declarations or an advanced rejection are not a verified workload improvement.

## Setup

Product changes are 13 additions and 10 deletions in two existing modules. AtomicWriteFootprint appends a GS tag after conditionalValue. The RMW query returns it only after complete existing instruction/operand/address/width/flags checks and before IRBuilder. The common sourceAtomicStore consumer requires the existing sourceCpuTemplate predicate before either authority consumer sees a GS footprint. Original native VAR/layout/area-offset binding, storage bounds and actual L1 checks remain. The tag supplies no ordinary-pointer or selected-instance capability; the RMW value remains unknown. Default emission is unchanged. No function exception, extra ordinary-call instruction, Native-blob promotion, unchecked scalar-to-pointer cast, broad memory tag, loop cap, budget or new unit test is added.

Compiler sources are captured from main de4f9c146b6f1713da23ae8109399cac9d54f48c plus this patch. The full class retains all 4,887 canonical Native49/AOT51 roots, byte-identical BPF objects, frames, pools, driver, kernel and config; only the original-source authority table differs. Root outcomes come from loads.csv.gz, not manifests containing helpers. Before has 4,887 exact-dependency cache reuses; after executes all 4,887. Their times are not a performance comparison. Actual fixed-image verifier budgets are held unchanged.

The separate E6 path attempts all 206 retained C versions with the compiler snapshot captured from main and its effects tools. Its image/BTF remain Native48. Original authority retains all 97 native roots plus 86 successful current original lowerings. Eleven original type stages return124; these are pipeline faults, not safety or defect catches. Neither proposal body supplies original authority. Both arms use the same context and candidate objects. This is current-compiler replay on fixed images, not current-main kernel/verifier composition or a new whole-image share.

Raw output is results/uc2/w-scope-04/ and results/uc2/w-scope-04-e6/. Reusable inputs stay under /workspaces/uc2-inputs; private scratch is /var/tmp/uc2-w-scope, retired after all jobs and review. The SDK-only KVM launch minimum is12GiB per the maintainer, identical in both arms; it changes scheduling only. No tools.eval measure runs.

## Results

| Population or metric | Before | After | Newly verified | Lost |
| --- | ---: | ---: | ---: | ---: |
| Canonical class verified /4,887 | 14 | 14 | 0 | 0 |
| Class field-authority refusals | 1 | 1 | - | - |
| Affected-pair preflight target refusals /2 bodies | 2 | 0 | 0 | 0 |
| Affected-pair preflight verified /2 | 0 | 0 | 0 | 0 |
| Fresh E6 post-fix verifier + forward effects /103 | 1 | 1 | 0 | 0 |
| Fresh E6 field-authority refusals /206 versions | 1 | 1 | - | - |
| Established defect-caused pre-fix verifier refusals /103 | 0 | 0 | - | - |

The sole class field refusal remains vfs_open, type43150/offset64/size8. Its copied pointer span is not a GS RMW and receives no exception. All class verified names are identical. No plan target first verifies through this class, so E7 remains pending.

The focused preflight uses the prior step's retained compiled futex_private_hash_put bodies and authority table, extended only by the automatic original GS footprint. It is a separate controlled check, not the fresh E6 admission baseline. In fresh E6, the original lowered futex bodies already supply the same counter rows before this repair. The new original-Native GS declarations therefore add no merged-table rows for those functions. The five E6 functions adding merged rows are eventfs_iterate, hprobe_expire, release_task, copy_process and srcu_gp_start_if_needed.

The remaining E6 refusal is pair10's post-fix ftrace_find_rec_direct. Both its retained original Native body (original-cohort/7443.bc) and original lowered body have zero write-authority rows. The Native body performs hash/list reads and no stores or GS assembly. The proposed fix adds RCU/preemption-counter writes. Borrowing another function's counter permission would bypass original scope; this repair deliberately leaves the new write refused. This is refusal of a fix's added effect, not detection of the pre-fix race.

Each fresh arm offers183 benchmark bodies. Post-fix outcomes are1 verified,86 verifier refusals,5 loader faults without verifier logs,10 frontend/extraction stops and1 codegen stop. Pre-fix outcomes are1 verified,85 verifier refusals,5 loader faults,11 frontend/extraction stops and1 codegen stop. The ten loader faults are unresolved native externals, not verifier rejections. The same two existing positive loader controls run outside the103-pair denominator. No arm outcome or diagnostic changes.

By bug kind, both arms have the following identical post-fix results. The CSV records both arms explicitly; compiler/frontend stops are included in other stops.

| Bug kind | Pairs | Verifier + forward effects | Verifier refused | Loader fault | Other stop |
| --- | ---: | ---: | ---: | ---: | ---: |
| bounds_or_range | 11 | 0 | 5 | 1 | 5 |
| control_flow_or_recursion | 3 | 0 | 3 | 0 | 0 |
| hardware_compatibility_or_refactor | 3 | 0 | 3 | 0 | 0 |
| initialization_or_stale_state | 6 | 0 | 5 | 1 | 0 |
| integer_or_format | 7 | 0 | 7 | 0 | 0 |
| lifetime_or_resource | 13 | 0 | 11 | 1 | 1 |
| locking_or_concurrency | 25 | 0 | 24 | 0 | 1 |
| logic_or_policy | 28 | 1 | 24 | 2 | 1 |
| null_or_nullable | 4 | 0 | 3 | 0 | 1 |
| pointer_type_or_representation | 3 | 0 | 1 | 0 | 2 |

Only pair87, ring_buffer_iter_dropped (logic_or_policy), verifies on both versions. Forward old-to-fixed effects admission allows the fix. The reverse fixed-to-old comparison refuses affected_effect_not_covered: it detects a regression relative to the fixed body, not a verifier diagnosis of the original defect. The original logic bug remains verifier-admitted. No pre-fix refusal is established as defect-caused. Identical barriers on both versions and differing first barriers alone receive no such credit. In particular, regex_match_full retains loop refusals on both sides, trace_probe_match_command_args retains representation/extent refusals on both sides, and locking/lifetime fixes remain blocked by pointer or Native-contract obligations. The per-version CSV retains diagnostics and attribution notes.

Native49 source declarations grow1,853,423->1,884,496 (+31,073 rows in1,862 functions, none removed). The Native48 E6 context grows4,255->4,460 (+205 rows in5 functions, none removed). Rows include width partitions of original spans; they are not stores, admissions or verified-function gains. Source lookup and BTF derive all instances automatically.

The focused host reader sees no counter declaration before the change and eight legal partitions of the original four-byte span afterward. One real-pair KVM preflight loads both existing futex_private_hash_put bodies under both tables. Before, both report missing35081/81964/4 authority; after, both advance to the Native wake_up_var complete-memory contract refusal. Neither body is admitted. Four pre-existing upstream negatives retain actual verifier refusals: R15 invalid, R2/R0 unreadable and a write at R10+8. No bad body is executed or published.

The existing locked-RMW helper is run unchanged with its actual main and dedicated test pass: ten operations each compare100,000 native/lowered results; both four-thread sums equal400,000. Five existing unsupported controls, including unknown ordinary GS addressing, remain unmapped. This checks unchanged default emission, not new GS execution semantics.

## Execution deviations

The first field-tool link used an unavailable unversioned libbpf development link; it was rebuilt using the normal libbpf output. The host helper module has no automatic entrypoint, its test pass differs from the production asm-files plugin, and its shared link requires PIC libbpf. Those setup attempts supplied no passing test evidence. Only final host-rmw-status.json with main_invoked true and rc0 is counted; expectations and test material were unchanged. The SDK's UC2 output subdirectory routes to the repository raw-results directory while its existing cache directory remains in place. No active input was moved. These are setup corrections, not admission or bug-catch gains.

The Workspace container restarted at approximately 08:13 UTC on November 4. Both running E6 controllers disappeared and private scratch was cleared. All 206 frontend records, 185 selected roots, 35 partial compile records and completed KVM evidence survived under /workspaces. Recovery rebuilds the same captured compiler source snapshot and uses the existing compiler resume path before continuing the unchanged packaging, verifier and effects stages. Its actual lowering identities match none of the 35 interrupted records, so all 185 selected roots are compiled afresh: 183 compile and two arena_alloc_pages versions stop at the same compiler signedness assertion. The final arms share the restored compiler and objects. Recovery records kernel headers 1891ea03e9496adcbdf9d227d85d8cb2728ef8a9, also the captured commit gitlink; the original attempt has no separate header receipt, so binary-identical restoration is not claimed. The default 16 workers peak at20,893,392,896 bytes of sampled job RSS. The 21 frontend/extraction stops and the interrupted attempt's stage timeouts are pipeline outcomes, not safety catches. Missing scratch is not credited as reclaimed space. The restart cause is not established here.

## Limits and conclusion

Admission catches modeled bugs, not malice. Logic errors remain possible, as can locking or lifetime bugs outside the verifier model. Original destination authority does not prove a stored value, CPU-instance producer, lifetime, balanced preemption protocol, Native effects or functional correctness. The fixed Native48/49 contexts differ; comparisons are within each context only. No timing, peer isolation, scoped workload benefit or E7 result is claimed. The W query extends original-source authority without removing the remaining checks. It clears the focused legacy-object target refusal but changes neither full-population admission result. It does not yet establish E6 defect discrimination or the E7 workload story. The next W issue is the existing vfs_open pointer-copy span; no exception is granted to the read-only original ftrace function. 


## Cleanup

Reclaimed **3,144,179,712 allocated bytes** this step:683,192,320 from superseded Workspace outputs and2,460,987,392 from the finished private node scratch. Active process references and retained current input symlinks were checked before removal. No external hardlink blocks were counted. Prior-step cleanup and scratch lost during the container restart receive no credit. Receipts are cleanup.json, cleanup-old-builds.json and cleanup-final.json in the raw run directory. No other workstream's scratch or the shared source cache was removed.

The recovered scratch occupies2,460,987,392 allocated bytes at retirement, below15GB, and is now absent. Retained UC2 inputs have a conservative17,791,541,248-byte upper bound: the prior step's17GB conservative bound plus both complete current input directories, without subtracting deleted old outputs. A redundant full-input du diagnostic blocked in an old output directory; it was terminated and supplies no new total. Current-directory sizes and the conservative bound remain sufficient to establish the20GB input limit. All scientific jobs have completed.
