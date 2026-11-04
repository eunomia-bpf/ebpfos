# PoC8 continuation: caller latency versus unselected progress

Two real KVM replays investigate the [matched run's long native-restoration request](../../../../../experiments/eval/agent-evolution/matched/analysis.md). One selected PID1 controller on guest CPU0 performs cold linking,hot switching and restoration;one held unselected process on guest CPU1 executes ordinary `mprotect` read-only/read-write pairs on its own three-page data arena. Both use the inherited `clock_gettime(CLOCK_MONOTONIC)` helper. All 36 requests succeed and all 36 entry-byte checks match. No tracing observer is attached. This is a bounded switching measurement for the already-executing no-hook `mm/vma.c:is_mergeable_anon_vma`,not completion of the general composition acceptance PoCs.

**Synchronous caller latency**,including request transport,journal work,kernel patch/drain and guest/host scheduling:

| Operation | Requests | Median ns | Maximum ns |
|---|---:|---:|---:|
| cold-link | 12 | 1412667.5 | 1941613 |
| hot-switch | 12 | 1738355.0 | 2218333 |
| restore-native | 12 | 31317954.5 | 124379640 |

**Concurrent progress**,separate from API wall time:

| Interval | Windows | With a complete pair | Completed pairs | Largest clipped completion gap ns |
|---|---:|---:|---:|---:|
| native-baseline | 12 | 12 | 309 | 4231773 |
| sleep-control | 12 | 12 | 605 | 4462798 |
| pre-request | 36 | 36 | 926 | 4355575 |
| post-request | 36 | 36 | 919 | 4452367 |
| cold-link | 12 | 2 | 2 | 1941613 |
| hot-switch | 12 | 3 | 3 | 2218333 |
| restore-native | 12 | 12 | 134 | 4146480 |

All12 restoration intervals contain completed worker pairs (134 total,minimum7 per request). Their largest clipped gap is4.146ms,versus native-baseline4.232ms. Thus the controller's full restoration wait is not a continuous stop of this worker in these executions. This does not identify the wait's kernel cause or show that affinity/concurrency repaired the earlier long tail;the experiment and scheduling conditions changed.

The worker requests a200µs sleep after each pair,but actual median start-to-start cadence is4.000/4.000ms. A requested sleep is not a sampling-resolution guarantee. These samples cannot resolve most1–2ms cold/hot windows:zeros remain explicitly unmeasured continuity,not evidence of a stop. Completion gaps include deliberate sleeps,guest scheduling and shared-host noise;they are not pure patch pauses. Each maximum clips adjacent completion timestamps to the measured interval,including its first/last edges. This sampled process does not establish a machine-wide or worst-case stall bound. [Every interval](intervals.csv),[worker distribution](worker-distributions.csv),[largest tails](worker-tails.csv). Adjacent native and pre/post windows plus a200ms controller sleep control retain baseline interruptions. Pins constrain guest CPUs,not host CPU placement or clock synchronization;no cross-process sub-microsecond attribution is claimed.

The child's policy remains original throughout:when the entry is linked it executes the real unchanged compiled path selected by its non-PID1 TGID;when restored it executes native. No claim that the child always executes native machine code is made. The final child data region merges to one VMA,all8,781 sentinel comparisons pass and unmapping succeeds. PID1's fresh arena after each switch has the expected1/3/1 VMAs for unchanged/proposed/native code and matching17/29/43 bytes. There are2,927 worker pairs,5,854 ordinary syscalls and308 passing checks. Samples at both CPU endpoints are1,with no dropped records. No work truncation or ignored syscall failure supplies success.

Three independent original/proposal pairs (six resident bodies) are loaded before timing in each boot and remain until worker completion and restoration. Each pair receives two cycles,in reversed original/proposal order. Real source-derived bodies,the checked TGID selector and field metadata are reused from the [agent loop](../../../../../experiments/eval/agent-evolution/analysis.md);normal verification/load logs and distinct JIT exports are retained. This run changes the experiment controller only. No new full-C compilation,current-compiler coverage,placeholder,verifier/JIT/kernel change,KOperation or budget change. Zero new whole-image names. The earlier matched ordinary-call cost and workload benefit stay in their own report;this continuation adds no usefulness or isolated per-call price claim.

Raw:`results/wk-switch-continuity-20261017T084920Z/`;plan,exact source/tools/prepared inputs,host build receipt,actual QEMU command,serial,verifier/JIT,journal and full compressed pulse CSV. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget,inherited2048 versus upstream256 subprogram cap. No canonical IR/BTF/image copy. There is no separate all-native boot here;the matched experiment supplies the earlier native functional oracle,while these boots retain native-entry baseline windows. Reproduce:`report.py --raw results/wk-switch-continuity-20261017T084920Z --out OUT`. Restore archived inputs into owned scratch then use`run.py --state STATE --label replay-0` and`replay-1`;`run.py --prepare` rebuilds from retained frozen foundation archives. Coverage remains on the12-hour schedule.

After analysis/CSV push,44 archived members were byte-compared before retiring`.build/wk-whole-kernel/wk-switch-continuity-20261017T084920Z`:62 files/45043712 allocated bytes (not exclusive reclamation). These extracts reproduce after build deletion. [Retirement](retirement.csv).

[Older raw retirement](raw-retirement.csv) records three completed order/pressure/call-span raw directories removed only after every corresponding analysis and CSV matched origin/main. Their committed extracts remain;their raw replay commands now describe historical inputs. The two newest matched/continuity runs and the frozen original agent input foundation remain,as does the active whole-image census.
