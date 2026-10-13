# Verifier lane status

Admission and closure come from [WK](../wk-whole-kernel/STATUS.md). Completed `212637` has 3,243 own-body admissions and 2,905 closed originals, across changed compiler/image context. V candidates below await a containing full run.

| Rule / result | Functions newly admitted | Differential test |
| --- | --- | --- |
| [Checked buffer forwarding](FORWARDED-BUFFERS-20261013.md) | Pending WK; split copy-helper prototype repaired, instructions unchanged | 2,048 separate-native pairs, zero differences |
| [Identity-only table ABI](IDENTITY-TABLE-ABI-20261013.md) | Pending WK; xattr linked codegen clears | 2,048 separate-native pairs, zero differences |
| [Checked container arguments](CONTAINER-ARGUMENTS-20261012.md) | Pending WK; three rejected rotates retain six contracts | 2,048 separate-native pairs, zero differences |
| Historical V regression repairs | Four original repairs remain admitted in `212637`; `is_x86_event` PMU phase failure stays open | Existing rule-specific controls |
| [Saved regression/native-caller causes](TYPE-REGRESSION-CAUSES-20261013.md) | 0; two caller BTF mismatches, nine unbound native get-user interfaces; no production candidate | Local nominal allocation rejects; 256 native cases, zero differential pairs |
| [Opaque scalar-record parameter views](OPAQUE-RECORD-ARGUMENTS-20261011.md) | **1: `acpi_get_resource_memory`**, also newly closure-complete in WK `235356`; whole-context gain | 8,192 pairs, zero differences |
| [Literal index-table arguments](CONSTANT-INDEX-ARGUMENTS-20261011.md) | 0 across four callers in containing WK `210138` | 8,192 pairs, zero differences |
| [Numeric scalar-reader indices](NUMERIC-INDEX-READERS-20261011.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Native inputs / kfunc return ABI](DEFINITION-PARAMETERS-20261012.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Record-to-byte writer forwarding](RECORD-BYTE-FORWARDING-20261012.md) | Pending containing full run; UUID/GUID caller ABI repaired in scoped compilation | 8,192 pairs, zero differences |
| [Complete union output arguments](UNION-ROOT-20261012.md) | Pending containing full run; four scoped ABI changes, unchanged executable bytes | 8,192 pairs, zero differences |
| [Inlined scalar output register ABI](REGISTER-OUTPUT-ABI-20261012.md) | Pending next containing WK run; four measured helpers gain eight-byte output prototypes, unchanged executable bytes | 8,192 pairs, zero differences; NULL/scalar callers reject |
| Largest memory-null type cluster | No new rule; sampled source/L1 layouts differ | Source diagnostics only |

Priority: BusyBox type failures above the declared native set. Container checks are in WK's queued merged image; xattr's retained callback ABI is repaired. Checked buffer forwarding is pushed for the logic above native copies; original gains remain pending. Saved syscall/exec small-return failures require P/SC's native get-user register interfaces; U owns nullability and per-CPU. No new KOperations.
