# Scheduler reference ABI checks

| Rule / group | Advanced / admitted / lost | Differential test |
|---|---|---|
| Apply the existing native C ABI attribute checks to reference exports; complete 32-target group | Advanced 0; admission unmeasured; exports 23→23, lost 0 | Old compiler incorrectly exports `byval`; current compiler refuses all nine incompatible attribute cases; 156 controls pass |
| Complete 159-function scheduler class | 149 retain lowering: 152 calls +52 addresses; lost 0 LLVM-valid bodies | Every source-site status matches the preceding finalized-BTF check; WK admission/closure pending |
| Exact source/native prototype census, all 32 references | 23 match, nine refuse; no binding granted | The actual L1 type comparator accepts all 32 source/self controls and refuses the nine conflicts in the native image; three malformed requests refuse |

A matching source prototype and physical pointer registers do not establish the
native calling convention's parameter attributes. References can escape through
callback registration, so they now share the catalog's existing extension and
special-parameter checks. No original body, verifier rule, budget or dispatch
failure path changes.

The nine native type conflicts cover the same 14 remaining address uses. P needs
a provider whose emitted types match the requested source types. Preserve these
refusals. The census imports exact reachable source BTF graphs into private
metadata, including tags, before ordinary deduplication; it grants no memory or
call authority. Declaration-shaped and full-debug witness attempts failed and
are retained as excluded diagnostics, with no product finalization change.

Native ELF `681c9eb89b3d`; canonical IR `d391012a6ba4`, BTF `2148e80a7b61`;
LLVM18.1.3. No KVM execution or new admission is claimed. Borrowed canonical
inputs remain in place; no module/full-image batch ran.

[Counts](SCHEDULER-REFERENCE-ABI-20261015-counts.csv),
[ABI controls](SCHEDULER-REFERENCE-ABI-20261015-controls.csv),
[reference types](SCHEDULER-REFERENCE-ABI-20261015-types.csv),
[all source functions](SCHEDULER-REFERENCE-ABI-20261015-functions.csv),
[diagnostics](SCHEDULER-REFERENCE-ABI-20261015-diagnostics.csv).
Raw: `results/sc-reference-finalize-20261015/` (compressed commands, frozen
compiler, selected native definitions and excluded diagnostics).
