# SC whole-image call target sets: status detail

Moved off `archive/experiments/sc-static-calls/STATUS.md` on 2026-10-11 so that
page keeps the current result, rule ledger, open problems and links.

Relative links below (`*.md`, `*.csv`) resolve inside
`archive/experiments/sc-static-calls/`.

The source type walk now follows fixed-array record elements and the first
record in a flexible tail. The canonical tracepoint registration writer gains
**two stores to `struct callback_head.func`**, both of `rcu_free_old_probes`,
with compatible BTF prototypes. **Eight other stores remain identical**.
Compiler controls preserve nominal identities and refuse wrong offsets,
out-of-range fixed elements and flexible-array capacity. This supplies source
effects only. APIC and clock still have unknown updates/writes; no immediate
closure gain is predicted. [Ranking](PRIORITY.md); no SC-owned regression.

[Source-effect prerequisites](effect-prerequisites.md): WK already lifts assembly before SC, but `__switch_to_asm` still lacks its stack-register binding (8,639 closures blocked). Its unavailable effects cannot be discarded. APIC/clock remain open; no product or admission change.

Latest completed WK `162136`: **2,910 own-body / 2,699 closure-complete**
(net **+6 / +3**, no per-rule attribution or admission losses). **2,168
indirect-call** compiler barriers remain. APIC read blocks **9,146**
compiled closures, sorting helpers **9,146 / 9,144** and clock read **9,142**.
M2's saved `132432` source ranking puts
`clocksource.read` first at **1,491 core / 14,389 image roots**; both target
sets retain unknown source effects. [Current ranking](PRIORITY.md).

[Producer-site retention and stable publication](PRODUCER-SITES-20261010.md)
pass three existing compiler controls: 28 source rows, unchanged target-set
and dispatch decisions; report on/off IR is byte-identical. The canonical
query covers only seven hub writers. No closed target set or admission gain
is claimed; WK acceptance and differential execution remain pending.
Earlier [073245 comparison](wk-073245-summary.csv) keeps its stated scope.

Raw: `results/sc-hub-source-20261010.tar.gz` (`delta.json`, `summary.json`,
`check.py`, paired canonical store rows, compiler-control logs, frozen sources).
Earlier private-address repair: `results/sc-key-escape-20261010.tar.gz`;
withheld candidate: `results/sc-hub-key-domains-20261010.tar.gz`.
Ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target verdicts: `results/sc-hub-verdicts-20261010.tar.gz`.
WK replay: `results/sc-wk-hubs-20261010.tar.gz` (summary, 53 named losses,
observed target verdicts, source references and report-join check).

Committed extracts: [source stores](source-effects-20261010.csv),
[WK counts](wk-001808-summary.csv), [named losses](wk-001808-losses.csv),
[target verdicts](wk-001808-targets.csv). These summarize the two raw archives
above; they do not attribute WK gains to the new rule.

WK's next normal run retains `static-bindings.json.gz` and
`field-bindings.json.gz` from its existing C++ passes, including cache hits.
These expose unassociated updates, field producers and unresolved call sites
for the leading hubs. Existing IR-only cache records are recomputed once;
no compiler pass or admission rule changes. Raw host controls and tested
sources: `results/sc-wk-binding-reports-20261010.tar.gz`;
[CSV](wk-binding-report-controls-20261010.csv). No SC image batch was run.

| Candidate | Functions newly admitted | Differential test |
| --- | --- | --- |
| Follow SSA transport of literal code addresses in writer classification | Withheld: 0 changed producers in 316 stores / 14 core and hub functions | Read-only C++ IR probe; KVM not run |

Raw: `results/sc-core-code-producers-20261010.tar.gz` (`probe.cpp`, build
logs, `command.json`, `stores.jsonl`, `checks.json`);
[CSV](core-code-producers-20261010.csv). No product change. WK 035509's new
source reports are available; its admission results remain pending.

[Core write-domain check](merge-write-domains.md): retaining a verified
pointer-merge type changed none of 81 stores in three core functions.
Candidate withheld; no product change or KVM run. Raw:
`results/sc-merge-write-domains-20261010.tar.gz`;
[CSV](merge-write-domains-20261010.csv). APIC and clock remain open.

