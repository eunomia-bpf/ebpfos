| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native C argument liveness candidate: withheld | 0 new links;candidate stock loads9→6,lost3;production unchanged | All4 observed P poison-entry refusals plus5 prior scheduler controls;18 actual loader/verifier receipts replay exactly |

Raw: `results/p-source-call-arguments-20261018/`. [Scope](scope.csv),[paired verdicts](functions.csv),[counts](counts.csv). Both arms use the same image,native importer and shared `tools/rt.py source`;only frontend operand retention differs. Preserving the real C actuals removes poison,but the three mutex wrappers then pass their originalNULL nest-lock argument and the stock verifier rejects it as a trusted argument. No nullable contract was invented. The vfs_removexattr body still admits;native-entry eligibility was not tested. Candidate product changes were withdrawn completely. No new KOperation,verifier change,timing study or full-image batch. PoCs#2/#4 remain unaccepted;move on to registered-binding callers.

After `179d6f9da` was pushed,retired compressed raw and rebuildable candidate tools/intermediates;retained18 compact actual receipts,the candidate source and Python orchestration consumed by the next scoped run. [Retirement](retirement.csv).
