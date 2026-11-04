# Checked non-null/native-object contract composition

| Rule / WK group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Compose checked `arg:nonnull` with the matching native pointer-bearing record requirement | 69 | **0** | 4,096 BPF/native records match; three invalid callers reject |

[CSV](NATIVE-NONNULL-CONTRACTS-20261014.csv). The rule preserves non-null and adds checked object type/lifetime requirements; scalar buffers and other annotations retain their interfaces. **58 host controls pass**, with unchanged source instructions. No verifier, per-CPU lowering or KOperation change.

Raw: `results/v-native-nonnull-contracts-20261014/`. `final/` contains 138 paired KVM loads of all 69 terminal units from [WK 181433](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T181433Z-result/analysis.md), on its exact `fd75117ab8d1` image, four CPUs/4,096 MiB, unchanged budgets and field table. Both compilers use committed `af5131125`, differing only in this rule. **17 objects change; own/full admissions remain 0→0**. Every original body passes LLVM differential comparison. This terminal-unit scope omits WK's linked support: seven changed loads stop on unresolved support, not new P regressions. Eight need typed callers. Two reach later body failures: `generic_fillattr` rejects arithmetic on nullable `inode->i_sb`; `mm_release` rejects its zero-extent futex buffer. The other 52 objects remain identical. WK containing acceptance is pending.

`control/`, `negative/` and `differential/` retain a representative checked forwarder, not an original BusyBox body. It executes 4,096 calls, including 2,048 zero-request calls to original native `fill_mg_cmtime`; source buffer masks/counters match a separate native guest using that original callee's extracted, unchanged body. NULL, byte storage and wrong object callers reject load-only. The control grants no inode-field lifetime/nullability fact. Earlier failed builds, identical-object comparison and control/runner attempts remain compressed; `summary.json.gz` and `checks.tar.gz` retain identities and recipes.
