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
