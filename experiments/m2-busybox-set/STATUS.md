# BusyBox kernel: completed WK measurement

**L1 WK `222602`: 2,958/20,965 own-body admitted; 2,737/20,965 closure-complete.** All-eBPF boot/BusyBox untested; test entries never executed.

| Metric | Historical stock `162136` | L1 previous `201109` | L1 completed `222602` |
| --- | ---: | ---: | ---: |
| Original IR measured / compiled | 20,965 / 13,964 | 20,965 / 14,227 | 20,965 / 14,198 |
| Own-body admitted / closure-complete | 2910 / 2699 | 2947 / 2728 | 2958 / 2737 |
| Frozen CORE measured / compiled / admitted / closed | 1926 / 782 / 73 / 59 | 1926 / 796 / 73 / 59 | 1926 / 795 / 73 / 59 |

LLVM 18.1.3 canonical native IR `d391012a6ba4`; source BTF `2148e80a7b61`. The two L1 arms share descriptor BTF `e13e42b7c001` and KVM image `2c01257669ea`, built from generic typed-store kernel `094d11884` with canonical configuration and unchanged limits. Historical stock `162136` uses Linux `2d3e88d9f`, BTF `2148e80a7b61`, image `b068d04e3e74`; it is a separate compiler/image cohort. This run records no matching stock baseline, so these totals do not isolate the verifier extension. [Build evidence/CSV](../../archive/history/wk-runs/wk-typed-store-image-094d11884.md).

| Rule / comparison | Functions newly admitted | Differential test |
| --- | --- | --- |
| Combined compiler changes on the same L1 image, versus `201109` | 11 gained, 0 lost; closures +9; compilation loses 29 | [WK analysis/CSV](../../archive/history/wk-runs/wk-20261010T222602Z.md); named loads only; no per-rule attribution or entry execution |
| M2 frozen CORE verdict join | 0; CORE remains 73 admitted / 59 closed | Saved original/auxiliary rows and summary agreement; no new execution |

Admission gains: `acpi_ps_get_opcode_name`, `cache_ap_offline`, `cpuidle_governor_latency_req`, `get_idle_time`, `ntp_adjtimex`, `ntp_clear`, `regs_query_register_offset`, `set_cpu_online`, `set_cpu_possible`, `sysctl_is_alias`, `test_taint`. All lie outside frozen CORE; the register-offset and alias-query gains are not newly closed. [Named changes CSV](STATUS-222602-changes.csv) retains every compilation loss, including the CORE member. No source-equivalence or Linux execution follows from these loads.

Current auxiliary measured/compiled/admitted: 365/234/13. Main normalized barriers: dependency not compiled 9607; typed CPU/context assembly 3705; unresolved indirect targets 2204. [WK STATUS](../wk-whole-kernel/STATUS.md) retains current cause/callee rankings. [Counts CSV](STATUS-222602-counts.csv) retains input and stage scope.

WK's [completed clock/CSV](../../archive/history/wk-runs/wk-l1-delta-20261011T003008Z.md) records 103.63 minutes including report/audit/publication. Three compiler artifacts changed; this is not a single-rule timing, and the few-minute target remains unmet. [CORE](CORE.md) joins frozen `132432` membership to current per-function rows and full-graph closure flags without reranking. [Frozen CORE verdicts](CORE-222602-verdicts.csv). Raw: `results/wk-20261010T222602Z/`.

[Prior STATUS/CORE](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#core-and-status-before-completed-wk-222602-join) preserve historical stock, prior-plugin and selected-stock scope. [IDIOMS](IDIOMS.md) and [switching obligations](../../docs/idioms/component-switching.md) stay frozen. M2 read saved records only; no compiler, verifier, guest or canonical copy.
