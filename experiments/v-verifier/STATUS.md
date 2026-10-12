# Verifier lane status

Admission and closure come from [WK](../wk-whole-kernel/STATUS.md). Completed `235356` has 3,015 own-body admissions and no losses against `210138` across changed compiler/image context. Later rules require their next containing full run; the earlier [type readback/CSV](WK-TYPE-READBACK-20261012.md) retains its `210138` scope.

| Rule / result | Functions newly admitted | Differential test |
| --- | --- | --- |
| Historical V regression repairs | Four original losses remain admitted; later `is_x86_event` PMU phase failure stays open | Existing rule-specific controls |
| [Opaque scalar-record parameter views](OPAQUE-RECORD-ARGUMENTS-20261011.md) | **1: `acpi_get_resource_memory`**, also newly closure-complete in WK `235356`; whole-context gain | 8,192 pairs, zero differences |
| [Literal index-table arguments](CONSTANT-INDEX-ARGUMENTS-20261011.md) | 0 across four callers in containing WK `210138` | 8,192 pairs, zero differences |
| [Numeric scalar-reader indices](NUMERIC-INDEX-READERS-20261011.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Native inputs / kfunc return ABI](DEFINITION-PARAMETERS-20261012.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Record-to-byte writer forwarding](RECORD-BYTE-FORWARDING-20261012.md) | Pending containing full run; UUID/GUID caller ABI repaired in scoped compilation | 8,192 pairs, zero differences |
| [Complete union output arguments](UNION-ROOT-20261012.md) | Pending containing full run; four scoped ABI changes, unchanged executable bytes | 8,192 pairs, zero differences |
| [Inlined scalar output register ABI](REGISTER-OUTPUT-ABI-20261012.md) | Pending next containing WK run; four measured helpers gain eight-byte output prototypes, unchanged executable bytes | 8,192 pairs, zero differences; NULL/scalar callers reject |
| Largest memory-null type cluster | No new rule; sampled source/L1 layouts differ | Source diagnostics only |

Priority remains [core nofault copy](NOFAULT-HUB-20261011.md): R8 binding emits. [WK's scope](../../docs/history/wk-runs/wk-20261011T235356Z-hub-load-stop-readback.md) stops at missing `init_top_pgt` extern BTF; [U's subsequently pushed initializer repair](../u-imports/cpu-initializer-witnesses-20261012.md) opens the real linked body but rejects unsized argument 0 before own-body verification. Source/destination range typing remains open; next containing WK verdict pending. No new pointer/write contract or per-CPU change. [Historical technical record](../../docs/history/2026-10-10-v-verifier-rounds.md#status).
