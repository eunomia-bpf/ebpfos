# Whole-image compiler checkpoint and named movement

**18,147/20,965 original functions compiled**, plus 528/660 auxiliary bodies. The whole-image controller is preparing loads; own-body admission and closure-complete remain pending. No entry executes. [Counts](counts.csv), [every named gain/loss](changes.csv), [cause-only ranking](causes.csv), and [all uncompiled-callee blockers](uncompiled-callees.csv).

| Scope | Normalized cause | Functions |
|---|---|---:|
| compiler own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2125 |
| compiler own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 264 |
| compiler own body | codegen: unsupported argument ABI | 108 |
| compiler own body | types: unmaterialized native function address | 66 |
| compiler own body | codegen: BPF stack limit exceeded | 38 |
| compiler own body | codegen: only small returns supported | 36 |
| compiler own body | inline assembly: typed CPU/context storage binding required | 27 |
| compiler own body | codegen: unsupported LLVM opcode | 4 |
| compiler own body | codegen: unimplemented opcode | 0 |
| source dependency only | dependency not compiled | 9238 |

Compiler rows rank normalized cause alone. The source-only row counts compiled originals with known uncompiled dependencies; it is separate from load/verifier verdicts and does not add compiler failures.

On the same original-name cohort, preceding complete `221458Z` has 18,447 compiled bodies: **20 gained /320 lost, net −300**. Loss triage owners are V 283 and SC 37. Canonical IR, source BTF, source table and linker map match; compiler, verifier image/BTF and native preparation/boundary differ. This comparison does not attribute movement to a compiler rule or infer admission regressions. The normal comparable-input publisher correctly reports no matching production baseline; this is an explicitly different-context cohort readback.

BusyBox compilation in this whole-image checkpoint is **756/1,012**, against 848: 2 gains/94 losses. These are compiler flags, distinct from the latest completed scoped 756/93/78 result. The active newer scoped controller keeps its frozen inputs and real admitted support bodies.

Source closure reaches known uncompiled bodies for 9238 compiled originals. The leading uncompiled callee is `fwnode_get_next_parent` (7746 overlapping compiled originals, SC); `fwnode_count_parents` and `fwnode_full_name_string` each block 7,729. The full rank excludes unavailable bindings and compiled-but-unchecked bodies. It is source dependency coverage, not a verifier verdict or predicted admission gain. Inline-assembly causes are separate normalized rows; unimplemented LLVM opcode has four failures, while the distinct literal unimplemented-opcode category has zero. Preparation/KVM dependency-not-compiled verdicts remain separate from these compiler causes.

Raw: `results/wk-20261014T114931Z/compiler-checkpoint.json.gz` and `compilation-only.jsonl.gz`; preceding `results/wk-20261013T221458Z/compilation-only.jsonl.gz`. This calculation’s source-name cohort and readback are compressed under `results/wk-20261014T114931Z/compiler-delta-readback/`. All 21,625 prepared rows join once; both compilation totals match their checkpoints. Raw per-function compiler diagnostics remain in `compile.zip`. Reading these records launches no compiler, guest or verifier and changes no measurement inputs. The current setup/compile clock is 12,060.38 seconds; it excludes load preparation, KVM and publication and is not complete incremental latency.

At 2026-10-15 09:18:32 UTC, the same live frozen controller has logged **19500/21625 processed load preparations**. [Progress extract](load-preparation-progress.csv); raw `results/wk-20261014T114931Z/load-preparation-progress.log.gz`. This is a completed-attempt milestone, including refused preparations, not a count of ready load objects or admitted bodies. Original compiled count18,147/20,965 is unchanged; current own-body admission and closure remain pending. The controller retains real global callee bodies or an explicit dependency refusal, unchanged guest limits and the same canonical inputs; no new whole-image run starts.

The same controller’s latest logged milestone at 2026-10-15 10:36:57 UTC is **20900/21625 processed preparation entries**. The progress CSV retains all observations; readiness, admission and closure cannot be inferred from this counter. All inputs remain frozen and the scoped scheduler/BusyBox work adds no second whole-image batch.
