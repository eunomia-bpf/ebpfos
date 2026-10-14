# SC write-ledger priority, October 14

| Group / rule status | Functions | CORE / image reach | Newly admitted | Differential test |
|---|---:|---:|---:|---|
| Missing extern or binding; availability work remains | 158 | See per-root CSV | 0 | Not run |
| Known targets and prototypes; complete write ledger still required | 75 | 1,581 / 14,887 | 0 | Not run |
| Same obligation plus open parameter values | 12 | 1,577 / 14,851 | 0 | Not run |
| Missing storage identity/prototype/targets | 11 | 1,577 / 14,853 | 0 | Not run |
| Native addresses in escaping/read callback tables | 5 | See per-root CSV | 0 | Not run |
| Per-CPU metadata writers: nominal-type shortcut withheld | 20 scoped | Highest writer: 1,580 / 14,857 | 0 | No KVM; C++ source diagnostics |

WK's completed `163005Z` scope has 285 SC failures, including 122 indirect
roots in 14 disjoint groups. The leading 75 reach 852 BusyBox roots;
`pcpu_block_update` still leads writer reach (845 BusyBox, 13 stores).
The saved report retains 21,795 unknown write sites. M2's existing
reachability tool supplies overlapping source reach, not admission predictions.

The exact cached WK assembly input supplies the complete 20-function per-CPU
writer group: 178 stores, 98 accepted by existing data-span analysis.
The leading writer's 13 stores still reject complete domains despite known
BTF record types. Incoming storage checks remain required; no compiler rule
is shipped. The diagnostic's initial helper-name build error and corrected
build are retained separately.

The greedy_80 SC share remains 1,190 entries: 942 indirect bodies,
242 bindings, five recursive bodies and one indirect source edge. [CSV](WRITE-LEDGER-PRIORITY-20261014.csv)
retains every current SC root, all groups, leading writers and earlier scope.

Follow-up C++ checks ship no rule: the private-storage alias query was
terminated with no result after finding retained module assembly; the
record-index query lost WK's retired input, then found zero candidates among
3,972 present canonical names from 4,099 writer owners (127 absent).
The saved WK report has zero unsupported closed-dispatch ABI sites.
Canonical fallback is a different IR cohort, not a paired compiler check.
Raw recipes, source, failed/interrupted attempts and extracts:
`results/sc-write-ledger-followup-20261014/evidence.tar.gz`;
earlier 20-body evidence remains in `results/sc-write-ledger-priority-20261014/evidence.tar.gz`.
No new compilation, KVM or differential. WK reports 78/1,012 closures;
its one latest loss is V-owned. Full acceptance remains pending.
