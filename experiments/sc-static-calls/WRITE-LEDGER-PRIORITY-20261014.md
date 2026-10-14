# SC write-ledger priority, October 14

| Group / rule status | Functions | CORE / image reach | Newly admitted | Differential test |
|---|---:|---:|---:|---|
| Known targets and prototypes; complete write ledger still required | 75 | 1,581 / 14,887 | 0 | Not run |
| Same obligation plus open parameter values | 12 | 1,577 / 14,851 | 0 | Not run |
| Missing storage identity/prototype/targets | 10 | 1,577 / 14,853 | 0 | Not run |
| Per-CPU metadata writers: nominal-type shortcut withheld | 20 scoped | Highest writer: 1,580 / 14,857 | 0 | No KVM; C++ source diagnostics |

All 121 current indirect-call roots form 14 normalized groups. The largest
75-root group contains only `unattributed_memory_writes`: target enumeration
alone cannot close it. WK records 21,796 such write sites. M2's existing
reachability tool ranks contributors; counts overlap and predict no admissions.

The exact cached WK assembly input supplies the complete 20-function per-CPU
writer group: 178 stores, 98 accepted by existing data-span analysis.
The leading writer's 13 stores still reject complete domains despite known
BTF record types. Incoming storage checks remain required; no compiler rule
is shipped. The diagnostic's initial helper-name build error and corrected
build are retained separately.

The complete current greedy_80 SC share is 1,190 entries: 942 indirect bodies,
242 bindings, five recursive bodies and one indirect source edge. [CSV](WRITE-LEDGER-PRIORITY-20261014.csv)
contains every current root group, priority writers and scoped store counts.
Raw recipes, input hashes and C++ results: `results/sc-write-ledger-priority-20261014/evidence.tar.gz`.
Canonical artifacts were reused; the exact retired derivative was leased from
P9 in memory. WK owns full acceptance; no SC admission regression occurs in
its `112157Z` checkpoint.
