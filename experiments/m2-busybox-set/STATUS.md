# BusyBox kernel: completed WK measurement

**WK `162136`: own-body admitted 2,910/20,965; closure-complete 2,699/20,965.** All-eBPF boot/BusyBox untested.

| Metric | Previous `132432` | Completed `162136` | Prior-plugin replay `155611` |
| --- | ---: | ---: | ---: |
| Original IR measured / compiled | 20,965 / 13,932 | 20,965 / 13,964 | 20,965 / 13,932 |
| Own-body admitted / closure-complete | 2904 / 2696 | 2910 / 2699 | 2909 / 2695 |
| Frozen CORE measured / compiled / admitted / closed (of 1928) | 1926 / 779 / 73 / 59 | 1926 / 782 / 73 / 59 | 1926 / 779 / 73 / 59 |

Canonical LLVM 18.1.3 IR/BTF and stock Linux `2d3e88d9f`; image `b068d04e3e74`, BTF `2148e80a7b61`, unchanged limits. Inputs remain at `/workspaces/canonical/20261006-2d3e88d9f/`. Current auxiliary measured/compiled/admitted: 355/228/11. No canonical copies.

| Rule / comparison | Functions newly admitted | Differential test |
| --- | --- | --- |
| Completed current-source change versus `132432` | 6 gained, 0 lost; closures +3; multiple rules | [WK analysis/CSV](../../docs/history/wk-runs/wk-20261010T162136Z.md); load only; no per-rule attribution |
| Prior-plugin replay versus `132432` | 6 gained, 1 lost; net +5; closures −1 | [Separate WK cohort/CSV](../../docs/history/wk-runs/wk-20261010T155611Z-delta.md); no entry execution |
| Separate physical SRet measurement-entry repair | `rtc_ktime_to_tm` / `rtc_time64_to_tm` admitted/closed | [WK repair/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-driver-sret-storage.md); unchanged Linux instructions; parent rows untouched |

Completed admission gains: `acpi_is_pnp_device`, `build_open_how`, `copy_cpu_funcs`, `in_gate_area`, `set_sched_topology`, `topology_reset_possible_cpus_up`. Closure gains: `build_open_how`, `copy_cpu_funcs`, `topology_reset_possible_cpus_up`. All six lie outside frozen CORE. [Named changes CSV](STATUS-162136-changes.csv) retains compilation gains too.

[Audited WK delta/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-delta.md) retains the final 117.46-minute controller window, including report/audit/publication; the few-minute target remains unmet. Active [WK `181917` compilation/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-compiler-checkpoint.md) keeps original compilation unchanged; full admission/closure remain pending. [Selected stock feedback/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-early-ready-stock.md) gains `rtc_ktime_to_tm` and `inat_get_xop_attribute` admission/closure; entries are never executed. This subset stays outside completed totals and does not rerank CORE.

The parent RTC entry still stops before its named-body check; the separate repair is not added to these full-run totals. [V separate native/eBPF oracle/CSV](../v-verifier/INTEGER-SRET-ABI-20261010.md) preserves all open-how return bytes. Other owners' representative differential obligations remain; stock admission is not source equivalence or execution.

Main normalized barriers: dependency not compiled 9490; typed CPU/context storage assembly 3711; unresolved indirect target set 2168. [WK STATUS](../wk-whole-kernel/STATUS.md) retains cause/callee rankings; [counts CSV](STATUS-162136-counts.csv) preserves stages and input context.

[CORE](CORE.md) joins WK's saved original/auxiliary per-function rows to its frozen `132432` membership; no reranking. Current row closure flags are WK's full-graph result; missing/open bodies add no admission. [Frozen CORE verdict CSV](CORE-162136-verdicts.csv). Raw: `results/wk-20261010T162136Z/`. [Previous reports/history](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#core-and-status-before-completed-wk-162136-join).

[IDIOMS](IDIOMS.md) and [switching obligations](../../docs/idioms/component-switching.md) remain frozen; P10/VIEWS/model extensions deferred. M2 read saved records only, with no compiler, verifier or guest run.
