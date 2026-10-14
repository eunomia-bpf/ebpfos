# Known caller write guards

| Generic rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Correlate each known caller with acyclic write guards, retaining unknown public inputs | 431 recorded producer bodies; one changes | 0; WK pending | Paired C++ discovery removes two false unknown writes; callback producer records and IR operands identical |

The producer scope follows the [leading unknown-writer ranking](OPEN-SYMBOL-GROUP-20261014.md)
(1,581 CORE / 14,884 image roots, overlapping source reach).
The changed producer is BusyBox-executed `pcpu_chunk_refresh_hint`.
Unattributed writes decrease 1,089→1,087. Its own unresolved-symbol failure
is unchanged; this refines the callback writer ledger, not that separate
binding failure. The existing compiler suite passes, and nine caller/range
checks retain unknown inputs, restore selected frames and refuse cyclic
exclusions. The baseline fails the new known-public-caller control.

[Producer scope, write deltas and controls](public-effect-guards-20261014.csv).
LLVM 18.1.3; same WK assembly IR/BTF in both arms. WK retired the derivative
after both queries; the initial hash readback and completed outputs remain.
The 20,577 unread
definitions keep target sets open; no KVM or entry execution was performed.
Compressed commands, source snapshots and paired outputs:
`results/sc-public-effect-guards-20261014/evidence.tar.gz`.
WK owns containing admission, barrier-table and closure counts.
