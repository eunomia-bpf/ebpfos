# DF contracts across extracted assembly calls

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain decoded clear-DF preservation on each translated callee and its extracted declaration | None measured; original admission awaits WK. `copy_folio_from_iter_atomic` recovers 16 lost DF facts, with unchanged 629-instruction output. | 1,024 separate native/L1 protected-CALL pairs, zero differences; 99 verifier instructions, 296 JIT bytes. |
| Existing assembly rules over the complete catalog | 46 definitions / 47 aliases / 27 unavailable, five caller variants; three of four scoped originals emit | Same CALL family; no second whole-image compiler/admission batch |

[Key CSV](df-extraction-20261012.csv). Raw
`results/p-df-extraction-20261012/`, retained as the same-name `.tar.gz` after
publication. LLVM 18.1.3, native Linux 7.1.8 #10, fixture-free L1 #17;
canonical inputs are read in place. Missing-summary and set-DF controls stay
unknown; three extraction, eight source-ABI and seven CALL controls pass.
The source C argument ABI remains separate from this conditional DF fact.

Paired scoped checks remove only the new callee attribute from identical
source bodies. Both arms emit `iov_iter_zero` (484 instructions),
`copy_folio_from_iter_atomic` (629), and `read_zero` (62).
`copy_siginfo_to_user` retains a frozen aggregate's RSP transport and stops
at the same named-register codegen refusal. There is no isolated compilation
gain. Native CALL faults and compiled exception entry remain untested.

The completed WK readback's four admission losses are unchecked at delay
externs, rather than P-owned verifier rejections. MSR opcodes already clear;
APIC updates/writes and the compiled TRAP entry/IRQ-frame contract remain open.

A caller-name carrier draft was withheld in favor of the actual callee's
contract. Raw retains its checks, an initial test insertion error, a retired
WK catalog/tool failure, missing libbpf build headers, and the corrected
extraction invocation. Durable small tool/catalog inputs repaired setup;
no canonical IR, BTF or image was copied.
