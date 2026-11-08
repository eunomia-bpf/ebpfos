# Checked arrivals in the whole-image union

The [named intake](functions.csv) raises the checked union **3,462→3,474**, with **264→268 witnessed entries**, relative to WK publication `cfd88b1f2`. [Counts](counts.csv), [new witnesses](new-witnesses.csv). Raw join snapshot: `results/wk-open-image-20261018T152115Z/linked-arrivals-20261018T184830Z.json.gz`. This is a union of scoped runs with their own images and compiler recipes, not 3,474 jointly resident functions.

[RT's instruction-context run](../../../../experiments/rt-live/instruction-context-20261018-01-analysis.md) contributes seven new links and no new witnesses. Its 44→0→44→0 switch/readback remains scoped to that KVM pair. One new function, flush_tlb_one_user, belongs to the canonical BusyBox trace; BusyBox links rise 168→169. Scheduler and VFS counts stay unchanged.

[U's complete-word run](../../../archive/experiments/u-imports/typed-words-20261018/analysis.md) contributes five new links: cache_ap_offline, cpuhp_kick_ap, notify_cpu_starting, set_cpu_online and set_cpu_possible. The first four have ten actual compiled entries in total; set_cpu_possible has no sampled hit. The shared service checks 15→0→15→0 switching and native-equal workload windows. This is execution evidence for four names, not an individual state/return differential or a per-call cost.

This join starts zero compiler or KVM calls and changes no admission receipt. The sole whole-image epoch continues with its frozen compiler and P9 caches. U's landed compiler rule is available for the next scheduled epoch; its scoped gains are not attributed to the older frozen census. WK's seven additional source-gain entry offers are separate: all seven retain preparation refusals, with zero new links.
