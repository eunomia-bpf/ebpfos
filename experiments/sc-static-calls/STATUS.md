# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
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

The source type walk now follows fixed-array record elements and the first
record in a flexible tail. The canonical tracepoint registration writer gains
**two stores to `struct callback_head.func`**, both of `rcu_free_old_probes`,
with compatible BTF prototypes. **Eight other stores remain identical**.
Compiler controls preserve nominal identities and refuse wrong offsets,
out-of-range fixed elements and flexible-array capacity. This supplies source
effects only. APIC and clock still have unknown updates/writes; no immediate
closure gain is predicted. [Ranking](PRIORITY.md); no SC-owned regression.

[Source-effect prerequisites](effect-prerequisites.md): WK already lifts assembly before SC, but `__switch_to_asm` still lacks its stack-register binding (8,639 closures blocked). Its unavailable effects cannot be discarded. APIC/clock remain open; no product or admission change.

Latest completed WK `073245`: **2,856 own-body / 2,650 closure-complete**
(net **+16 / +11**, no per-rule attribution). The **2,168 indirect / 134
binding** barrier members are identical to `035509`. No SC-owned admission
losses; `init_scattered_cpuid_features` loses admission to a pointer bitwise
operation (V). APIC blocks **8,922** compiled closures; clock read **8,917**.
This run predates `71bd6151c`'s memory-domain correction; its acceptance is pending.

Saved-table review with WK's cause/owner classifier:
[counts, named-set comparison, hubs and loss](wk-073245-summary.csv).
Raw: `results/wk-history/wk-20261010T035509Z.tar.gz` and
`results/wk-20261010T073245Z/{summary.json,per-function.jsonl}.gz`;
WK's [audit and delta](../../docs/history/wk-runs/wk-20261010T073245Z-delta.md).
Earlier [target verdicts](wk-035509-targets.csv) retain their stated scope.
No new results directory, compilation or KVM run.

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
