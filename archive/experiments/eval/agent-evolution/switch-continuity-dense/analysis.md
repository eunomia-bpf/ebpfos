# PoC8: dense unselected progress during publication

Two real KVM replays investigate the [matched run's long native-restoration request](../../../../../experiments/eval/agent-evolution/matched/analysis.md). One selected PID1 controller on guest CPU0 performs cold linking,hot switching and restoration;one held unselected process on guest CPU1 executes ordinary `mprotect` read-only/read-write pairs on its own three-page data arena. Both use the inherited `clock_gettime(CLOCK_MONOTONIC)` helper. All 36 requests succeed and all 36 entry-byte checks match. No tracing observer is attached. This is a bounded switching measurement for the already-executing no-hook `mm/vma.c:is_mergeable_anon_vma`,not completion of the general composition acceptance PoCs.

**Synchronous caller latency**,including request transport,journal work,kernel patch/drain and guest/host scheduling:

| Operation | Requests | Median ns | Maximum ns |
|---|---:|---:|---:|
| cold-link | 12 | 1473038.0 | 1832482 |
| hot-switch | 12 | 1815411.0 | 2123898 |
| restore-native | 12 | 220518470.5 | 228694720 |

**Concurrent progress**,separate from API wall time:

| Interval | Windows | With a complete pair | Completed pairs | Largest clipped completion gap ns |
|---|---:|---:|---:|---:|
| native-baseline | 12 | 12 | 59907 | 234735 |
| sleep-control | 12 | 12 | 118072 | 170654 |
| pre-request | 36 | 36 | 179022 | 1119915 |
| post-request | 36 | 36 | 177811 | 268806 |
| cold-link | 12 | 12 | 685 | 211365 |
| hot-switch | 12 | 12 | 893 | 214175 |
| restore-native | 12 | 12 | 117478 | 380418 |

All12 restoration intervals contain completed worker pairs (117478 total,minimum6179 per request). Their largest clipped gap is0.380ms,versus native-baseline0.235ms. Thus the controller's full restoration wait is not a continuous stop of this worker in these executions. This does not identify the wait's kernel cause or show that affinity/concurrency repaired the earlier long tail;the experiment and scheduling conditions changed.

The [earlier sleeping worker](../switch-continuity/analysis.md) actually sampled at4ms and left most cold/hot intervals unresolved. Here the worker waits in userspace on the same monotonic clock until20µs from each pair's start and calls sched_yield every32 pairs. Actual median start-to-start cadence is20.051/20.051µs. This is a different,more active load profile,not a causal before/after kernel optimization. The requested period remains a target,not a worst-case bound.

Complete pairs now occur in12/12 cold-link and12/12 hot-switch intervals. Their largest clipped completion gaps are211.365/214.175µs. A larger1.120ms gap occurs in a pre-request window;it is retained without blaming publication. All intervals,including zeros,remain in the CSV. This measures progress of one held unselected process,not a whole-machine or worst-case pause bound. Completion gaps include the deliberate clock wait,yields,guest scheduling and shared-host noise;they are not pure patch pauses. Each maximum clips adjacent completion timestamps to the measured interval,including its first/last edges. [Every interval](intervals.csv),[worker distribution](worker-distributions.csv),[largest tails](worker-tails.csv). Adjacent native and pre/post windows plus a200ms controller sleep control retain baseline interruptions. Pins constrain guest CPUs,not host CPU placement or clock synchronization;no cross-process sub-microsecond attribution is claimed.

The child's policy remains original throughout:when the entry is linked it executes the real unchanged compiled path selected by its non-PID1 TGID;when restored it executes native. No claim that the child always executes native machine code is made. The final child data region merges to one VMA,all1,966,392 sentinel comparisons pass and unmapping succeeds. PID1's fresh arena after each switch has the expected1/3/1 VMAs for unchanged/proposed/native code and matching17/29/43 bytes. There are655,464 worker pairs,1,310,928 ordinary syscalls and308 passing checks. Samples at both CPU endpoints are1,with no dropped records. No work truncation or ignored syscall failure supplies success.

Three independent original/proposal pairs (six resident bodies) are loaded before timing in each boot and remain until worker completion and restoration. Each pair receives two cycles,in reversed original/proposal order. Real source-derived bodies,the checked TGID selector and field metadata are reused from the [agent loop](../../../../../experiments/eval/agent-evolution/analysis.md);normal verification/load logs and distinct JIT exports are retained. This run changes the experiment controller only;its shared sample capacity is524,288 rows and overflow is a failure,never silently dropped evidence. No new full-C compilation,current-compiler coverage,placeholder,verifier/JIT/kernel change,KOperation or budget change. Zero new whole-image names. The earlier matched ordinary-call cost and workload benefit stay in their own report;this continuation adds no usefulness or isolated per-call price claim.

Raw:`results/wk-switch-continuity-dense-20261017T085557Z/`;plan,exact source/tools/prepared inputs,host build receipt,actual QEMU command,serial,verifier/JIT,journal and full compressed pulse CSV. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget,inherited2048 versus upstream256 subprogram cap. No canonical IR/BTF/image copy. There is no separate all-native boot here;the matched experiment supplies the earlier native functional oracle,while these boots retain native-entry baseline windows. Reproduce:`../switch-continuity/report.py --raw results/wk-switch-continuity-dense-20261017T085557Z --out OUT`. Restore archived inputs into owned scratch then use`../switch-continuity/run.py --state STATE --label replay-0` and`replay-1`;`../switch-continuity/run.py --prepare --dense` rebuilds from retained frozen foundation archives. Coverage remains on the12-hour schedule.

[Five research questions](research-questions.csv) keeps these bounded switching observations alongside the separate ordinary-cost,usefulness and agent-decision evidence.

After analysis/CSV push,44 archived members were byte-compared before retiring`.build/wk-whole-kernel/wk-switch-continuity-dense-20261017T085557Z`:62 files/55087104 allocated bytes (not exclusive reclamation). These extracts reproduce after build deletion. [Retirement](retirement.csv).

[Older raw retirement](raw-retirement.csv) records removal of the completed matched raw run and obsolete original-agent payloads only after all corresponding analyses and CSVs matched origin/main. Their extracts remain;their raw commands now describe historical inputs. The original foundation retains only prepared-inputs.tar.gz,controller-source.tar.gz and controller-final-build.json.gz,which the replay preparer still consumes. The two newest sleeping/dense continuity raw runs and the active whole-image census remain.
