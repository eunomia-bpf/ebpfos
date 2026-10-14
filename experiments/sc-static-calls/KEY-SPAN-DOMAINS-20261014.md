# Static-key write domains

| Generic rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Complete storage spans exclude writes outside key function cells | 100 recorded producers / 374 keys | 0; WK pending | Paired C++ source discovery: 748 false candidate edges removed; IR operands/attributes unchanged |

`srcu_delay_timer` and `srcu_invoke_callbacks` cease appearing in every key's
candidate set. Complete parent views, key cells, overruns and unknown
addresses retain their obligations. Key storage uses exact domain visits:
a data-only shortcut cannot exclude a function cell declared as `void *`.
Five new span controls and 86 existing compiler groups pass.

[All keys, producer scope and controls](key-span-domains-20261014.csv).
All 374 sets remain open; 21,354 unread definitions explicitly prevent
closure. The input is WK's retained binding-stage IR; earlier assembly IR
lacks generated producer names. LLVM 18.1.3; no compiler batch, KVM or entry
execution. Raw paired queries, commands and snapshots:
`results/sc-key-span-domains-20261014/evidence.tar.gz`.
The preceding context-enumeration candidate changed no target set across
31 mutation producers and was withdrawn. WK owns containing admission,
barrier-table and closure counts.
