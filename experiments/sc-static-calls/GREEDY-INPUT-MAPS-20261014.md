# SC greedy_80 argument maps

| Group / rule | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Unresolved call targets; compose source maps across successive argument specializations | 942 bodies | 0 established; WK pending | All 942 scoped bodies checked, 1,398 call sites, unchanged operands; 13 metadata controls and 86 existing groups pass; no KVM |

| Complete SC share, by normalized cause | Size | CORE roots blocked | Image roots blocked |
|---|---:|---:|---:|
| Unresolved call targets | 942 | 1611 | 15149 |
| Unavailable bindings | 242 | 1580 | 14950 |
| Open source-call edges | 228 | 1579 | 14944 |
| Recursion | 5 | 1579 | 14955 |

[CSV](greedy-input-maps-20261014.csv) includes all 1,417 SC obligations.
Counts use WK/M2's saved graph and overlap; the largest group reaches 858
BusyBox roots. Its scoped reader first aborts on an inherited six-argument
map after reduction to three arguments. The producer now composes that map;
stale projections retain uncertainty. The old prepared `proc_fill_cache`
projection remains open. The source query's premature field-summary lookup
also failed; the final query uses ordinary value flow. Raw failures retained.

The shared unknown-write ledger affects 641 group bodies and remains the
leading target-set barrier. No closed set or admission gain is claimed.
Latest completed WK: 3,235 admitted / 2,994 closed, no SC loss; `221458`
remains incomplete. Compressed raw: `results/sc-greedy-input-maps-20261014/evidence.tar.gz`.
No full-image compilation, new guest, canonical copy or closure fixture.
