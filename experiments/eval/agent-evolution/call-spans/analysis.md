# Real-entry call spans for one original predicate and its router

**One predicate, 260,000 accepted call spans, 8,448 retained reservoir samples.** Native and compiled code execute ordinary `mprotect` calls at `mm/vma.c:is_mergeable_anon_vma`. Three compiled copies per form stay resident: the unmodified plain compiled body and the existing TGID router's original-code branch. The router compares against4294967295 while the held caller is PID1; the real proposed body remains present but is never selected. There is no placeholder body or claim about its changed behavior. All windows retain the original one-VMA behavior and17/29/43 bytes.

Observed retained-reservoir distributions (ns):

| Form | State | Accepted calls | Retained | p50 | p95 | p99 |
|---|---:|---:|---:|---:|---:|---:|
| native | 13 | 70000 | 2304 | 30.0 | 30 | 40 |
| native | 15 | 70000 | 2304 | 30.0 | 30 | 40 |
| plain-compiled | 13 | 30000 | 960 | 40.0 | 60 | 70 |
| plain-compiled | 15 | 30000 | 960 | 30.0 | 40 | 40 |
| routed-original | 13 | 30000 | 960 | 40.0 | 50 | 50 |
| routed-original | 15 | 30000 | 960 | 30.0 | 40 | 50 |

State encoding is anon relation×4 + merge_next×2 + returned_true; relation3 is shared non-NULL anon_vma. Input fields are read before the entry timestamp, warming the measured data. Spans include tracing return/entry, checked body/callee work and timer resolution. These are **not isolated binding or TGID-selector prices**; equal rounded medians do not establish zero overhead. The table describes unweighted retained reservoirs across CPU/window strata, not exact call-population quantiles. [Each stratum](strata.csv), [distributions](distributions.csv), [all exclusions](exclusions.csv), [recursion misses](observer-misses.csv). Raw compressed per-call samples remain available;64 samples per input-state/CPU/window cannot establish a precise p99 or confidence interval.

The two primary KVM boots use the same final controller: one without probes, one with removable probes. They pass all 377 checks across130 windows/260,000 protection pairs/780,000 sentinel comparisons and24 entry-byte checks. Six real bodies load and link in each boot, with native restoration and binding release between forms. Native windows interleave both form orders; all six compiled bodies stay loaded until teardown to retain copy variation. [Whole-pair disturbance controls](workload-costs.csv) retain separate guest/placement/workload effects and cannot be subtracted from individual call spans. No new whole-image name or general per-process capability is credited.

Earlier diagnostics are retained in [attempts](attempts.csv). The initial observer build used tools UAPI before native kernel UAPI, pulled libc's unavailable stubs-32.h and failed; guest staging then stopped on the missing object before KVM launched. Correct header ordering builds the same observer. An initial unobserved KVM passes. The first observed KVM admits all six body/probe pairs but refuses all six direct-entry switches at-EINVAL while the native fentry observer remains attached;no compiled timings are credited there. Detaching the native observer before publication and reattaching after native restoration makes all six switches succeed, without changing kernel, verifier, compiled objects or permissions. The failed controller/tools and raw receipts remain alongside the corrected ones.

Primary exclusions: entry_lost0, unpaired0, migrated0, switched0; observer recursion misses0. Interrupted/migrated spans are excluded, so this is not full interrupted-call tail latency. No source rewrite, verifier/JIT/kernel change, budget increase or new KOperation is used.

Raw:`results/wk-call-spans-20261017T082506Z/`; actual command/serial/output exports, compiled/probe load logs, JIT exports and entry journals, failed build/staging and switch diagnostics, frozen source and prepared tools/derived inputs. Reproduce extracts with `report.py --raw results/wk-call-spans-20261017T082506Z --out OUT`;restore prepared inputs into owned scratch and use `run.py --state STATE --label NEW_LABEL` with or without`--observed`. Borrowed9fee8d4a292c image, Linux7.1.8#6, four CPUs/2GiB, actual before/after TSC; million-instruction budget and inherited2048-versus-upstream256 subprogram cap unchanged. No canonical IR/BTF/image copy. Coverage refreshes remain twice daily;the whole-image census continues separately.

After analysis/CSVs were pushed, 85 archived members were byte-compared before retiring `.build/wk-whole-kernel/wk-call-spans-20261017T082506Z`: 98 files/82542592 allocated file bytes. [Retirement](retirement.csv). Extracts reproduce after deletion;allocated file bytes are not exclusive physical reclamation.
