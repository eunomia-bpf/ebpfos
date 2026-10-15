# U effect-compiler rules: status detail before condensation

Moved off `experiments/u-imports/STATUS.md` on 2026-10-11 so that page
keeps the current result, rule table, open problems and links. Relative
links below (`*.md`, `*.csv`) resolve inside `experiments/u-imports/`.

## Round detail

`tk_xtime_add` now admits and is closure-complete; the existing 256/256 source
differential satisfies acceptance for that body. SHA compilation is restored
(2,800 instructions), but its named body is unmeasured after the entry limit.
All eight tracked bodies compile; packet callers remain blocked by bindings.
The newer completed run retains twelve original U admissions/closures and both
per-CPU offset rejections. V's two tracked named bodies now admit;
`calculate_node_totalpages` still has a later callee loop rejection.

Later WK timing comparison `103220Z` deliberately replays the prior loop plugin:
+5 admissions overall, -1 closure (`tk_xtime_add` rejects infinite loop).
The [artifact check/CSV](subtraction-loops-20261010.md) confirms the replacement
lacks the subtraction pass; the admitted-run artifact and current source retain
it. Completed frozen-input replay `155611Z` reproduces the same old-plugin
loss at instruction 35 (six admission gains, one loss; 25.34 minutes).
Saved plugin hashes match the previously checked artifacts; completed current-source
`162136Z` restores the admitted-run plugin and has no admission/closure losses.
This replay loss does not require changing the current rule. No independent
batch, compiler change or new U KVM run was launched.

## Scope and extracts (verbatim before condensation)

Original loop/store repairs remain committed; the [current 14-name checkpoint/CSV](wk-regression-checkpoint-20261010.md) finds twelve still admitted in completed WK and two offset-bound rejections (`init_cea_offsets`, `nr_processes`). Completed WK `073245Z` retains the twelve admissions/closures and both offset rejections. Previous [53 losses](wk-001808-losses.csv) remain historical; current WK restores the copy store and `map_lsapic_id`. Its three new admission losses: `btf_resolve_size` / `calculate_node_totalpages` unmeasured after entry limits, and `inat_get_avx_attribute` rejected for immutable-table map bounds (V). SHA's new stack compilation loss is repaired in the scoped source control. CPU memory remains unresolved; arrays alter addresses. Copy ABI repair must precede memcpy expansion.

Saved IR for both remaining U regressions already emits all eight offset-table loads at constant slots, then uses the scalar CPU-area delta with a per-CPU template address. [Address extract](wk-percpu-regression-addresses-20261010.csv): the unresolved obligation is original-area pointer provenance; it depends on the held memory-model decision. No new compiler rule or admission is claimed.

Packet integration: WK trial `033216` retained old packet SHA `c9720afb`; it does not test the repair. Scoped replay with `035509`’s recipe and rebuilt SHA `32997c40` emits both (384/80-byte stack). [Two-row diagnostic extract](packet-wk-integration-20261010.csv); commands/identities/logs: `results/u-packet-wk-integration-20261010.tar.gz`, retained `summary.json`. Completed WK independently confirms **221/1,061 emitted instructions**; unresolved `__trace_define_field` / `arch_irq_stat_cpu` prevent named-body verification. Subtraction/SHA rules postdate that frozen round; completed `073245Z` admits subtraction and restores SHA compilation, with SHA named-body admission unmeasured after the entry limit.

Parser omitted !read_ok; fix: 49 host tests, no admission change. CSV retains empty/recovered messages. Of 106 opcode failures, 104 RETURNADDR (`opcode: 22`) lack descriptors; two also fail ABI. WK needs its own fresh current-pin image; U's rejected diagnostic #34 must not be used. Frozen passes/BTF emit `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`. No representation/native substitute/full run.

