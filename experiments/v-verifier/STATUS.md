# Verifier lane status

Admission and closure come from [WK](../wk-whole-kernel/STATUS.md). [Latest type readback/CSV](WK-TYPE-READBACK-20261012.md) uses completed `210138`; active `235356` has no final verifier delta.

| Rule / result | Functions newly admitted | Differential test |
| --- | --- | --- |
| Historical V regression repairs | Four original losses remain admitted; later `is_x86_event` PMU phase failure stays open | Existing rule-specific controls |
| [Literal index-table arguments](CONSTANT-INDEX-ARGUMENTS-20261011.md) | 0 across four callers in containing WK `210138` | 8,192 pairs, zero differences |
| [Numeric scalar-reader indices](NUMERIC-INDEX-READERS-20261011.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Native inputs / kfunc return ABI](DEFINITION-PARAMETERS-20261012.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Record-to-byte writer forwarding](RECORD-BYTE-FORWARDING-20261012.md) | Pending containing full run; UUID/GUID caller ABI repaired in scoped compilation | 8,192 pairs, zero differences |
| [Complete union output arguments](UNION-ROOT-20261012.md) | Pending containing full run; four scoped ABI changes, unchanged executable bytes | 8,192 pairs, zero differences |
| Largest memory-null type cluster | No new rule; sampled source/L1 layouts differ | Source diagnostics only |

Priority remains [core nofault copy](NOFAULT-HUB-20261011.md): R8 binding emits; [WK's newer scope](../../docs/history/wk-runs/wk-20261011T235356Z-hub-load-stop-readback.md) passes CPU preparation and stops at missing `init_top_pgt` extern BTF. U's storage binding and source/destination typing remain open. No new pointer/write contract or per-CPU change. [Historical technical record](../../docs/history/2026-10-10-v-verifier-rounds.md#status).
