# Scheduler verification/link frontier — immediate route review

**Named verifier stops, ranked separately:**77 pointee(P/V),31 trust(U/V),22 scalar access(U/V),20 map write(U/V),16 nonwritable pointer store(U/V). These355 actual named rejections exclude94 unchecked bodies and115 runtime obligations. Extent67 is4 named/63 unchecked;entry42 isown-admitted linking. [All normalized named classes/owners/logic breakdown](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked249/verifier-stops.md).


**Linked in place:249/827. Compiled but unlinked:564.** Largest coherent switch:352 total/249 scheduler/134 BusyBox/13 VFS. Latest complete WK234507 remains813 compiled/323 own/81 closed;runtime's9 new links are all logic,0 wrappers. The gap partitions355 named rejects/94 unchecked/115 own-admitted runtime obligations. [Every current class/name/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked249/analysis.md). P's2-function switch is separate,not added to352. Current image8fea hasno individual-hit/call-cost measurement;EV339 hits belong to the earlier9fee image.

## One generic class per lane

| Lead | Class to take now | Class size | Required boundary |
|---|---|---:|---|
| P (including SC handoff) | Native argument pointee transport |77|77 named rejects;69 instrumentation/8 logic |
| V | Reference type/extent at arguments |67|4 named rejects/63 unchecked;retain actual allocation/type/nullable extent |
| P / RT (SC handoff) | Native entry argument/context transport |42|38 trace forwarders/4 logic;U/V retain the4 logic contracts |
| U | Referenced/trusted pointer provenance and lifetime |32|32 logic;31 named rejects/1 runtime obligation;retain actual lifetime/authority |
| U (SCH handoff) / P | Real-callee closure/provider joining |6|5 logic/1 init;actual callee repairs;no placeholders |

SCH's generic callback-address linkage rule advances10 scoped logic roots (9 primary callback-linkage roots plus find_lowest_rq after the separate CPU rule). **Linked240→240,0 new own admissions/complete graphs.** Actual next cause-first classes:code-pointer storage9(SC/U/V),callback FUNC_PROTO extent1(SC/P/V). Independent readback checks20 complete named triplets,416 real provider definition occurrences,13 global→local target bindings and unchanged field tables. These scoped next stops do not replace the frozen572-function census. [Every root/PC/real provider/owner](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/callback-linkage-readback.md).

SC's diagnostic replay finds **all38 trace callbacks in the42-entry class also lack a native entry trace site**. Context repair alone supplies0 publications through that interface;SC/P need context transport and RT needs callback publication without that site. The4 logic members have sites and retain U/V type/extent stops. [Independent132-output readback/CSVs](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/entry-obligations-readback.md). Primary cause counts below stay disjoint;these38 secondary obligations overlap the42 rows.

P's generic pointee transport now advances4/11 logic bodies in the80-member class;69 instrumentation and7 other logic modules stay identical. All4 next fail seq_vprintf format-map write requirements(U/V/P),so linked237→237,0 own/closure gains. [Paired source-stop readback](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/pointee-transport-readback.md). Whole-census rerun is queued;primary counts stay unchanged until it completes.

SCH's corrected-storage37-caller run joins3 recovered real providers:28 actual missing-dependency open stops(22 sched_balance_rq,SCH/U),8 named-root rejects,1 unchecked entry refusal;0 admissions/links. These37 exclude the newly reclassified38th dependency name. [Complete actual next-stop rank](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/callee-closure-readback.md).

The earlier coherent8459 rebase retained the same281/237 names on image1f87687bce82. All10 former rc−6 runtime boundary cases advance:5 root-admitted graphs stop at callee typed-write authority(U/V),4 logical provider ABI(SCH/U),1 result ABI(P/V);0 new links. The runtime obligation rows are refreshed,WK own verdicts preserved. Typed-write21→26,provider ABI1→5,native-entry ABI11→12;old boundary10→0. Current-image hits and per-call prices are unmeasured;older EV281 observations remain separate. [Raw twenty-copy readback/CSV](../../docs/history/wk-runs/wk-runtime-progress-20261015/catalog8459-readback.md).

P's8 generated stock-__str interfaces include seq_vprintf for the4 later format-memory stops,but coherent8459 registration and actual scheduler caller measurements remain pending. Static8-body instruction/relocation comparisons add0 extra instructions;no new admission/link/per-call price. [Handoff/counts/refusals](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/string-contract-handoff.md).

