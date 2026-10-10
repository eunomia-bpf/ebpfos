# Typed stores — shared read-side facts

Renewed option-(b) diagnostic; execution is pending. The earlier wrong-NULL
admission is retained in [the complete failed control](typed-pointer-stores-20261010.md).
No product rule, kernel-submodule commit or new WK admission is claimed.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Store nullability uses the stock read-side field/type predicates | Pending KVM; zero measured WK gain. No duplicate field table or verifier-budget change. | Pending; permitted read cases run separately from native Linux. Valid list/LRU publication remains a required positive, not assumed from negative rejections. |

Raw: `results/u-typed-store-read-facts-20261010/`; [key CSV](typed-store-read-facts-20261010.csv).
The diagnostic derives from kernel `286c34d8b`, canonical configuration and
LLVM 18.1.3. The source diff records concurrent P KOperation edits as well as
this temporary diagnostic; it does not attribute their effects to U.
Canonical IR/BTF/image are referenced in place. One selected-function control,
no whole-image run. [Test patch](../../tests/typed-pointer-stores/l1-read-facts-control.patch)
is retained outside product code. Persistent ownership transfer remains
unmodeled and fails closed; successful negative controls alone cannot accept
the memory model.
