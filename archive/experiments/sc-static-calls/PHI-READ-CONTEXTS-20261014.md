# Source declarations at PHI inputs

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Retain source records on each incoming PHI edge; missing-field group | 11 roots; all 122 indirect roots/186 calls checked | 0; one callback field/prototype recovers | Not run; existing object-type suite + 10 new controls pass |

The generic rule recovers `probe.lock` in `kobj_lookup`, retaining every source
producer. No existing field disappears; nominal type/address/prototype queries
stay identical. The new branch test fails on the baseline and passes with the
rule. Unknown, late, shifted, conflicting and frozen inputs still refuse.

M2 source reach: **1,577 CORE / 14,851 image / 839 BusyBox**, overlapping counts,
not admission predictions. The leading 75-root unknown-writer group remains
open. WK owns closure/admission acceptance; no closed set or new execution is
claimed. [Calls, cohorts and counts](PHI-READ-CONTEXTS-20261014.csv).

Canonical IR/BTF were read in place. Compiler: coherent `eb81cd3cf` + `4df444525`
and this rule. The additional 93 admitted source bodies have no indirect sites
at this source stage; they receive no verifier-regression credit. Raw source
queries, compiler snapshots and controls: `results/sc-phi-read-contexts-20261014/evidence.tar.gz`.