U's balanced source-spinlock/stock-RCU rule advances6/21 logic bodies. Its subsequent source-induction rule restores37 per-unit declarations across11 roots and advances4 of those6 past field authority to same-instruction pointer-representation refusal(U/V);15 destination/2 stored-value failures remain. Both prior-admitted rwlock controls stay admitted. **Linked237→237;0 new own admissions/losses.** [RCU paired checks](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/atomic-rcu-readback.md),[induction paired checks/tables](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/induction-readback.md). These are6 distinct advancing originals,not10. Active batches predate both rules;serial successors coalesce them. Primary counts remain frozen pending the complete rerun.

U's subsequent original-pointer-path rule f4355f329 advances add_wait_queue and add_wait_queue_priority from list.h161 atPC53 to list.h164 atPC69. Both still refuse pointer-representation states;0 admissions/losses/new eligible graphs. All21 class bodies and2 admitted rwlock controls are paired;46 accepted logs/ELF/field-table hashes check,6 original wrong-table attempts stay excluded. These2 belong to the preceding6/4 advances:6 distinct originals advance across the three rules,not12. Current coherent scheduler239→239 for this rule;primary counts stay frozen. [Exact paired readback/CSVs](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/pointer-paths-readback.md).

RT's later admitted-frontier refresh links set_task_cpu: **237→238 scheduler,281→282 total,72→73 BusyBox**;1 logic/0 wrapper gain. All preceding281 records remain unchanged. Eight old opaque/unjoined stops now expose scalar/void result contracts(P/V/RT),migrate_disable tracing attach policy(RT/P),and set_next_task_idle adds1 runtime pointee refusal(P/V). The571 gap is333 rejected/121 unchecked/117 WK-admitted runtime obligations;WK own/closure flags stay unchanged. [All68 actual loads and switch journals](../../docs/history/wk-runs/wk-runtime-progress-20261015/admitted-refresh-readback.md). Current-image hits/prices remain unmeasured.

SCH's subsequent normal-LLVM frame layout emits real sched_balance_rq at488B below512B,then22 caller graphs stop at20 __percpu_area physical-type joins(SCH/U),1 root frame-reference contract(U/V),1 native _Bool-pointer contract(P/V). Provider compile is not admission;current scheduler238→238,0 new links. Two final logical verdicts have4 additional saturated-log diagnostic retries. [Actual graphs/scopes/PCs](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/frame-packing-readback.md). Primary gap counts stay unchanged pending the complete rerun.

SCH67e99f0cd subsequently clears all20 physical-type joins;all22 actual caller graphs emit with real provider bodies. Completed e7b53b677 gives8 named roots admitted/14 rejected,0 complete graphs/links;54 actual loader attempts include31 log retries across4 KVM boots. All8 safe roots then stop in a real compiled callee;the separate sched_balance_rq map-input probe stops before named checking. Largest next stops:frame reference4(U/P/V),native pointer shape3(P/V),typed-write3(U/V),scalar pointer3(V/U),trust3(U/V). Current coherent scheduler239→239 for these rules;the frozen WK census/primary gap stays unchanged. [Independent exact-subprogram/ELF/receipt readback](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/physical-types-final-readback.md).

RT's BusyBox8459 intake subsequently links40 more originals together: **238→239 scheduler,282→322 total,73→113 BusyBox,6→8 VFS core**. set_next_task_idle is1 logic/0 wrapper gain;its new source graph passes real rq rather than the earlier rejected stack address,so this is not an isolated compiler repair. All282 earlier records remain exact. Removing that admitted runtime obligation gives570=333 named rejected/121 unchecked/116 admitted with runtime obligations;pointee81→80. Later runtime host refusals for six other scheduler members retain their exact details without replacing frozen WK named verdicts or primary classes. [All272 actual loads/123 next stops/6598 entry checks](../../docs/history/wk-runs/wk-runtime-progress-20261015/busybox8459-readback.md). Individual current-image hits/prices remain unmeasured.

Assignments identify the first generic rule to work on,not predicted admission gains. After each rule publish **linked in place before→after**,named admissions and real closure delta;split logic from tracing wrappers. RT offers every newly eligible function at its next switch point. Do not wait for module-wide admission. A compiler-only advance or a successful helper-body compile receives0 link credit.