[Control extract](control-results-20261010.csv), [priority extract](current-task-priority-20261010.csv), each <18 KB: canonical -524 test-run failure/later five valid-task outputs retained. Raw archives/control recipes, initial BTF/serial failures and incomplete init_rt_rq execution remain in [full history](../../docs/history/2026-10-10-u-imports-rounds.md#completed-loss-scope-report-before-condensation). Those prior raw summaries remain retained. The rejected typed-store build is removed after its evidence is pushed.

[Cleanup audit](../../results/docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz); [CSV](cleanup-u-completed-loss-scope-report.csv).

## Archived narrative (before the 2026-10-12 condense)

Relative links below (`*.md`, `*.csv`) resolve inside `experiments/u-imports/`.

WK alone runs the whole image. Completed `175901Z`: **17,638 compiled /
3,012 own-body admitted / 2,784 closure-complete** of 20,965, with no losses.
[Completed U readback/CSV](wk-175901-readback-20261011.md): four halving searches,
two GS arithmetic writers and `bpf_preempt_disable` newly admit and close.
Image, compiler and authority transport changed; this is no isolated total
rule attribution. All twelve recovered U regressions remain admitted; the two
historical remote CPU-offset regressions remain open.
[Matching-L1 regression replay](remote-regressions-matching-L1-20261011.md)
retains both exact failures in two fresh focused KVM loads; no execution.
Completed `175901Z` uses matching L1 `3fde97bea` and its libbpf; the four halving
gains are measured. The scalar outlining, nested CPU-index and unsigned pair rules need
WK's next containing full run. No full batch launched by U.

[Source upper-bound candidate](source-loop-bounds-20261011.md): **0 gains**
in four paired core KVM loads; remaining BTF-parent/zone-outer loops reject.
Product edits withdrawn; existing halving gains and remote CPU regressions
remain as recorded below.

[Remote producer construction screen/CSV](percpu-producer-writers-20261011.md):
1,753 scoped storage-use records expose separate publication of unit offsets,
base and relocation table; mask escapes and allocation lifetime remain open.
No product change, new annotation, KVM run or admission gain in this step.
Coordinator priority: `__mod_zone_page_state` and `_prb_read_valid`, then the
remaining CPU-storage cluster. [Bitmap regression repair/CSV](bitmap-scan-regression-20261011.md)
recovers `llc_count_cores` in paired focused KVM loads; 2,048 separate-native
results match, next containing WK run pending. [Typed template stores/CSV](cpu-pointer-stores-20261011.md)
make four tracing originals emit, with zero canonical admission credit;
2,048 separate-native effects match, seven negative controls reject, and
lowered pointer/NULL writers now enter conservative nullability tables.
Annotations +0, total 1. The zone's dynamic byte index remains the next proof.

[Core CPU counters/CSV](core-cpu-counters-20261011.md): kernel **172e759b3**
is pushed; byte/halfword GS arithmetic passes 50 host controls, 2 valid / 7
refused KVM loads and 2,048 separate-native effects. **Zero canonical gain**
yet; matching fixture-free image / containing WK run pending. The zone still
stops at its dynamic byte index. Actual compiled `_prb_read_valid` preparation
with real callees now emits and reaches a nullable descriptor rejection
before its GS read, with no body execution. Annotations +0, total 1.

[Shared BTF field identity/CSV](pointer-field-identity-20261011.md): embedded
and array views now contribute to one pointer-member nullability record.
Five new, twenty pointer-origin and thirty scalar-authority host controls
pass; five actual ring/zone writer functions retain byte-identical authority
tables. Zero admission credit or new execution; construction/publication and
image-wide writer checks remain open. Annotations +0, total 1.

[Fixture-free counter image/CSV](cpu-image-35c68d729-20261011.md): pushed
kernel **35c68d729** contains the narrow rule and passes matching KVM checks.
Bitmap regression remains admitted and 2,048 separate-native traces match;
both cores retain their recorded dynamic-address/nullable-descriptor failures.
Eight narrow descriptors present, private storage absent, configuration
unchanged. No new canonical gain; WK containing measurement pending.

## Archived narrative (before the 2026-10-12 second condense)

[Later assembly restoration/CSV](late-asm-witnesses-20261012.md) fixes an
initializer-rule regression: newly introduced opaque assembly restores retired
data and debug throughout the dependency graph. **194 checks / 16 cases**,
26 compatibility cases, native KVM restored-word control and **1,024/1,024**
separate-native GS records pass. Real nofault-copy and all tables stay identical;
its argument contract still stops admission. New correction WK check pending;
annotations +0 / total 1.

[Bounded pointer writers/CSV](bounded-pointer-writers-20261012.md) include
LLVM-bounded array NULL/poison stores in the shared field fact, once per source
store. **34 host cases pass**, and **2,048/2,048** separate-native KVM records
match. All loading permissions remain unchanged; five constructor queries
and two core loads retain their old facts/refusals. **Zero admission gains**,
[WK containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T032151202889Z.md) confirms six-hub delta 0/0/0. Annotations +0 / total 1.

[Source-only CPU initializers/CSV](cpu-initializer-witnesses-20261012.md) retain
definitions and debug evidence without emitting copied data. Thirteen source-use
cases pass 134 assertions, plus 26 compatibility cases; all paired facts and
authority tables remain identical. Real nofault-copy now opens and loads BTF;
KVM stops before its body on an unsized first argument at five instructions.
**Zero admission gains**; [WK containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T030809365904Z.md) confirms the copied-data stop disappears, six-hub delta 0/0/0. Fresh four-CPU GS
differential: **1,024/1,024** separate-native matches. Annotations +0 / total 1.

[CPU initializer accounting/CSV](cpu-initializers-20261012.md) includes retained
template constants under the same original field as GS stores. **51 host
controls pass**; authority tables and input IR stay unchanged, all fields
remain effectively nullable. Real nofault-copy also clears the GS stop but
KVM open fails on `init_stack`'s missing BTF binding; no verifier verdict or
admission gain. Annotations +0 / total 1; publication proof remains open.

[CPU linked-source repair/CSV](cpu-link-preparation-20261012.md) preserves the
native per-CPU section that the load driver erased before GS lowering.
Real `_prb_read_valid` and all six real callees now prepare; KVM reaches its
unchecked nullable descriptor and rejects at 32 processed instructions.
**Zero admission gains**; [WK containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T013553593767Z.md) confirms both CPU preparation stops disappear, six-hub delta 0/0/0. Full-image measurement remains pending. Read-only GS
execution matches **1,024/1,024** separate-native records across four CPUs.
Zone's dynamic index/live CPU producer remains open. Annotations +0 / total 1.

[Complete verifier logs/CSV](verifier-log-capacity-20261012.md) recover `lcm`
in focused KVM: the identical object and real GCD/helpers admit when the
8.85-MiB trace fits. Generic loader retries retain every full ENOSPC attempt,
without changing proof budgets; DMA still rejects at 8,193 jumps with its
complete trace. 4,466 separate-native LCM records and guards match. DMA's
sentinel-array extent/publication remains the outstanding measured regression;
next containing WK measurement pending, annotations +0 / total 1.

## Archived narrative (before the 2026-10-12 third condense)

[Indexed CPU-global stores/CSV](indexed-gs-stores-20261012.md) now retain source
indices through the original-area binding. Original
`__bpf_local_storage_insert_cache` compiles; its standalone load opens neither
body nor closure because the real spinlock slow-path callee is missing.
An initial modified-template rejection is fixed by keeping constant symbol
and field offsets in the existing payload. 33 host controls and 2,048
separate-native source records pass; unchecked indices and missing authority
still reject. Zone/ring objects remain byte-identical. No original admission
gain; WK containing measurement pending. Annotations added 0, total 1.

[Scalar GS compare-and-exchange/CSV](gs-compare-20261012.md) now binds all four
widths through the typed original CPU area. Original `mod_node_page_state`
compiles; its KVM load rejects the nullable node argument before CPU storage
(17 processed instructions). 102 host controls, 40 KVM load controls
(8 admit/32 reject), 1,024 new source records and 4,096 direct register records
pass against separate native Linux; existing XADD retains 1,024 matches.
Fixture-free image `a36639b47115` boots and admits four load-only widths.
No original admission gain; WK containing measurement pending.
Annotations added 0, total 1. Zone already compiles but rejects nullable formal
memory; ring rejects nullable descriptor arithmetic. Indexed pointer stores,
CPU object producers, publication phases and retry termination remain open.

[Previous narrow XADD/CSV](narrow-gs-xadd-20261012.md) compiles original node
increment/decrement. WK [containing check](../../docs/history/wk-runs/wk-hubs-20261012T070417325153Z.md)
confirms six-hub delta 0/0/0; their nullable node arguments still reject.

[Source-checked writer facts/CSV](guarded-writer-facts-20261012.md) now use
store-site dominance, including Linux IR that permits address zero. 31 fact
controls, nine bounded-writer controls and 2,048 separate-native KVM guarded
store records pass. Seven core queries retain all five tables; no field
promotion or original admission gain. WK's
[containing check](../../docs/history/wk-runs/wk-hubs-20261012T060139233292Z.md)
confirms six-hub delta 0/0/0, with no diagnostic changes.
Annotations added 0, total 1.

[Variable GS operands/CSV](variable-cpu-addresses-20261012.md) now emit the
zone and SRCU notifier bodies in a scoped compiler pair. 69 host controls
and 1,024 separate-native KVM records pass; unchecked indices and NULL still
reject. Zone's scoped load stops at its nullable formal before the CPU reload;
ring still rejects its maybe-NULL descriptor at 32 instructions. No original
admission gain or new non-null field. WK's
[containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T052253071530Z.md)
confirms zone compiles: six-hub delta +1 compiled / +0 admitted / +0 closed;
zone now rejects nullable memory access and ring retains nullable arithmetic.
Annotations added 0, total 1. The preceding `83ff19e9c` writer repair has WK
containing six-hub delta 0/0/0.

[Module-assembly writer repair/CSV](module-writer-facts-20261012.md) prevents
omitted assembly effects from creating a non-null candidate. 22 fact controls,
nine bounded-writer controls, 1,024 native NULL stores and 2,048 separate-native
compatibility records pass. Core tables are unchanged; zero original admission
gains, containing WK six-hub delta 0/0/0. Annotations added 0, total 1.

## Archived narrative (before the 2026-10-12 fourth condense)

[Actual constructor calls/CSV](construction-calls-20261012.md) now resolve
sequential field values using distinct caller stack/static objects. The real
ring's three fields remain unresolved at offsets 8/16/56. 55 helper / 8 product /
25 constructor / 31 field controls and 2,048 fresh separate-native records pass;
default tables stay exact, read promotions 0, annotations +0, original gains 0.

[Original member equality/CSV](address-equality-20261012.md) proves bounded
constant containing-object addresses from dominating source comparisons. 65
argument controls and 2,048 fresh separate-native records pass; canonical
candidates stay 813. Zone variable indices/physical callers and ring field
phases remain unresolved. Original gains 0; annotations +0. Containing WK `a50c7c3eedf0` reports
0/0/0 on its older image, with unchanged priority refusals.

[Closed global pointer cells/CSV](global-pointer-cells-20261012.md) feeds
initializer/every-writer facts into checked caller inference. 56 cell/9 integrated
controls and 2,048 fresh separate-native checked returns pass. Canonical6,206
cells yield0 proved loads; `prb` machine writes and zone nullable CPU allocation
remain open. Two corrected source units extract; ignored preparation selectors
now refuse before image reads. Containing WK `2f4447144e1d` completes with
0/0/0 and no diagnostic changes on its older image; original gains0, annotations+0.

Latest completed WK `082200Z`: **17,932 compiled / 3,176 own-body admitted /
2,866 closure-complete**; +101/+0/+0 versus `032234Z`, with zero named admission or closure losses on the same IR/BTF/guest image. The following selected-body readback retains the earlier `032234Z` context.
[Named U readback/CSV](wk-032234-readback-20261012.md) retains 23 selected
bodies: 22 compiled, 19 own-body admitted, 16 closed. All fourteen CPU-scan
roots admit their own bodies; eleven close. DMA complexity, the remote CPU
producer in the CPPC callee and the hybrid-capacity callee's scalar access
still block their three closures. `lcm`, `llc_count_cores`, `gcd`, `int_sqrt`
and `account_system_time` admit and close. Both historical remote-offset
roots still reject. Four global admission losses are delay callers unchecked
at unresolved externs, requiring the call-binding repairs; no new own-body
rejections are recorded for the named U successes. Zone is uncompiled in the
older frozen full cohort, but later scoped checks confirm compilation and
nullable formal rejection; ring remains nullable. New GS compare/store rules
await containing measurements. [Instruction-result writer repair/CSV](instruction-pointer-writers-20261012.md) clears the actual nofault task-counter store in a same-object KVM pair; its first fault read then rejects a nullable trusted input. Forty-six host controls and 1,024 separate-native counter records pass. WK containing `625f8e628` reports six-hub 0/0/0, with nofault unchecked on its old image; its source table exposes an earlier producer-description gap. [Source-analysis follow-up/CSV](source-instruction-writers-20261012.md) repairs that gap with the shared GS decoder and checked initializer binding: 59 host controls, identical paired compiler output, source-table KVM controls and 1,024 fresh separate-native records pass. Containing WK `102613Z` finishes with selected-hub 0/0/0 and unchanged diagnostics on its old image; nofault remains unchecked at its unsized argument. Zero original admission gains. Annotations added 0, total 1.

[Source narrow atomic bits/CSV](narrow-atomic-bits-20261012.md) clears the selected byte AND unsupported opcode through existing exact-width locked instructions. Its original load remains unchecked at an unsized `void *` argument; no original admission gain. Fifty-four host and 34 assembly compatibility controls pass; the source fixture independently admits at 110 instructions and all 1,024 records match separate native Linux. WK containing acceptance pending. Scoped core/tagged-pointer and loop investigations preserve their remaining barriers; three source field-authority queries recover task-counter/context declarations without non-null promotion. Annotations added 0, total 1.

[Priority source/layout review](priority-memory-obligations-20261012.md) confirms the dynamic ring's actual NULL construction state and unguarded constructor formals. The zone's recursive source declaration also reaches the retired 168-byte file layout versus 160 bytes in current queried images. Reader use-layout checks do not establish trusted writable producers, phases or index bounds; no comparator relaxation or non-null annotation is added.

[Mixed-width subtraction/CSV](mixed-subtraction-20261012.md) preserves every accumulator's original wrapping width and the source zero-divisor loop. The initial 19-instruction global admission is withdrawn because it erased zero behavior. The corrected global rejects its retained infinite loop after 17 processed; a positive static diagnostic admits at 34 and matches 1,026 separate-native records, including actual 32-bit counter wraps. Thirty-seven host forms and 4,096 finite host records pass. Zero original admission gains, annotations +0; affected-body WK acceptance pending. [Containing `f4cc0ca299b0` core check](../../docs/history/wk-runs/wk-hubs-20261012T130923081084Z.md) confirms fixed six-hub 0/0/0 with unchanged zone/ring nullable-pointer refusals; it does not check the arithmetic body.

[Constructor return values/CSV](constructor-postconditions-20261012.md) adds generic field-state analysis for exact formal/global instances, with branch joins, loop fixed points and conservative alias/opaque-write invalidation. Ring constructor fields remain unresolved; the zone boot initializer supplies two nonzero source-address results, while dynamic setup/reset remain unresolved. No read promotion or original gain. Twenty-five host cases, 31 compatibility controls and 2,048 separate-native private constructor observations pass; existing tables stay byte-identical. Annotations +0, total 1; WK containing check pending.

## Archived narrative (before the 2026-10-12 fifth condense)

[Indexed CPU arithmetic regression/CSV](indexed-cpu-arithmetic-20261012.md)
restores the lost `account_system_index_time` compilation through the original
typed area, retaining its signed index. Its real KVM load rejects that
unbounded index at17 processed; original admission gains0. 54 source forms /
558 compatibility assertions pass; 1,024 fresh four-CPU records match separate
native Linux (512 updates/skips each,64 zero results,144 wraps). Unchecked
fixture rejects at85 and never executes. Annotations+0/total1; next containing
WK check pending. Priority zone/ring allocation and publication remain open.

[Shared store/caller source proof/CSV](field-source-nonnull-20261012.md) removes
optimization-only field claims and follows earlier source NULL branches and
Boolean conditions. Complete source: 1,178 argument candidates, 1,643 fields
still nullable, zero read promotions. 74 argument / 36 field / 25 constructor
controls and compatibility checks pass; 2,048 fresh separate-native KVM
private-storage verdicts match (118 processed). Zone nullable CPU allocation,
ring construction/publication and physical caller closure remain open.
Original gains 0; annotations +0 / total 1. Containing WK1c60a5f0ffb5 emits
13 real units and reports fixed-hub0/0/0,0 diagnostic changes on9534c876d19e;
zone/ring nullable refusals persist. Exact15a39 controller has also completed
with the same13/5/4 units and fixed-hub0/0/0,0 diagnostic changes.

[Generic image nullability/CSV](image-nonnull-20261012.md): argument facts now
cross extraction into checked BTF contracts; physical assembler callers stay
accounted. Initial linked source analysis had 813 candidates; zone/copy interfaces and ring
fields remain unresolved. 47 argument / 29 MC / 13 emitter controls, 31 real KVM
loads and 2,048 separate-native source records pass. Kernel `c51102437`, fixture-free
image `537ff7025036`; zero original gains, annotations +0 / total 1. WK acceptance
pending; construction, linked/deleted phase and caller proofs remain open.
Containing WK `2c5dca0c4b13` reports six-hub 0/0/0 on its old `5685a9928bbe`
image, with unchanged zone/ring refusals; candidate-kernel acceptance is pending.

## Archived narrative (before the 2026-10-12 sixth condense)

[Source checks of nullable joins/CSV](null-joins-20261012.md) admits NULL
alternatives to origin analysis, then requires the exact joined value's
source check. The field-origin walk now agrees; unchecked alternatives,
integer/poison and NULL arithmetic refuse. 99 argument / 44 field / 25
constructor / 56 cell plus9 integrated / 13 emitter controls pass; actual
NULL-PHI fixture source facts0/1, KVM66 processed /4 states and2048 separate
native matches. Source candidates1192 to1206, fourteen gained/no losses;
prep_new_page arg0 appears on463 BusyBox trace events but already admits in
prior WK. Original gains0, no field promotion, next containing WK check
pending. Zone/ring allocation, publication and caller closure remain open.
Annotations+0/total1; new KOperations0. Latest CPU-arithmetic containing
hub checkc16434c57b6c reports13/5/4 real units and fixed-hub0/0/0 on9534c876d19e;
its regression's affected original is outside that scoped hub population.

[Conditional source NULL checks/CSV](null-select-20261012.md) follows every
possible arm of a Boolean selection in the shared caller/store proof. An
unchecked arm or different reload refuses. 90 argument / 40 field / 25
constructor / 56 cell plus 9 integrated / 13 emitter controls pass. The
actual selected-condition fixture changes from zero source argument facts
to one, admits at99 processed / 9 states and matches2,048 separate-native
records. Canonical source candidates1,178 to1,192, fourteen gained formals
and no losses; zero new facts on the recorded BusyBox trace. Fields remain
nullable, original admission gains0, next containing WK check pending.
BusyBox loop review rejects a ten-digit name_to_int cap because signed
length wrapping permits2^31 iterations; retry and mutable metadata limits
remain open. Product annotations+0/total1, new KOperations0.

## Archived narrative (before the 2026-10-12 seventh condense)

[Timer bitmap source check/CSV](cleared-bitmap-source-20261012.md) uses WK's
actual prepared core unit with both checked non-null output contracts; real
KVM reaches the loop rejection at186 processed. An older isolated unit without
the complete-source facts stops at nullable output memory after96. No bound,
annotation or admission gain follows; exact selected-bit/word progress and
array/pointer obligations remain separate.

[Verbose-load recovery/CSV](log-quiet-20261012.md) makes the measurement
loader retain all saturated8/16/32/64MiB level2 attempts, then retry the same
object/authority at level1 and record that level. Actual KVM with default
limits preserves the before infinite-loop refusal and loads the identical
after-xstate object at848,652 processed,rc0/errno0. Named markers remain
required; function-info membership grants no body verdict. Four parser and
one resume controls pass. This adds no second compiler gain beyond642267a97;
its2048 separate-native trace/guard matches remain the differential. Next WK
acceptance pending, annotations+0/total1, no new KOperations.

[Nonzero bitmap starts/CSV](bitmap-start-20261012.md) extends the existing
source-progress proof to constant C>0, with the redundant bound B-C.
Original xfeature_get_offset starts at2: same-image quiet KVM pair rejects
before at187 processed and admits after at848,652; one focused original gain,
next WK acceptance pending.21 host controls and2048 separate-native ordered
traces/five packet guards pass. Verbose8/16/32/64MiB loads fail ENOSPC and
remain failed; identical-object level1 replay succeeds with actual kernel
program information. No new KOperation, annotation or field promotion;
U annotation total1. Timer/retry/array and zone/ring obligations remain open.

## Archived narrative (before the 2026-10-12 eighth condense)

[Returning caller steps/CSV](returning-calls-20261012.md) carries source
calls and scalar output locals through nested finite child steps. Both real
BusyBox callers and children now load with real pcpu_block_update: bitmap
caller261/388 processed, allocator1,020/1,115. 2,049 separate-native results
and128 failed resumes match; a later NULL caller rejects the checked contract.
800 host completions,1,200 compatibility controls and contract withdrawal pass.
Two private inferred parameter facts, manual annotations+0/total1, new
KOperations0. Original/BusyBox gains0: full-context entry completion remains
open, next WK acceptance pending. Final objects equal the KVM-tested inputs.

[Clock regression recovery/CSV](clock-progress-20261012.md) restores the
original tk_xtime_add on the same L1 image: current zero-preserving baseline
rejects instruction34 at35 processed, after admits at69 with its real read
helper. The first stage captures2 original source-pure progress promises;
erased-effect, absent-promise and function-only controls retain zero behavior.
256 complete640-byte states match separate native Linux;8192 host arithmetic
comparisons pass. One focused original recovery, next WK acceptance pending.
Manual annotations+0/total1; inferred source-loop facts2; new KOperations0.

[Returning loop implementations/CSV](returning-steps-20261012.md) takes the
BusyBox bitmap/allocator blockers first. Generic C++ cuts preserve source
exits, saved values, typed pointers and existing argument contracts. Both
real primitives and sixteen-call groups load with unchanged limits: bitmap
192/303 processed, allocator206/317. 2048 separate-native completions and
1200 host controls pass; source entries never execute. Original/BusyBox gains0:
compiled caller continuation and context-preserving completion remain open.
Annotations+0/total1, new KOperations0; next WK acceptance pending.

## Archived narrative (before the 2026-10-13 ninth condense)

Previous scoped step: [source stack objects/CSV](prefix-locals-20261013.md).
The cut preserves fixed original objects whose address effects end before all
resumptions; ACPI's diagnostic step/group each match 7,960 separate-native KVM
results. All six priority implementations retain named admission; bitmap caller
state shrinks 8 bytes, allocator child 8/caller 24. Three host object variants
complete 3,600 cases and six refusals pass. Annotations+0/total1, new contracts,
KOperations and kernel changes0; original/BusyBox gains0. Original-entry
completion, typed records and next WK acceptance remain open.

[Relative cursors/CSV](relative-cursors-20261013.md) retain the prior 4,096
before/after string comparisons and their measured record/work trade-off.

[Carried bitmap progress/CSV](bitmap-word-20261012.md) proves the exact
initial/backedge word/index pair and exposes32/64 finite visits. Original
hrtimer_bases_first admits on the same scoped L1 image: before rejects at186,
after named body and real read helpers pass at81269 processed. Completed
WK212637 now admits and closes it, with changed compiler/image context;
no isolated full-run attribution.22 word controls,21 cursor controls
and2048 separate-native ordered results/five packet guards pass. Source
arithmetic and authority stay unchanged; no pointer, array or phase permission
follows. Annotations+0/total1 and new KOperations0; zone/ring proofs stay open.

[Selected source pointers/CSV](selected-pointer-20261012.md) uses the source
selector's NULL implication for its exact value arm; every alternative still
needs proof. Caller candidates1206 to1213, no losses; one additional store
address candidate, all1643 fields remain nullable and zone/ring facts unchanged.
110 argument/51 field controls and compatibility checks pass;33 actual KVM
contracts pass and2048 stored results match separate native Linux. Primitive
fixture before/after both admit at94 processed; no original admission gain or
new BusyBox-path fact. Annotations+0/total1, new KOperations0; next WK acceptance
pending, real callees and publication/lifetime remain open.

The latest completed [WK212637 readback/CSV](wk-212637-readback-20261013.md)
has197 loop bounds and184 jump-limit failures; BusyBox closure55/1,012.
hrtimer_bases_first now admits and closes in changed compiler/image context.
The two priority roots each block848 overlapping paths. Compact saved flags
omit loss causes, so the28 admission losses have no new lane attribution here. Original-source producers,
field construction/publication and the priority zone/ring states remain open.
Historical `235356Z` and earlier results retain their original contexts in
their linked reports; the scoped CPU-mask pair remains a separate same-image
comparison, not isolated attribution for this full run.

## Archived narrative (before the 2026-10-13 tenth condense)

Previous compiler step: [source-bounded callbacks/CSV](bounded-loop-callbacks-20261013.md).
Generic source maximum counts use synchronous stock `bpf_loop`, completing the
ordinary call with live caller storage. Matched KVM pairs newly admit original
`i8042_wait_write` and `acpi_os_stall`, retaining actual native delay calls;
8193-jump failures become191/163 processed instructions. All560 representative
records match separate native Linux, with108 host comparisons and seven
unchanged refusal bodies. Callback BTF counterexamples are repaired and retained.
Annotations+0/total1; containing WK acceptance pending. Bitmap and allocator
source bodies remain unchanged; their returning-call integration stays open.

Previous compiler step: [values surviving a cut/CSV](live-loop-values-20261013.md).
Bitmap child/caller records56/96 to24/48 bytes; allocator child/caller176/424
to64/168. All six finite implementations retain paired named KVM admission.
The actual bitmap scan and original string controls give5120 separate-native
before/after matches;12500 host comparisons pass. Bitmap verifier work rises
and allocator work falls. Annotations+0/total1; original admission/BusyBox
gains0. Returning-call integration, typed captured values and containing WK
acceptance remain open.

Previous source-nullability step: [cyclic source pointers/CSV](cyclic-pointer-20261013.md).
Calls and stores share grounded source-origin analysis; exact source checks
still prove non-null, and proof cycles, integer addresses, poison and undefined
values refuse. Canonical argument facts1213 to1223;119 argument/55 field
controls pass. All33 KVM contracts pass;2048 source results match separate
native Linux. Both primitive fixture versions already admit at210 processed;
no original/BusyBox gain or field read promotion is claimed. Annotations+0,
total1; next containing WK run remains pending. The active WK run has frozen
its earlier compiler and continues independently.

[Regression and loop screen/CSV](regression-and-loop-screen-20261013.md)
distinguishes eight cached loss receipts and a scoped CPU bit-clear admission
from same-context WK recovery. Six source loop queries establish no additional
original admission; bitmap and allocator completion remain the BusyBox priority.

## Archived narrative (before the 2026-10-13 eleventh condense)

Previous compiler step: [constant-bound callers/CSV](finite-loop-calls-20261013.md).
Actual integer constants expose finite source loops through ordinary inlining;
small proved loops unroll, with wrapping shift guards preserved exactly.
Twenty canonical call sites are source opportunities, not measured gains.
2048 complete entries /12288 bitmap results match separate native Linux;
4096 host call/effect and7086 wrap comparisons pass. One grouped six-function
check retains _find_last_bit at505 and five rejections, all artifacts unchanged.
Original gains0, annotations+0/total1; containing WK/BusyBox results pending.

Previous compiler step: [independent scalar steps/CSV](scalar-loop-steps-20261013.md).
The six-function group newly admits original _find_last_bit at505 processed
with its real globals; five other loops remain rejected. Scalar-only saved
state checks independently with original arguments kept separate; pointer
and address-bearing state stays in caller context. Both prior delay callers
remain admitted.1219 scalar records and148 complete calls match separate
native Linux; host/refusal/shared-call controls pass. Annotations+0/total1,
containing WK acceptance and BusyBox closure gain pending. Completed frozen
WK025513Z has3202 own/2876 closed, BusyBox53/1012;88 losses assigned to V,
no isolated U attribution. Source bounds and publication facts remain open.

Previous compiler step: [long source bounds/CSV](nested-loop-callbacks-20261013.md).
Nested synchronous stock callbacks cover proved64-bit counts, with148
separate-native matches including8,388,608-step group boundaries. Allocator
jump rejection becomes a nullable md_blocks access; last-bit transformed load
has no completed verdict. Original gains0, annotations+0/total1, containing
WK acceptance pending. Next-layer group measurement and publication facts
remain open; wrapping bitmap/retry loops acquire no inferred cap.


## Archived narrative (before the 2026-10-13 twelfth condense)

Current compiler step: [short proved loops/CSV](short-loop-callbacks-20261013.md).
Original inactive_is_low now admits at407 processed versus the before
1,000,001 work stop; all2048 complete calls match separate native Linux.
Generic selection accepts short finite loops with several source choices;
ordinary completion and the proved source maximum remain unchanged.
The actual ten-load group retains int_sqrt and last-bit admission plus five
requested rejections. All six requested objects/tables remain identical.
Initial missing argument descriptions and a fixture call-convention mismatch
are retained and repaired. One isolated gain, annotations+0/total1;
containing WK/BusyBox measurement pending.

Previous compiler step: [multiple proved loops/CSV](multiple-loop-callbacks-20261013.md).
Original memcmp now admits at375 processed, with its source and real globals
checked; all2048 complete calls match separate native Linux. Checked compiler
counts cover every proved source loop; same-root pointer joins retain scalar
offsets. The initial pointer-state failure is retained and repaired. One final
nine-function group retains last-bit at505 and five requested rejections;
all six requested objects/tables are unchanged. Bitmap intersection admits
with the earlier rule, with no new-rule delta. One isolated original gain;
annotations+0/total1, containing WK/BusyBox measurement pending.

## Archived narrative (before the 2026-10-13 thirteenth condense)

[Callback scope repair/CSV](callback-debug-20261013.md): all28 WK missing-call-
location failures reproduce before and generate objects after. Three original
bodies gain named KVM checks; one full object loads, two stop at later callees.
512 complete static-callback control calls match separate native Linux,
including10000 helper calls/stores each. One34-object group retains last-bit
admission and five open BusyBox loops. Annotations+0/total1; containing WK and
BusyBox acceptance pending.

[Wider source interfaces/CSV](wide-loop-callbacks-20261013.md): original
`__zone_watermark_ok` admits at446 processed after an8193-jump stop at323447.
2048 complete calls match separate native Linux. Existing scalar packets keep
pointers and byte counts in registers. Six requested objects/tables unchanged:
last-bit admits, five loops remain open. One isolated gain; containing WK and
BusyBox acceptance pending; annotations+0/total1, new KOperations0.


## Archived narrative (before the 2026-10-13 fourteenth condense)

[Constructor writers/CSV](allocator-writer-layout-20261013.md): original
allocator constructors now contribute7/6 pointer writer records, including
their possible-NULL md_blocks stores. Unresolved aliases stay28/29; all fields
remain nullable.10 new host controls,5 identity controls and25 postcondition
controls pass;2048 complete constructor records match separate native Linux.
One four-object KVM group retains bitmap/core-caller admission430/433;
allocator nullable arithmetic60 and caller outer restart53 remain. Zero new
admissions, annotations+0/total1; only these two paths remain U's priority.

[Two-core loop check/CSV](core-loop-progress-20261013.md): original
_find_next_bit admits at430 processed and its actual find_next_clump8 caller
at433;2048 complete pairs (4096 source calls) match separate native Linux.
The generic read-only periodic-state proof covers the full64-bit period;
no source cap, new KOperation or annotation. pcpu_next_md_free_region still
rejects nullable md_blocks arithmetic at60; its real pcpu_chunk_refresh_hint
caller rejects the outer restart loop at53. These two remain U's only
priority; allocator publication and progress facts are the next obligations.
Annotations+0/total1; WK/BusyBox closure credit pending.

## Archived narrative (before the 2026-10-13 fifteenth condense)

[Source-call effects/CSV](source-field-effects-20261013.md): actual allocator
helpers preserve the md_blocks slot; loaded-child aliases keep constructors
unresolved.36 new controls and existing suites pass;2048 helper-writing
constructor records match separate native Linux. One four-original KVM group
retains bitmap430/caller433; allocator nullable arithmetic60 and caller restart53
remain. Zero gains, annotations+0/total1. WK140427 now reports allocator846/845
BusyBox blockers and three U registration losses; regression checking follows.

[Returned-field summary/CSV](returned-field-progress-20261013.md): source
root/NULL returns are separated in the existing constructor analysis.
Seven/six allocator field results remain unresolved across later calls;
writer and nullable tables stay exact.26 new,25 existing postcondition and
10 writer and55 call controls pass;2048 full constructor records match separate Linux.
One four-original KVM group retains bitmap430/caller433 admission;
pcpu_next_md_free_region still rejects nullable md_blocks arithmetic60,
and pcpu_chunk_refresh_hint still rejects the outer restart53. Zero gains,
annotations+0/total1. These two paths remain U's only priority; WK pending.

[Callback buffer regression/CSV](callback-buffer-regression-20261013.md):
tnum_sbin's source65-byte writer contract survives outlining, and exact
private6-bit counter encodings preserve both source intervals. Original
admits at166;2048 full calls match separate native Linux. Seven emitter
controls and four core/caller originals checked together; bitmap430/433
retain admission, allocator nullable md_blocks60 and outer restart53 remain.
NULL/undersized callers reject;768 host indexed calls and existing suites
pass. One scoped recovery, annotations+0/total1; WK closure credit pending.

## Archived narrative (before the 2026-10-14 sixteenth condense)

[Constructor call effects/CSV](mapped-construction-20261013.md): exact helper
writes now retain sequential field values at actual-storage constructor calls.
67 call controls plus36 effects/26 returned/25 existing controls pass;2048
complete fixture records match separate native Linux. One scoped allocator
pair retains nullable md_blocks arithmetic63/60 processed and outer restart
40/53 processed. Both original constructor guarantees remain unresolved;
writer/nullability tables stay exact. Gains0, annotations+0/total1. Registration
is parked; allocator846/845 BusyBox blockers remain the only U priority.

[Buffer registration/CSV](buffer-registration-20261013.md): kernel f99b9b3df
moves the existing family to the common hook with the same syscall-only
filter. Paired KVM init changes -E2BIG to0;12 syscall services execute and12
raw-tracepoint calls reject at the intended permission check. No budgets,
descriptors or annotations change. Current native binding admits romsignature26
on both images; linked PCI reaches loop157/165 processed, xstate still cannot
open unresolved __raw_xsave_addr. Core allocator nullable md_blocks and caller
restart remain. Image de9f4517e75f is available for WK; containing credit pending.

Current work follows the [declared native stage](../../docs/native-set.md#assembly-in-this-stage):
U owns source nullability, every-writer/phase facts and valid arguments in the
eBPF logic above the declared functions. Remaining CPU assembly boundaries
follow that page; existing CPU operations and the measurements below remain.
The CPU arithmetic repair `c16434c57` reused the landed GS addition and
added zero KOperation descriptors. The scope change itself added no execution
or annotation.


## Archived narrative (before the 2026-10-14 seventeenth condense)

[Private construction/CSV](private-construction-20261013.md): generic source
confinement distinguishes self-links from publication. With the real initializer,
all7 normal constructor fields retain source values;6 have source NULL checks.
First-chunk/every-writer phase facts and effective field reads remain unresolved.
210 host controls and2048 separate-native heap records pass. One scoped pair
still rejects md_blocks arithmetic63/60 processed and caller restart40/53.
Gains0; production annotations+0/total1, fixture malloc attribute1. Allocator
pair only; registration parked, next containing WK acceptance remains pending.

[Initializer field effects/CSV](initializer-field-effects-20261013.md): source
cell forwarding and guarded caller return-noalias prove the actual metadata
initializer preserves md_blocks through its array cursor. Later VM-area/trace
calls retain unresolved constructor guarantees; all effective tables stay
exact.176 host controls pass;2048 private heap records match separate Linux.
Scoped allocator still rejects nullable arithmetic63/60 processed and caller
restart40/53. Gains0; production annotations+0/total1, test malloc attribute1.
Only the allocator pair remains U priority; registration parked, WK pending.

## Archived narrative (before the 2026-10-14 eighteenth condense)

[Separate loops/CSV](sequential-loop-group-20261014/analysis.md): the same71-function
group gains1 additional body and full load, thermal_thresholds_handle12239,
with three real read helpers independently checked.70 byte-identical pairs
reuse exact prior KVM receipts; all71 authority tables stay exact.6 selection
controls,33 source controls, existing callback suite and2048 separate-native
records pass. Two steps total4 bodies/3 full loads; WK pending, annotations+0/total1.
Allocator closures still reject nullable md_blocks arithmetic682/877432 and63/60.

[BusyBox loop group/CSV](busybox-loop-group-20261014/analysis.md): U greedy_80 share189;
largest group71 infinite-loop failures checked together with real callees.
Read-only multi-value state bounds gain3 named bodies and2 complete loads.
33 source controls, existing callback suite and2048 separate-native records
pass. All71 authority tables stay exact, annotations+0/total1. Allocator caller
passes its named check; full load still rejects nullable md_blocks arithmetic
682/877432, standalone scan63/60. Containing WK acceptance remains pending.

[Numeric effect loops/CSV](numeric-effect-loops-20261013.md): generic fixed-cell
source-state bounds use stock numeric iterators. Real pcpu_chunk_refresh_hint
passes its named global check; full load now reaches its real scan
nullable md_blocks arithmetic682/877432 processed. Standalone scan remains
nullable arithmetic63/60. Bitmap430/433 admissions and all authority tables
are unchanged.28 controls and existing callback suite pass;4096 complete
comparisons match separate native Linux, including carry/reset controls.
Scoped own-body gain1, complete-load/closure gains0; annotations+0/total1.
Both allocator closures remain blocked by metadata pointer contracts; WK pending.

## Archived 20261014 experiment narrative (before the 2026-10-15 ninth U condense)

[Checked nullability inputs/CSV](checked-nullability-inputs-20261014/analysis.md): fixes optimization-only nonnull being treated as a trusted interface proof. Counterexample fails old compiler, passes corrected47 controls; 20 ownership pairs retain all ELFs/authority/verdicts, gains0/losses0. Fresh2048 separate-native guarded-object comparisons pass. No added source check, pointer lifetime or annotation (+0/total1). WK pending; scan scalar access, refresh native pointee restriction (V).

[Guarded nullable objects/CSV](guarded-object-inputs-20261014/analysis.md): largest20 ownership pair gains0 bodies/full KVM loads; one generated nullable user argument contract, 19 objects/all authority exact. Valid NULL caller reaches free_uid then native spinlock scalar-only nesting rejects; byte-map caller cannot meet the new contract. 47 host controls and2048 separate-native NULL/read/native-call records pass. Source instructions/NULL guards retained; annotations+0/total1; containing WK pending. Scan scalar access, refresh native pointee restriction (V).

[Typed callers after binding/CSV](bound-native-callers-20261014/analysis.md): complete 11-function pair gains 2 bodies/full KVM loads (futex_exec_release, futex_exit_release), combining U literal names and V typed task callers. All source bodies/authority retained; four NULL/scalar callers reject load-only. Original exec cleanup matches 2,048 separate-native robust-list records; exit cleanup stays load-only. Latest WK144219: U52, largest20 ownership unchanged, no U admission losses; containing acceptance pending. Scan scalar access, refresh native pointee restriction (V). Annotations +0/total1.

[Literal native names/CSV](literal-native-imports-20261014/analysis.md): complete11 binding pairs clear11 lookups, gain0 own bodies/full loads. The actual exports existed; libbpf shortened internal ___ names. Generic final name emission preserves all executable bytes, source bodies, prototypes and authority;11 host controls, existing extension checks and2048 separate-stock-native scalar call records pass. Detailed11-root named logs confirm0 gains; later6 caller/2 mutex-pointee/1 callee-memory/1 alignment/1 scalar stops remain. Current largest U group19 ownership stays open; no debug-record gap or tracing workaround. Scan scalar, refresh native pointee restriction (V); annotations+0/total1; WK pending.

[Embedded native inputs/CSV](embedded-native-arguments-20261014/analysis.md): complete26 ownership pair gains0; free_fs_struct alone gains an enclosing-object requirement and rejects its map caller, 25 objects/all authority exact. Checked constant member offsets preserve source calls/layout and reject qualified alternatives.38 host controls and2,048 separate-native lock/read records pass. Current WK125904 largest U group19 ownership among51 failures; all19 included in older matching26 pair, acceptance pending. Scan scalar memory access (V); refresh native argument pointee restriction (V). Annotations+0/total1.

[Pointer obligations/CSV](ownership-obligations-20261014/analysis.md): latest completed WK largest U group26 ownership failures; complete screen17 formal/6 stored-or-CPU/2 callback/1 merged-list. Separate11 lock roots stop on missing native exports (ten mutex, one hash). New admissions0; diagnostic only, no new VM/execution. Earlier31 bucket conflated20 ownership+11 binding. Latest scan scalar (V), refresh unchecked/SC dependency; last matching U nullable metadata63/60 and877432 remain. Annotations+0/total1.

[Joint cursor periods/CSV](affine-read-states-20261014/analysis.md): complete8 loop group gains0; seven objects/all authority exact. xattr remains8193 jumps, final551301-to276043 work and128-to80 stack. Read-only affine periods include initial cached-read phase; narrow backedge words stay canonical.86 host controls (65536 increment pairs) and2,048 complete separate-native records pass; representative4142 processed. WK pending; annotations+0/total1. Latest WK scan scalar (V), refresh unchecked/SC dependency; last matching U scan63/60 and refresh877432 remain nullable metadata.

[Native iterator imports/CSV](native-iterator-imports-20261014/analysis.md): complete8 infinite-loop group gains0 bodies/full loads; seven objects exact. Retained source definitions no longer occupy generated native iterator imports. xattr_resolve_name clears infinite-loop, then rejects8193 jumps/551301 processed.40 host controls pass and2,048 complete nested records match separate native Linux. WK pending; annotations+0/total1. Latest WK allocator scan remains scalar76 (V); last matching U scan63/60 and refresh877432 retain nullable metadata.

[Source write authority/CSV](source-cpu-write-authority-20261014/analysis.md): complete7 field-authority group gains1 body/full KVM load, kernel_fpu_end. Three source MOV write stops clear; invoke_rcu_core and perf_event_task_tick then need pointer lifetimes. Source typedef/layout and original-area coordinates are checked;21 new/36 field/20 object/23 forwarding host controls pass,2,048 complete private records match separate native Linux. Annotations production+0/total1; one invalid test size tag was removed. Latest WK scan stop is scalar access76 (V); last matching U scan63/60 and refresh877432 retain nullable metadata. WK pending.

[Source NULL contracts/CSV](nullable-trusted-forwarders-20261014/analysis.md): largest29 trust failures change one object (dput), unchanged WK gains0. Valid NULL test caller admits the unchanged original dput body/full load; all29 authority tables exact and swake_up_one preserved. Source guards retain trusted-or-NULL contracts; private pointer selection preserves capabilities. Kernel215e4ffe8 fixes nonzero-scalar acceptance and NULL-state precision after an initial invalid control reached a native exception; subsequent invalid tests are load-only. Final clean image rejects the mixed scalar/NULL caller and matches2,048 separate-native records. 23 new/20 existing host controls pass. Annotations+0/total1; both allocator metadata stops remain caller877432/standalone63/60; actual callers/field lifetimes/WK pending.

[Typed source caller/CSV](trusted-source-callers-20261014/analysis.md): largest29 reference/trust group splits23 caller arguments/4 field-or-CPU origins/2 callback containers. Unchanged WK cohort gains0. The unchanged original ptrace_may_access gains one independent body/full load with a stock current-task test caller;2,048 same-task results match separate native Linux, NULL/scalar callers reject. This is supplemental typed-caller evidence, not a BusyBox closure. Source operands/authority exact; annotations+0/total1. Both allocator closures still stop on nullable metadata arithmetic (caller877432; last matching standalone63/60). Actual callers and field/callback lifetimes remain open.

[Required typed arguments/CSV](native-trust-contracts-20261014/analysis.md): the complete29-function BusyBox reference/trust group gains0 bodies/0 full loads. Eleven objects gain14 checked global argument contracts and reject untyped measurement callers; eighteen retain earlier pointer stops. All29 authority tables stay exact. The completed opaque argument description admits the representative;2,048 records match separate native Linux and NULL/scalar/untrusted callers reject. Production annotations+0/total1. Both allocator closures still stop on nullable metadata arithmetic (caller877432; last matching standalone63/60). Admitted typed callers, field lifetimes and WK acceptance remain open.

WK's [open-boundary BusyBox measurement](../../docs/history/wk-runs/wk-busybox-open-scoped-20261014-result/analysis.md) is published: U owns55 missing bodies, led by29 reference/trust failures, then9 loops and7 field-authority failures. This replaces the greedy_80 ordering for subsequent U work. The completed loop comparison below remains its own frozen source/image measurement.

[Independent/nested loops and CSV](nested-source-loops-20261014/analysis.md): complete71-function group gains four bodies and four complete KVM loads (`rb_next`, `rb_prev`, `m_next`, `perf_event_groups_next`); three regression closures stay blocked, both hash controls retain admission. All76 authority tables stay exact;2,048 nested scans match separate native Linux. The recorded image directory changed, so both arms are freshly typed/loaded on retained P image b7928a4c3dfb; no old receipt is reused. Both allocator closures still need non-null metadata; completed caller retries reject at877432 processed. Source cycles/promises and jump limits remain stops. Annotations+0/total1; WK pending.

[Finite reader loops/CSV](finite-readers-20261014/analysis.md): complete71-function largest U loop group gains seven named bodies and four complete KVM loads (`saved_cmdlines_next`, `strrchr`, both `t_next` entries). Three remaining regressions gain one body, `trace_probe_match_command_args`, then strcmp rejects; both hash controls retain admission. All76 authority tables stay exact. 2,048 pointer/NULL-return scan records match separate native Linux;12 new,10 periodic,33 source and6 sequential controls plus callback suite pass. Both allocator closures retain nullable metadata stops, caller877432 processed; no construction or non-null fact is promoted. WK pending; annotations+0/total1.

[Caller loop iterators/CSV](caller-loop-iterators-20261014/analysis.md): five remaining U regressions gain two complete KVM loads and two named bodies (`hash`, `htab_map_hash`); all sixteen controls remain admitted. Eleven WK iterator exit-splitting crashes regain compilation; their new admission remains unmeasured. All authority tables stay exact; 2,048 nested-loop executions match separate native Linux. Remaining complete-load stops are BTF modifier traversal, strcmp and the instruction limit in trace-command comparison. Both current allocator closures still stop on nullable metadata pointers; older-prefix controls do not supersede them. WK pending; annotations +0, total 1.

[Step-local packets/CSV](step-local-packets-20261014/analysis.md): the five remaining U regressions gain two named bodies, zero full loads. BTF argument indexing and trace argument-type comparison now reach callee loops; three other loads stop before instruction analysis without a terminal diagnostic. All sixteen controls retain admission; 2,048 complete packet-loop calls match separate native Linux. All authority tables stay exact. Both allocator closures remain blocked by nullable metadata pointers. WK pending; annotations +0, total 1.

[Read-loop regressions/CSV](loop-reader-regressions-20261014/analysis.md): the complete 16-function U loss group gains ten full KVM loads; all ten bitmap scans recover after ordinary-reader inspection. Five V controls retain admission, and 2,048 bitmap/clump executions match separate native Linux. Five U losses remain at jump/instruction limits; parameqn already admits with preceding U changes. Both allocator closures still stop on nullable metadata arithmetic. Containing WK pending. Annotations +0, total 1.

[Core registration diagnostic/CSV](core-registration-20261014/analysis.md): P kernel `00643093e` supersedes U's uncommitted hook change, which has been removed. The 38-function comparison has stale embedded call IDs and claims zero admissions. Latest WK lists 14 U loop-related losses for triage; both allocator closures still stop on nullable metadata pointers. New annotations 0; existing total 1.
