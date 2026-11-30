# Isolated-entry runtime data

These are the original tables for the cohort described in the [parent report](../analysis.md). The [reported parent setup](reported-parent.config.json) records the final guest image, four-vCPU/1-GiB geometry and manager/compiler identities. The final verdict and execution labels remain preflight04 and paired05; earlier ABI observations and supporting host controls retain their separate source scopes.

The replacements were isolated, one resident at a time. Configured no-op bodies and unexercised publications remain visible in the function records. These historical stage labels are not a joint kernel replacement or whole-image source-equivalence result. All values below are copied from the named original CSVs; this index adds no compilation, loading or guest execution.

## Original count rows

Scopes overlap and are kept separate. The labels retain their original meaning in [counts.csv](counts.csv).

| Scope | Original metric | Value |
|---|---|---:|
| all | `selected_own_admitted` | 232 |
| all | `entry_verified` | 20 |
| all | `published` | 19 |
| all | `running_in_place` | 14 |
| all | `both_versions_executed` | 14 |
| all | `differential_failed` | 0 |
| all | `unexercised` | 5 |
| all | `activation_refused` | 1 |
| scheduler | `selected_own_admitted` | 142 |
| scheduler | `entry_verified` | 4 |
| scheduler | `published` | 4 |
| scheduler | `running_in_place` | 4 |
| scheduler | `both_versions_executed` | 4 |
| scheduler | `differential_failed` | 0 |
| scheduler | `unexercised` | 0 |
| scheduler | `activation_refused` | 0 |
| busybox | `selected_own_admitted` | 100 |
| busybox | `entry_verified` | 18 |
| busybox | `published` | 18 |
| busybox | `running_in_place` | 14 |
| busybox | `both_versions_executed` | 14 |
| busybox | `differential_failed` | 0 |
| busybox | `unexercised` | 4 |
| busybox | `activation_refused` | 0 |

## Original whole-call comparisons

Only the source's wholly-version2 observation windows supply ordinary-call comparisons. These separate-run traces include scheduling, observation and BPF statistics overhead. Signed deltas are preserved as observations, without a causal speedup claim. [Every cost column](costs.csv) and [source call distributions](calls.csv) remain available.

| Function | Native median ns | Compiled median ns | Median delta ns |
|---|---:|---:|---:|
| `fault_in_kernel_space` | 100.0 | 180.0 | 80.0 |
| `copy_from_kernel_nofault_allowed` | 300.0 | 475.0 | 175.0 |
| `pid_child_should_wake` | 1251.0 | 1440.0 | 189.0 |
| `sigaction_compat_abi` | 391.0 | 340.0 | -51.0 |
| `__x64_sys_rseq` | 1641.0 | 2550.0 | 909.0 |
| `vruntime_eligible` | 420.0 | 800.0 | 380.0 |
| `arch_cpu_idle_exit` | 820.0 | 1310.0 | 490.0 |
| `__accumulate_pelt_segments` | 461.0 | 550.0 | 89.0 |
| `swake_up_one` | 8832.0 | 10311.0 | 1479.0 |
| `rcu_gp_slow` | 100.0 | 200.0 | 100.0 |
| `is_mergeable_anon_vma` | 1641.0 | 2100.0 | 459.0 |
| `__zone_watermark_ok` | 500.0 | 1010.0 | 510.0 |
| `inode_just_drop` | 415.0 | 380.0 | -35.0 |
| `pid_delete_dentry` | 930.0 | 1200.0 | 270.0 |

The original [distribution summary](cost-distribution.csv) is retained at its stored precision.

| Measure | Functions | p10 | Median | p90 | Minimum | Maximum |
|---|---:|---:|---:|---:|---:|---:|
| per-function median delta ns | 14 | -0.4999999999999929 | 229.5 | 789.3000000000004 | -51.0 | 1479.0 |

## Table inventory

Row counts describe stored rows, not independent executions or unique functions across tables. ABI counterexamples and rejected/unexercised stages remain in the originals.

| Original table | Data rows |
|---|---:|
| [calls.csv](calls.csv) | 40 |
| [cost-distribution.csv](cost-distribution.csv) | 1 |
| [costs.csv](costs.csv) | 14 |
| [counterexamples.csv](counterexamples.csv) | 3 |
| [counts.csv](counts.csv) | 24 |
| [first-stops.csv](first-stops.csv) | 14 |
| [functions.csv](functions.csv) | 232 |
| [host-abi-checks.csv](host-abi-checks.csv) | 41 |
| [operations.csv](operations.csv) | 275 |
| [packaging-controls.csv](packaging-controls.csv) | 3 |
| [protocols.csv](protocols.csv) | 287 |
