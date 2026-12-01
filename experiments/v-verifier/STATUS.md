# Verifier workstream status

Admission and closure come from [WK](../wk-whole-kernel/STATUS.md). Completed `025513Z` has 3,202 own-body admissions and 2,876 closed originals, across changed compiler/image context. [Named readback/CSV](WK-TYPE-READBACK-20261013.md) retains seven admitted regression/control bodies; the newer V rules await a containing run.

| Rule / result | Functions newly admitted | Differential test |
| --- | --- | --- |
| [Memory required across branches](PATH-REQUIRED-MEMORY-20261013.md) | Pending WK; four further core/source contracts in the nullable-memory cluster | 2,048 separate-native pairs, zero differences; baseline/nullable/short-map callers reject |
| [Late enclosing writers](LATE-ENCLOSING-WRITERS-20261013.md) | Pending WK; last V enclosing-object regression selects checked 504-byte memory after atomic binding | 2,048 separate-native pairs, zero differences; baseline and short-map callers reject |
| [Returned container readers](CONTAINER-RETURNED-READERS-20261013.md) | Pending WK; four more regression interfaces choose checked address words; scoped real-callee group leaves one writer obligation | Corrected typed-slot control: 2,048 separate-native pairs, zero differences; baseline caller rejects |
| [Checked container readers](CONTAINER-READERS-20261013.md) | Pending WK; 14 of 24 enclosing-object regression roots keep their reader ABI; ten retain obligations | 2,048 separate-native pairs, zero differences; baseline caller rejects |
| [Source user-address callers](USER-ADDRESS-CALLERS-20261013.md) | Pending WK; 40 regression entry callers repaired, original bodies unchanged; 48 further losses classified | 2,048 separate-native pairs, zero differences; five capability controls pass |
| [Selected record arguments](INDEXED-RECORD-ARGUMENTS-20261013.md) | Pending WK; allocator helper and caller change in the nine-function BusyBox group | 2,048 separate-native pairs, zero differences; baseline and short caller reject |
| [Read-only object arguments](READ-ONLY-OBJECT-ARGUMENTS-20261013.md) | Pending WK; eight checked argument views change in the 141 scalar-failure cluster | 2,048 separate-native pairs, zero differences; twenty contract controls pass |
| [Required output memory](REQUIRED-MEMORY-STORES-20261013.md) | Pending WK; 33 additional contracts across 31 failures, including 20 beyond the read rule | 2,048 separate-native pairs, zero differences; nullable/short callers reject |
| [Required memory objects](REQUIRED-MEMORY-20261013.md) | Pending WK; 280 checked arguments change in 268 of the 359 `mem_or_null` failures | 2,048 separate-native pairs, zero differences; nullable/short callers reject |
| [Checked buffer forwarding](FORWARDED-BUFFERS-20261013.md) | Pending WK; split copy-helper prototype repaired, instructions unchanged | 2,048 separate-native pairs, zero differences |
| [Identity-only table ABI](IDENTITY-TABLE-ABI-20261013.md) | 0 in containing `025513Z`; xattr now stops at a scalar-pointer access | 2,048 separate-native pairs, zero differences |
| [Checked container arguments](CONTAINER-ARGUMENTS-20261012.md) | 0 in containing `025513Z`; VMA nominal ambiguity and anon/vmap caller failures remain | 2,048 separate-native pairs, zero differences |
| Historical V regression repairs | Four original repairs remain admitted in `025513Z`; `is_x86_event`, `context_equiv`, `shmem_match` admit across changed context | Existing rule-specific controls |
| [Saved regression/native-caller causes](TYPE-REGRESSION-CAUSES-20261013.md) | 0; two caller BTF mismatches, nine unbound native get-user interfaces; no production candidate | Local nominal allocation rejects; 256 native cases, zero differential pairs |
| [Opaque scalar-record parameter views](OPAQUE-RECORD-ARGUMENTS-20261011.md) | **1: `acpi_get_resource_memory`**, also newly closure-complete in WK `235356`; whole-context gain | 8,192 pairs, zero differences |
| [Literal index-table arguments](CONSTANT-INDEX-ARGUMENTS-20261011.md) | 0 across four callers in containing WK `210138` | 8,192 pairs, zero differences |
| [Numeric scalar-reader indices](NUMERIC-INDEX-READERS-20261011.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Native inputs / kfunc return ABI](DEFINITION-PARAMETERS-20261012.md) | Pending containing full run | 8,192 pairs, zero differences |
| [Record-to-byte writer forwarding](RECORD-BYTE-FORWARDING-20261012.md) | Pending containing full run; UUID/GUID caller ABI repaired in scoped compilation | 8,192 pairs, zero differences |
| [Complete union output arguments](UNION-ROOT-20261012.md) | Pending containing full run; four scoped ABI changes, unchanged executable bytes | 8,192 pairs, zero differences |
| [Inlined scalar output register ABI](REGISTER-OUTPUT-ABI-20261012.md) | Pending next containing WK run; four measured helpers gain eight-byte output prototypes, unchanged executable bytes | 8,192 pairs, zero differences; NULL/scalar callers reject |
| Largest memory-null type cluster | No new rule; sampled source/L1 layouts differ | Source diagnostics only |

[Largest core ABI check/CSV](CORE-ABI-CHECK-20261013.md): existing preparation, reader and packet rules emit `__next_mem_range` in the two-definition source graph; its 13,379 saved blocked dependencies await WK. No new rule or execution.

Priority: the largest whole-image type causes, beginning with 355 `mem_or_null` failures. Required memory contracts extend U's shared nullability code at the maintainer's direction; original gains await WK. Container/xattr containing-run gains are zero; newer buffer and object rules remain pending. Native get-user interfaces belong to P/SC. Per-CPU remains U's; no new KOperations.
