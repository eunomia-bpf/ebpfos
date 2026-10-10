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

The source type walk now follows fixed-array record elements and the first
record in a flexible tail. The canonical tracepoint registration writer gains
**two stores to `struct callback_head.func`**, both of `rcu_free_old_probes`,
with compatible BTF prototypes. **Eight other stores remain identical**.
Compiler controls preserve nominal identities and refuse wrong offsets,
out-of-range fixed elements and flexible-array capacity. This supplies source
effects only. APIC and clock still have unknown updates/writes; no immediate
closure gain is predicted. [Ranking](PRIORITY.md); no SC-owned regression.

Latest completed WK 212020: **2,829 own-body / 2,602 closure-complete**;
**2,168 indirect / 139 binding** barriers, no SC-owned admission losses.
Active WK 001808's full verdict is pending. Earlier compiler changes await WK
acceptance; no SC full run or KVM execution.

Raw: `results/sc-hub-source-20261010.tar.gz` (`delta.json`, `summary.json`,
`check.py`, paired canonical store rows, compiler-control logs, frozen sources).
Earlier private-address repair: `results/sc-key-escape-20261010.tar.gz`;
withheld candidate: `results/sc-hub-key-domains-20261010.tar.gz`.
Ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target verdicts: `results/sc-hub-verdicts-20261010.tar.gz`.