## Archived earlier rule-ledger rows (2026-10-10 era and superseded 2026-10-11)

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Expose private callback helpers lacking native prototypes, then simplify switches over complete literal source flows | Pending WK; [two existing sorting specializations lose `do_swap` and contain no indirect calls](PRIVATE-CALLBACK-HELPERS-20261010.md) | Ten helper and eight switch compiler controls, prior seven local-record controls and both suites pass; KVM pending |
| Expose typed local callback records through private helpers before actual-callback specialization | Pending WK; [four real sorting callers retain direct callbacks instead of unresolved helper dependencies](LOCAL-CALLBACK-RECORDS-20261010.md) | Seven compiler boundary controls and existing suites pass; KVM pending |
| Retain bounded variable addresses within complete private allocations when classifying source writes | Pending WK; [204 false unknown writes removed in 604 scoped stores](PRIVATE-INDEXED-EFFECTS-20261010.md), APIC/clock remain open | Thirteen indexed-storage and fifteen private-writer compiler controls, plus existing suites, pass; KVM pending |
| Follow bounded scalar writes through private helpers without treating local scratch as global callback storage | Pending WK; [324 false unknown writes removed in scoped source checks](PRIVATE-WRITER-EFFECTS-20261010.md), leading sets remain open | Fifteen compiler boundary controls and existing suites pass; KVM pending |
| Pair tracepoint registration reads through source descriptors and callback objects, including erased pointer slots | Pending WK; [289 initialized pairs at each of four scoped calls](REGISTRATION-PAIRS-20261010.md), unknown inputs/writers remain | Eleven existing compiler variants pass; KVM pending |
| Retain candidate dependencies of static-call function values in used initializers and instruction operands | Pending WK; [1,313 retained edges in three selected core/APIC bodies](BINDING-DEPENDENCIES-20261010.md), sets remain open | C++ dependency and existing extraction controls pass; KVM pending |
| Translate static-call function values to typed entries and preserve entry contracts across compiler target selections | Pending WK; [APIC/tracepoint reference checks](BINDING-VALUES-20261010.md), target sets remain open | Existing compiler controls and BPF codegen pass; KVM differential pending |
| Follow function values in used data initializers and instruction operands as compiled dependencies | Pending WK; [31 missing imports recovered in scoped source graphs](CODE-DEPENDENCIES-20261010.md) | C++ graph and existing extractor controls; KVM pending |
| Compile compatible callback field alternatives as one dispatch and publish it with every source field | Pending WK; [existing three-target control now lowers](MERGE-DISPATCH-20261010.md), canonical unknown writers remain | Compiler controls; KVM differential pending |
| Retain all actual source fields on callback pointer merges | Pending WK; [three firmware call sites recovered](READ-ALTERNATIVES-20261010.md), unknown writers remain | Two existing C++ compiler controls and four scoped canonical queries pass; KVM not run |
| Check actual source records on core callback pointer merges | 0; [prerequisite identified](CORE-TYPE-FLOW-20261010.md), no product change | Four scoped C++ queries; KVM not run |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending WK | Not executed |
| Retain containing source records across identity pointer PHIs, including callback overlays | Pending WK | Not executed |
| Require native alternatives and source index bounds for indexed effects; empty intervals stay empty | Pending WK; correctness repair | Not executed |
| Retain code-storage effects through pointer merges and numeric address operations | Pending WK; correctness repair | Not executed |
| Keep local addresses confined through bounded read-only merges | Pending WK; two false writer effects removed | Not executed |
| Follow native record elements in arrays when recovering callback containers | Pending WK; two callback producers recovered | Not executed |
| Retain target-set reports with WK's cached call preparation | 0; evidence retention only | Eight host orchestration checks; KVM not executed |
| Retain individual unknown writes in field publication reports | 0; [evidence retention](write-sites.md) | Three existing host compiler controls; KVM not executed |
| Distinguish scalar port I/O from callback-storage writes | Pending WK; [clock-source effects](port-memory-effects.md) | Existing host MC controls pass; KVM not executed |
| Decode safe MSR exception records when classifying callback-storage effects | Pending WK; [two scoped effects removed](safe-msr-effects.md) | Existing host MC controls and product build pass; KVM not executed |
| Separate inaccessible memory from source writes, including readonly pointer parameters | Pending WK; [18 false prefetch writers removed](addressable-effects.md), APIC/clock still open | Existing C++ controls and product plugin verification pass; KVM not executed |
| Resolve GEP members through unique native records at offset zero | Pending WK; [core dirty-folio callback field recovered](native-anonymous-record.md); target set remains open | Existing C++ controls and product pass verification pass; KVM not executed |
| Distinguish control-register reads and descriptor loads from callback writes | Pending WK; [two false core writers removed](cpu-read-effects.md), 93 sites unchanged; APIC/clock remain open | Existing MC controls and product pass verification pass; KVM not executed |
| Attribute descriptor stores to their complete 10-byte source span | Pending WK; [four unclassified callback writers removed](descriptor-write-effects.md), 67 sites unchanged; APIC/clock remain open | Existing MC/source-span controls and product verification pass; KVM not executed |
| Preserve modular field positions when classifying callback storage | Pending WK; [correctness repair](record-effect-wrap.md) | Paired existing host compiler controls and product plugin check pass; KVM not executed |
| Retain exact native aggregate member identities | 0; [candidate withheld](native-subrecord-effects.md): no changed write effects in eight core/hub functions | Paired C++ source analysis; KVM not executed |
| Review completed WK `035509` call barriers | 0 named SC barriers removed; no per-rule admission credit | Existing WK stock KVM admission; no entry execution or new differential test |
| Trace compiled callback imports through source initializers | 0; [diagnostic repair](CODE-ADDRESS-IMPORTS.md) | Existing C++ audit completes 34 scoped roots; 12 baseline rows unchanged; no KVM execution |
| Retain unavailable native write footprints | 0; [candidate withheld](native-write-footprint.md): scheduler source domains do not match the tail prototype | Scoped C++ host check; no KVM execution |
| Consume complete fixed-word operation footprints | 0; [candidate withheld](operation-effects.md): no established current WK gain; operand annotations do not cover separate status writes | Ten C++ BTF lookups and saved preparation log; no KVM |
| Retain validated source containers for the selected write while checking every incoming native span | Pending WK; [one scoped store span recovered in a CORE scheduler body](SELECTED-CONTAINERS-20261011.md), APIC/clock remain open | Two actual bodies LLVM-verified with unchanged instructions; both compiler suites and boundary controls pass; no KVM |
| Recover bounded source-variable spans through selected per-CPU areas while retaining callback overlays and encoded code storage | Pending WK; [three false writers removed in three CORE bodies](SELECTED-AREA-EFFECTS-20261011.md), APIC/clock remain open | Six actual bodies LLVM-verified with unchanged IR; compiler controls; no KVM |
| Distinguish translation-state changes from callback-storage writes; retain complete INVPCID descriptor reads and opaque CPU observers | Pending WK; [five false writers removed in three bodies, two in CORE](TRANSLATION-EFFECTS-20261011.md); APIC/clock remain open | Six actual bodies LLVM-verified with unchanged IR and 18 unchanged assembly summaries; existing compiler controls; no KVM |
| Retain missing source effects while lazy definitions remain unread; distinguish definitions from available bodies | 0 claimed; WK pending; [ten false scoped closed sets removed, all 374 static bindings retain missing effects](SOURCE-EFFECT-COMPLETENESS-20261011.md) | Ten actual bodies LLVM-verified with unchanged source IR; eager/lazy compiler controls; no KVM |
| Compare complete duplicate native record graphs in callable prototypes, retaining qualifiers and annotations | Pending WK; [three false prototype refusals removed](NATIVE-CALL-CONTRACTS-20261011.md); historical partial-reader dispatches now refuse missing source effects | Four actual bodies LLVM-verified; existing compiler suites and graph boundary controls pass; no KVM |
| Preserve whole native data domains across wrapping record indices while retaining callback/erased-code producers and every enclosing view | Pending WK; [14 false writers removed in six core printk bodies](RECORD-DOMAIN-EFFECTS-20261011.md), APIC/clock remain open | Six actual bodies LLVM-verified with identical IR; existing compiler suites and safety boundary controls pass; no KVM |
| Decode operand-independent MC effects and retain complete indirect output spills for all register/memory alternatives | Pending WK; [eight false writers removed in seven timekeeping bodies](CLOCK-CONSTRAINT-EFFECTS-20261011.md), including four CORE sites; APIC/clock remain open | Seven actual bodies LLVM-verified with unchanged IR; existing compiler controls; no KVM |
| Preserve complete per-CPU read effects | 0 claimed; [candidate withheld](CPU-READ-STAGE-20261011.md): nine later MC writers removed, zero changed sites in five saved WK binding inputs | Five actual CORE bodies LLVM-verified; 11 static/53 indirect compiler groups pass; no KVM |
| Retain original source variables on per-CPU area operations and validate their exact member offsets before callback-effect discovery | Pending WK; [43 false writers removed across four CORE bodies](CPU-AREA-SOURCE-20261011.md), APIC/clock remain open | Five actual bodies LLVM-verified; source-effect metadata is the only IR difference; compiler controls pass; no KVM |
| Validate enclosing views and recover source-private caller inputs after hidden-global promotion | 0; [both candidates withheld](CORE-SOURCE-SPANS-20261011.md), all 47 scoped unmatched stores unchanged | Five actual CORE/hub bodies LLVM-verified; no KVM |
| Consume existing complete per-CPU store/arithmetic footprints using execution descriptors and native source spans | Pending WK; [42 false writers removed across four CORE bodies](CPU-WRITE-EFFECTS-20261011.md), clock/APIC remain open | Five actual bodies LLVM-verified with unchanged printed instructions; existing compiler controls; no KVM |
| Attribute complete writes to exact scalar callback globals; retain typed targets and all writer forms without closing escaped storage | Pending WK; [four core stores leave unrelated field effects](SCALAR-CALLBACKS-20261011.md), APIC/clock stay open | Three actual bodies LLVM-verified; existing compiler controls and both suites pass; no KVM |
| Retain actual stored function values through SSA and integer encoding | Pending WK; [erased-storage correctness repair](STORED-CODE-20261011.md), 218 scoped CORE stores unchanged | Six new store forms, 45 native-record groups and both compiler suites pass; no KVM |
| Repeat validated source-view discovery after the initial type walk | 0; [candidate withheld](SCHEDULER-SPANS-20261011.md): all 116 prepared store rows unchanged; enclosing tree and CPU-selection spans remain unknown | Eight actual bodies queried in place and LLVM-verified; no KVM |
| Partially evaluate literal callbacks with constant source bodies and dominating NULL guards | 0; [candidate withheld](CONSTANT-CALLBACK-SCREEN-20261011.md): one scheduler edge removed, both arms retain GS INC/DEC failures | Eighteen compiler controls and callback replay pass; no KVM |
| Retain indirect callback return identities from native signatures | 0; [candidate withheld](CORE-RETURN-SCREEN-20261011.md): two identities recover, no store or target-set change | Paired C++ checks on four CORE bodies; no KVM |
| Partially evaluate literal absent callbacks before ordinary helper inlining | Pending WK; [scheduler caller loses one unresolved helper edge](ABSENT-CALLBACKS-20261011.md); public helper stays open | Twelve compiler controls and both suites pass; 118 BPF instructions, no CALLX; KVM differential pending |
| Rank unavailable assembly dependencies by their recorded preparation failure | 0; [reporting correction](CORE-FIELD-PREREQUISITES-20261011.md), no compiler change | Three saved roots retain all 2,411 dependency counts/examples/order; 58 report controls pass; no new KVM |
| Preserve actual global source contracts through extraction and dead-global cleanup | Pending WK; [three CORE bodies retain instruction structure and two CPU-selection identities return](GLOBAL-CONTRACTS-20261011.md) | Existing metadata and eight lazy/eager compiler controls pass; KVM pending |
| Retain uncertainty when possibly poison integer callback address bits are frozen | 0 claimed; [compiler correctness repair](FROZEN-CALL-VALUES-20261011.md), WK pending | Failed baseline and five repaired boundaries; static/indirect compiler suites; 41 scoped core store classifications unchanged; no KVM |
| Require complete incoming storage effects on cyclic tree-pointer merges | 0; [scoped core readback](TREE-NATIVE-EFFECTS-20261011.md): `rb_erase` retains twelve unresolved stores, `rb_insert_color` none; no relaxation | All 75 canonical/prepared store classifications agree; LLVM verified, query leaves both bodies unchanged; no KVM |
| Follow frozen finite offsets only when LLVM proves their operands defined | 0 claimed; [compiler correctness repair](FROZEN-FIELD-OFFSETS-20261011.md), earlier allocator recovery retained | Failed baseline and repaired compiler boundaries; canonical/prepared checks; no KVM |
| Retain common native pointees across finite selections of pointer fields | Pending WK; [one CORE allocator write recovered](FINITE-FIELD-POINTEES-20261011.md), APIC/clock remain open | Paired actual-body compiler checks and both suites; no KVM differential |
| Retain exact source containers and incoming declarations on erased pointer merges for write effects | Pending WK; [27 two-body diagnostic recoveries](SOURCE-MERGE-EFFECTS-20261011.md), later caller-complete scoped check retains 23 scheduler stores; APIC/clock remain open | Two actual bodies LLVM-verified with identical instructions; compiler boundary suites; no KVM |
| Rank retained source writers by CORE/image reach after WK's complete run | 0; reporting change, target sets still open | M2's four-root traversal and eight independent writer traversals agree; no new guest; [CSV](priority-175901-checks-20261011.csv) |
| Require a proved non-null selection before excluding a NULL incoming storage span | 0; candidate withheld: eight NULL-bearing CORE spans, zero non-null proofs | Eight actual CORE bodies pass LLVM verification; no lowering, fixture or KVM; [CSV](core-null-span-screen-20261011.csv) |
| Retain actual emitted direct-call targets alongside source dependencies before linking and closure measurement | 0 claimed; [saved ACPI caller gains its missing real `strlen` dependency](COMPILED-CALL-EDGES-20261011.md), WK pending | Same saved object bytes; eight artifact and 67 WK host controls pass; no KVM differential |
| Require defined pointer-freeze operands before retaining callable/key/object sets, field identities or data spans | 0 claimed; [safety repair](POINTER-FREEZES-20261011.md), WK pending; six leading source bodies contain no freezes | Old compiler fails new control; repaired boundaries and both compiler suites pass; no KVM |
| Retain NULL and adjusted tree-node inputs while checking every incoming storage domain | 0; [remaining scheduler input obligations](CORE-MERGED-INPUTS-20261011.md); no product relaxation | Actual call lacks a known-nonzero proof and nonnull contract; unchanged-body LLVM checks; no KVM |
| Retain known callers' storage domains after export or address escape, independently of callable value closure | 0 claimed; [21 dropped checks restored in a CORE scheduler body](CALLER-STORAGE-EFFECTS-20261011.md); APIC/clock stay open, WK pending | Old compiler fails new export control; repaired compiler suites and paired actual-body checks; no KVM |

