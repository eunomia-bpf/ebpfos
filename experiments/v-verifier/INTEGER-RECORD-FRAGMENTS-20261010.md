# Integer record register fragments

[Key data](INTEGER-RECORD-FRAGMENTS-20261010.csv). Raw:
`results/v-record-fragments-20261010/`, compressed as
`results/v-record-fragments-20261010.tar.gz`; the CSV records its full member
audit, size and SHA-256. Canonical IR, BTF and images are referenced in place.

| Rule / check | Functions newly admitted | Differential test |
|---|---|---|
| Preserve exact trailing allocation padding: a ten-byte integer `{i64,i16}` payload uses a sixteen-byte private result slot. Recover complete numeric register fragments from entry copies, SSA slices or exact unsigned debug expressions; retain the logical linking type. | Next containing WK run pending. Two touched Linux bodies change from aggregate-return emission failures to emitted objects; scoped admission remains zero. | Six-export integer union, signed-byte and bitfield control: 4,096 separate native/BPF KVM pairs, zero differences across all six observed words. |
| `arg_merge_offsets` / `__arg_track_join`, WK `132432` inputs | First rejects in canonical stock KVM on an infinite loop at instruction 39; second cannot open because its real `arg_join_imprecise` callee is absent from the single-body object. WK owns callee linking and the whole-image measurement. | No execution of these Linux bodies claimed. |
| Representative generic object, canonical stock KVM | All six exports independently safe; 191 instructions processed, 197 translated, seven total functions including the driver. | Native canonical Linux runs separately; BPF execution uses the existing `#108` image because canonical stock lacks this program's test-run operation. |
| Host diagnostics and exclusions | No admission claim. 1,031 matching pairs; twelve exclusions; two compatible separate-unit links and three incompatible links rejected. Four altered real entry-copy / SSA descriptions rejected; both originals recover. Existing parameter/linker controls pass. | Every numeric workstream and state effect compared; mismatched extent, fragment gaps, widths and encodings remain excluded. |

C++ LLVM lowering preserves physical register values and the logical linking
type. Verifier rules and limits are unchanged; no kernel-object memory
contract is added. Pointer/float payloads, incomplete/annotated descriptions
and escaping/exceptional calls stay excluded. LLVM 18.1.3 targets BPF v3;
the CSV records guest image identities and all named verdicts.

Raw retains the initial nested-array pointer-OR rejection, unsupported debug
expression emission and the host generator's optimized-away-store failure.
Final evidence is in `generic-expressions/`, `generic-stock/`, `stock/`,
`host-integer-linked/`, `host-value/` and `parameter-controls/`; small inputs,
objects, tools and recipes are in `derived/`. Final Linux objects match the
loaded objects byte for byte. Scalar workstream selection isolates the ABI control
and leaves nested stack-array lowering unresolved.

[WK's early table](../../archive/history/wk-runs/wk-20261010T132432Z-early-integer-results.md)
confirms both prior integer-result leaf admissions. Its
[compiler checkpoint](../../archive/history/wk-runs/wk-20261010T132432Z-compiler-checkpoint.md)
reports 36 gains and zero losses, including the three prior variadic
compilation regressions. The full admission delta remains pending; that
snapshot does not contain this extension. No separate whole-image run ran.
