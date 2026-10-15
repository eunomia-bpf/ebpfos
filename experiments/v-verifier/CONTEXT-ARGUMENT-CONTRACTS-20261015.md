# Context annotations and memory arguments

| Rule / group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Preserve synchronization tags while deriving checked memory arguments / nullable-memory cohort | 67 | **7** | **0** | **0** | Not run |
| Same rule / walk regressions | 2 | 0 | 0 | 0 | Not run |

[CSV](CONTEXT-ARGUMENT-CONTRACTS-20261015.csv). Function-level `context_acquire`, `context_release` and `context_try_acquire` had suppressed unrelated argument requirements. Their existing interpretation is shared with native forwarding; parameter, value and unknown tags remain barriers. Original annotations and all69 instruction bodies remain unchanged.

One real KVM scope:138 loads, all69 baseline ELFs and verdicts exactly match WK `20261015T003254Z`. Five entries reach body checks after their entry-contract stop; two pass nullable accesses and reach lock/scalar failures. Eighteen objects change. Compiler25490598d plus saved patch, LLVM18.1.3, L1c74a822dde65, four CPUs/4GiB, unchanged limits/field table. Current-source25 object and65 forwarding controls pass. No original body executes or differential runs; landing follows the coordinator's advancement criterion. WK supplies containing counts.

Raw: `results/v-context-memory-contracts-20261015/`, including paired objects/logs, comparisons, failed preparations and compressed build. Initial preparation omitted the captured native-inline input; the corrected input matches WK's hash. After WK retired its scratch tree, exact cached program prefixes supplied the completed comparison. A separate current-source diagnostic accidentally included foreign, uncommitted includes; the corrected build uses committed source plus only this rule.

Next: the explicit NULL-check mechanism, first on5–10 representative functions, then across the class; pointer producers remain joint work with U.
