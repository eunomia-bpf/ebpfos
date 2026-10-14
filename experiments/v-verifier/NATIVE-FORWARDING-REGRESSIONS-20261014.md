# Checked native-pointer forwarding

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Conditional and first-embedded-member forwarding; U's shared contract rule, extended by V | 85 native-pointee failures; 23 changed objects | 0 | 4,096 same-task conditional results match separate native Linux; 32 host controls pass |
| Four outstanding V regressions, with all recorded direct callers | 4 bodies / 12 callers | 0 | Actual caller/root bodies linked; no entry execution |

[Key CSV](NATIVE-FORWARDING-REGRESSIONS-20261014.csv). First-member forwarding retains the enclosing source/BTF type. Conditional consumption requires an existing source non-null obligation. Every caller must satisfy the trusted-pointer contract; buffers and stack records acquire no trust.

**All four regressions remain unresolved.** `find_task_by_pid_ns`: native `xarray` rejection at 17 → buffer caller's typed-input rejection at 5. `mmap_action_prepare`, `find_mergeable_anon_vma`, `prep_new_page`: root-only loads stop at missing `simple_ioremap_prepare`, `reusable_anon_vma`, `init_stack`; bodies unmeasured. The `ma_state` pointer-bearing stack argument is unchanged. Three acquire input contracts. Seven actual callers stop at missing bindings; five fail compilation. Required support remains incomplete.

Raw: `results/v-native-forwarding-regressions-20261014/` contains compressed sources, commands and 170 group/14 caller KVM triplets. Baseline: 49 rejected/36 unchecked roots; candidate: 34/51. Fifteen failures move to caller checks; all authority pairs agree. The representative's verified globals admit; NULL/scalar callers reject load-only. The differential covers same-task permission/skipped calls, not a BusyBox closure.

Both arms: compiler base `4f5896143`, LLVM 18.1.3, WK's prepared source in place, image `2ffcf02c2e54`/checker `215e4ffe8`, unchanged limits. Only the forwarding plugin differs. Retired-input and caller-table setup failures are retained; recovery reuses completed work. WK acceptance remains pending.