## Archived status narrative (before the 2026-10-12 condenses)

Relative links below (`*.md`, `*.csv`) resolve inside `archive/experiments/sc-static-calls/`.

recover six scoped store classifications in the leading printk writers by
following private argument-plus-constant returns. All actual storage views,
code markers and other callee writes remain; two conditional stores were
unresolved at that step. WK admission/closure delta and KVM differential remain pending.

Latest completed WK `210138`: **17,643 compiled / 3,002 own-body / 2,776
closure-complete** out of 20,965. Its mixed compiler delta is
+5 / -10 / -8; no isolated SC credit. APIC read/write
remain open, blocking **12,631 / 12,630** overlapping compiled closures;
unresolved indirect target sets still stop **2,189** bodies.
frequency screen. All 19,538 unproved writes remain obligations; no source
effect or target-set uncertainty is discarded.

The NULL-span screen reads only eight leading CORE writers from canonical IR:
`rb_erase`, `dequeue_entities`, `shrink_folio_list`, `handle_mm_fault`,
`update_cfs_rq_load_avg`, `pcpu_block_update`, `__perf_event_overflow`,
`reclaim_list_global`. All eight NULL-bearing merge spans are in `rb_erase`;
LLVM proves none non-null at the store. The proposed exclusion is withheld.
Other caller/producer bodies remain unread, so scoped store classifications
cannot replace WK's complete writer ledger. [Key data](core-null-span-screen-20261011.csv);
raw `results/sc-core-null-span-screen-20261011.tar.gz` retains the C++ query,
outputs and failed early launch followed by the successful completed build/run.
LLVM/Clang 18.1.3; canonical assets read in place, no full-image round or execution.

Rule ledger (rule → functions newly admitted → differential test):

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bounded leading-array effect candidate withheld after paired applicability check | 0 claimed; [two secondary span repairs leave all 36 data classifications unchanged](CORE-RING-EFFECTS-20261011.md); no product change | Failed baseline/passing candidate compiler controls; four core source diagnostics; no KVM |
