| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Keep original inline instructions when no unique image boundary exists | 0; scoped KVM replay deferred for PoC #2 | 9 host controls pass; 10,002 original/retained-source inputs match |

Raw: `results/p-frame-boundaries-20261018/`; key data: [controls.csv](controls.csv), [builds.csv](builds.csv). Both LLVM plugins build. The absent-target caller graph remains identical; present-target imports and missing-template rejection remain unchanged. The [30-function scope](scope.csv) is planned only: no scoped KVM compilation, verification or linking has run for this step. Host diagnostics establish no execution headline gain. Committed before restarting the semantic-contract PoC at the operator's request. Raw retained pending publication.
