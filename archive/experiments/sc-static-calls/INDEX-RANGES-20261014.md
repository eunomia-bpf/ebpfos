# SC record index ranges

| Group / rule | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Loads without a mapped call field; derive index bounds from extension widths and known bits | 310 bodies (14 executed) | 0 established; WK pending | All 942 greedy bodies checked; 8 call fields recovered in 7 bodies, 5 executed; unchanged IR; 13 arithmetic and 86 existing control groups pass; no KVM |

| Largest remaining executed groups | Bodies | Executed bodies | CORE roots blocked | Image-body roots blocked |
|---|---:|---:|---:|---:|
| struct dentry_operations | 17 | 13 | 1581 | 14947 |
| struct sched_class | 29 | 10 | 1582 | 14948 |
| load without a BTF field | 303 | 9 | 1588 | 14990 |

[CSV](index-ranges-20261014.csv) includes every field family and all eight changed
sites. Pipe confirmation and delayed-call prototypes now have their source
fields; the saved full producer ledger still reports unknown writes. No set
is claimed closed. M2's graph tool supplies reach: 858 BusyBox / 1,613 frozen
CORE / 15,149 of 20,965 image-body roots, overlapping. The two additional CORE
roots versus the earlier 1,611 are native preemption thunks; membership stays
frozen. Open-boundary admission remains WK's pending measurement.

LLVM 18.1.3; prepared source unchanged (`734e34062d15`), matching canonical
BTF read in place. Two uncached diagnostic printers are explicitly stopped;
shared metadata slots complete the group. The six array descriptions do not
justify an additional rule. Compressed raw, including failures and controls:
`results/sc-index-ranges-20261014/evidence.tar.gz`. No image batch, guest or closure fixture.