Uncompiled internal __schedule,sched_balance_rq,wake_q_add each block543 potential source closures among the570(overlap);actual current preparation stops name __schedule30/set_rq_offline9. [Callee ranking](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/internal-blocking-callees.csv),[direct preparation failures](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/call-binding-blockers.csv). These are not execution frequency or promised gains. SC's storage fix recovers the same3 host compilations,0 original admissions measured. Its8459-interface image has now passed WK4CPU/4GiB registration/guard readback and is active in scheduler221501 and queued after BusyBox205113. That SC image step adds0 links;its WK post-image admission delta is pending. [Verified queue](../../docs/history/wk-runs/wk-final-storage-catalog-20261016T213741Z/handoff.md). SCH's latest27 source-boundary advances/10 more providers lead to11 runtime offers,all refused:U/V10 stops,P/SC missing sugov_work BTF1. [Every actual next stop](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/boundary-provider-readback.md). SCH's next7 C-import emissions yield5 admitted roots blocked in a real callee(U/V),1 root pointer-store reject(U/P),1 unchecked entry-context refusal(RT/P);0 new links. [Actual subprogram attribution](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/c-input-readback.md).

## Every class,including explicit assembly/opcode/dependency rows

| Normalized cause | Count | R/U/A | Owners |
|---|---:|---:|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 77 | 77/0/0 | P / V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 67 | 4/63/0 | P / V |
| link: native entry argument contract | 42 | 0/0/42 | P / SC / RT; U / V |
| ownership: # must be referenced or trusted | 32 | 31/0/1 | U / V |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 26 | 11/10/5 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 22 | 22/0/0 | U / V |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 20 | 20/0/0 | U / V |
| other: pointer store: destination is not writable | 16 | 16/0/0 | U / V |
| other: # type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 15 | 15/0/0 | U / V |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 13 | 3/10/0 | P / V |
| memory_bounds: access beyond BTF type bounds | 13 | 12/0/1 | SC / V; U / V |
| link: native entry ABI selection refused | 12 | 0/0/12 | P / V; SCH / RT / P |
| btf_metadata: pointer store: stored value is not a BTF pointer | 10 | 8/0/2 | U / V |
| link: outside live core text | 10 | 0/0/10 | RT |
| global_linkage: callback function not static | 9 | 9/0/0 | U / V |
| link: no native entry trace site | 9 | 0/0/9 | RT; SCH / RT |
| link: CPU root requires symbolic source emission | 8 | 0/0/8 | P / U |
| link: replacement result requires scalar or void | 8 | 0/0/8 | P / V / RT |
| other: # type=scalar expected=fp | 8 | 8/0/0 | U / V |
| pointer_provenance: Possibly NULL pointer passed to trusted arg2 | 7 | 7/0/0 | V |
| dependency not compiled | 6 | 0/6/0 | P / U / V / SC |
| link: dependency not compiled in runtime offer | 6 | 0/0/6 | SCH / RT |
| lock_state: terminal effect cannot be used inside bpf_rcu_read_lock-ed region | 6 | 6/0/0 | WK |
| other: # is ptr___btf_global_storage_7554 invalid variable offset: off=#, var_off=(#; #) | 6 | 6/0/0 | U / V |
| return_abi: At subprogram exit the register # is not a scalar value (ptr_) | 6 | 6/0/0 | P / V |
| link: compiled call source ABI mismatch | 5 | 0/0/5 | SCH / P / V; SCH / U |
| other: # is ptr_root_domain invalid variable offset: off=#, var_off=(#; #) | 5 | 5/0/0 | U / V |
| other: # is ptr_sched_dl_entity invalid negative access: off=-# | 5 | 5/0/0 | U / V |
| other: # type=mem expected=ptr_, trusted_ptr_, rcu_ptr_ | 5 | 4/0/1 | U / V |
| memory_alignment: misaligned access off (#; #)+# size # | 4 | 4/0/0 | U / V |
| other: # is ptr_housekeeping invalid variable offset: off=#, var_off=(#; #) | 4 | 4/0/0 | U / V |
| other: # is ptr_list_head invalid negative access: off=-# | 4 | 3/0/1 | U / V |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 3 | 3/0/0 | U / V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 3 | 3/0/0 | U / V |
| offset_bounds: math between ptr_ pointer and register with unbounded min value is not allowed | 3 | 3/0/0 | U / V |
| offset_bounds: math between untrusted_ptr_ pointer and register with unbounded min value is not allowed | 3 | 3/0/0 | U / V |
| other: # cannot write into rdonly_untrusted_mem | 3 | 3/0/0 | U / V |
| other: # is ptr_cpumask invalid variable offset: off=#, var_off=(#; #) | 3 | 3/0/0 | U / V |
| other: # type=fp expected=ptr_, trusted_ptr_, rcu_ptr_ | 3 | 3/0/0 | U / V |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 3 | 0/3/0 | U / V |
| other: # type=rdonly_untrusted_mem expected=ptr_, trusted_ptr_, rcu_ptr_ | 3 | 3/0/0 | U / V |
| other: arg1 expected pointer to func | 3 | 3/0/0 | U / V |
| other: pointer store: stored value is untrusted or expired | 3 | 3/0/0 | U / V |
| return_abi: At subprogram exit the register # is not a scalar value (trusted_ptr_) | 3 | 3/0/0 | P / V |
| return_abi: At subprogram exit the register # is not a scalar value (untrusted_ptr_or_null_) | 3 | 3/0/0 | P / V |
| field_authority: pointer store: field authority missing for func## type=# off=# size=# | 2 | 2/0/0 | U / V |
| global_linkage: load succeeded without independent global-root prototype verification | 2 | 0/2/0 | P / V |
| link: runtime dispatch target set unestablished | 2 | 0/0/2 | SC |
| memory_bounds: invalid access to memory, mem_size=# off=-# size=# | 2 | 2/0/0 | U / V |
| no_diagnostic | 2 | 2/0/0 | WK |
| other: # is ptr_hrtimer invalid negative access: off=-# | 2 | 2/0/0 | U / V |
| other: # is ptr_wait_queue_entry invalid negative access: off=-# | 2 | 2/0/0 | U / V |
| other: kernel function kfree args## pointer type UNKNOWN  is not supported | 2 | 2/0/0 | U / V |
| other: pointer store: immediate is not a nullable null pointer | 2 | 2/0/0 | U / V |
| btf_metadata: pointer store: incompatible BTF pointee | 1 | 1/0/0 | U / V |
| link: emit refused (rc 1; retained detail unavailable) | 1 | 0/0/1 | WK / RT |
| link: tracing attach policy refusal | 1 | 0/0/1 | RT / P |
| memory_bounds: access beyond the end of member util_est (mend:#) in struct sched_avg with off # size # | 1 | 1/0/0 | U / V |
| offset_bounds: math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 1 | 1/0/0 | U / V |
| other: # is ptr___btf_global_storage_1651 invalid variable offset: off=#, var_off=(#; #) | 1 | 1/0/0 | U / V |
| other: # is ptr_callback_head invalid negative access: off=-# | 1 | 1/0/0 | U / V |
| other: # is ptr_cpudl_item invalid variable offset: off=#, var_off=(#; #) | 1 | 1/0/0 | U / V |
| other: # is ptr_cpufreq_policy invalid variable offset: off=#, var_off=(#; #) | 1 | 1/0/0 | U / V |
| other: # is ptr_cpupri invalid variable offset: off=#, var_off=(#; #) | 1 | 1/0/0 | U / V |
| other: # is ptr_sched_entity invalid negative access: off=-# | 1 | 1/0/0 | U / V |
| other: # is ptr_task_struct invalid variable offset: off=#, var_off=(#; #) | 1 | 1/0/0 | U / V |
| other: # type=untrusted_ptr_or_null_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 1 | 1/0/0 | V |
| other: arg2 expected pointer to func | 1 | 1/0/0 | U / V |
| other: cannot access ptr member enqueue_task with moff # in struct sched_class with off # size # | 1 | 1/0/0 | WK |
| other: kernel function __do_once_start args## pointer type INT _Bool is not supported | 1 | 1/0/0 | U / V |
| other: kernel function trace_print_bitmask_seq args## pointer type UNKNOWN  is not supported | 1 | 1/0/0 | U / V |
| pointer_provenance: # pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 1 | 1/0/0 | V |
| pointer_provenance: # pointer arithmetic with <<= operator prohibited | 1 | 1/0/0 | U / V |
| return_abi: At subprogram exit the register # is not a scalar value (scalar_or_null) | 1 | 1/0/0 | P / V |
| return_abi: At subprogram exit the register # is not a scalar value (untrusted_ptr_) | 1 | 1/0/0 | P / V |
| inline assembly | 0 | 0/0/0 | P |
| unimplemented opcode | 0 | 0/0/0 | U |

The current full table sums564;it does not count unchecked bodies as named verifier rejections. “No diagnostic” rows remain visible rather than invented causes. Source compilation and image identities,actual global callee bodies,raw receipts and unchanged budget caveat remain in the [completed census](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T221501Z/joined-readback.md). Historical2048 subprograms differs from upstream256. Raw `results/wk-sched-compiler-refresh-20261016T211428Z/sched/` is cited by the completed analysis/CSVs;this route review only reaggregates those committed rows and adds0 compiler/KVM/link/timing calls or new raw run. Scheduler per-call prices remain unmeasured;the separate filesystem/UART measurements keep their own scopes.

211428 removes the duplicate-storage helper link stop for force_compatible_cpus_allowed_ptr;guest libbpf now refuses its missing compiled __schedule binding before named checking. Dependency37→38,duplicate-symbol1→0;0 own/closure/link gains. [Current exact gap/counts](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/analysis.md).

Latest221501:0 own gains/1 logic loss(dequeue_task_fair PC49,U/V),13 phase advances/6 phase regressions;all810 fresh,84.66min. Current classes and uncompiled rank are rebuilt over573;__schedule is now compiled and is removed from the uncompiled list. Earlier544/543 source-blocker descriptions belong to their old cohorts. [Current counts/rank/actual regression](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-221501/analysis.md).

RT9f2ba61c7's selected-export cold-context rule subsequently links all16 prior BusyBox-context refusals,with14 before/after controls and6998 actual byte checks:338 total/239 scheduler/129 BusyBox/13 VFS. Scheduler gap573 and its primary classes do not change;0 scheduler gains/0 timing samples. Current image9fee differs from EV's newly reported1f282 cohort,so observed93/61 scheduler and two filesystem prices remain historical. [Exact runtime/control readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/context8459-readback.md),[separate EV counters/spans](../../docs/history/wk-runs/wk-runtime-progress-20261015/catalog-evaluation-readback.md).


October17 focused handoffs leave the primary573-gap counts unchanged. U's private-frame rule changes1 __schedule_bug consumer;3 already-safe preempt roots reach a later __schedule/_task_rq_lock trust stop(U/V),while standalone __schedule_bug reachesNULL vprintk_emit arg2(P/U). SCH's3 source-CPU roots reachtrust,callback-static andtyped-write obligations(U/V/P/SC). All0 new admissions/links;2 rwlock controls retained. [Exact26 final stops/34 loader receipts andactual permission-table binding](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/late-rules-readback.md). Active snapshots remain pinned;next serialized8471-image cuts coalesce these committed rules.


RT log-retry339 adds pcpu_block_update outside kernel/sched:339 total/239 scheduler/130 canonical BusyBox/13 VFS. The573 scheduler gap andits primary class counts stay unchanged. Same9fee image;0 new timing samples orindividual-hit claims. Fresh native-site coordinates correct269 stale canonical records despite unchanged compiled triples;all339 exact ELF entry symbols and7104 entry-byte observations match. [Actual switch/controls/receipts](../../docs/history/wk-runs/wk-runtime-progress-20261015/logretry339-readback.md).


SC's complete56-function native-slot handoff covers56 ofthe116 own-admitted runtime obligations:48 prepared(38 forwarders/10 logic),8 logic refusals. The38 forwarding argument/context failures remain distinct from18 missing-site failures;the primary42 argument-contract class has4 additional logic functions outside this selection. No class removal,admission,link orentry-hit gain is measured. SC/RT slot consumption andSC/P/RT context transport remain. [Every joined name/cause/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-221501/entry-padding-handoff.md).


SCH's immutable-table rule clears the6 current PELT variable-storage-offset rejections in its paired final cohort:6 logic own admits/0 wrappers,1 complete graph,0 links. The5 other complete graphs still reject in real __do_trace_pelt_* providers atP/V scalar-only-pointee contracts. __accumulate_pelt_segments is an admitted provider buthas no native symbol in either actual admission orRT image;no entry is invented. Both intermediate/final cohorts check the same6 gains,not12. Six callback-address exports remain absent from the queued8471 catalog(P/SC source-only diagnosis). [Exact named logs/real bodies/provider/native-entry searches](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/immutable-tables-readback.md). Primary573 partition and812/306/81 stay frozen until a complete census.

SCH a410488c8 supplies a scoped repair for2 ofthe4 arithmetic-offset-class logic functions:update_rq_clock andcpu_util newly admit complete real-callee graphs. Six before/after loads retain all named global checks;update_group_capacity keeps its earlier nonwritable destination stop.0 newlinks,0 wrappers. The completed573-class census remains unchanged pending its next matching measurement;these2 runtime intakes are separate from the active4dd snapshot. [Exact six receipts/provider hashes](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/cpu-joins-readback.md).

WK directly prepares all8 newly admitted/unlinked roots with716 real provider occurrences;all8 host translations refuse symbolic CPU source emission(P/U),0 new KVM loads/links. Scheduler240→240. [Actual preparations/current-tool reproduction](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/entry-arrival.md).
