# Literal scalar-record inputs

Raw: `results/v-literal-record-inputs-20261012/`; [key CSV](LITERAL-RECORD-INPUTS-20261012.csv).

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind complete immutable scalar-record tables into their real leaf bodies before address transport; inline those bound bodies for existing table-value lowering | Pending WK; 47 calls in 23 actual CPU-path callers change, three dynamic/unbound calls remain | 2,048 separate-native KVM observations, zero differences; 1,270 distinct results |

The scoped source check exposes 423 integer field reads. The actual preparation tool builds and prepares this source population. Ten exclusion calls and repeated-call sharing pass; the new rule is idempotent. No count cap, pointer contract, kernel change or new KOperation is introduced. The representative changes an infinite-loop rejection at 1,708 processed instructions to execution admitted at 1,746; limits remain unchanged. Final compiler output is byte-identical to the executed pipeline. No original-body load or full-image run.

The broader existing ABI test fails its repeat-preparation assertion in both the committed baseline and candidate: numeric-profile attributes disappear on the second pass. Normalized paired IR is identical; the new mode matches neither arm. The subsequent [constant-bound numeric-graph repair/CSV](BOUND-NUMERIC-GRAPHS-20261012.md) fixes that pre-existing limitation. Initial host descriptor-order and frontend-specialization failures are retained.
