# SC whole-image call target sets: status detail

Moved off `experiments/sc-static-calls/STATUS.md` on 2026-10-11 so that
page keeps the current result, rule ledger, open problems and links.

Relative links below (`*.md`, `*.csv`) resolve inside
`experiments/sc-static-calls/`.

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

## Archived 2026-10-10-era rule-ledger rows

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
