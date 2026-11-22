# Final-image real-application preparation, 2026-11-22

Question: which real workloads and whole-component experiments can run on the retained final 04-isolation image without rebuilding that image, its Native base, the kernel, or applications?

Setup: the sole persistent tree is `/workspaces/store/trees/edit-loop-native`. Final 04 uses kernel c6426300d8; restored 01 census job 1903 uses its own 7538567c23. At preparation time neither restored marker exists. No new guest has run. `plan.json` contains each exact command, dry-run log, individual queue submission, input dependencies and memory reference. Component preparation uses the existing shared producer, all source-matching roots/holders and an unroll-count-4 candidate; only these required component versions may compile. Their successful lowering, completeness and application effect remain unmeasured.

| Preparation evidence | Result |
| --- | --- |
| Individual command dry-runs | 31/31 return 0 |
| Requested retained application executables | 13/13 present |
| Reused LTP binaries | 214 |
| Reused kselftest archive paths | 125 |
| New guest or performance results | 0 |

The first kselftest preview failed with gzip SIGPIPE because cpio stopped at its trailer before gzip padding ended. The shared reader now drains the remaining bytes; the successful retry and original failure both remain under `results/`. The focused existing measurement test exercises listing and extraction with padded input. Independent light job 1929/trial1795320835407694934 passed 1 test in 2.62s on committed sources; earlier job 1928 passed 1 in 2.68s before the padding repair. Both are host checks. A dry-run validates command/payload preparation; it does not establish guest execution, component reachability or a performance gain.

The first three commands alternate Native/AOT runs of nginx/wrk, PostgreSQL/pgbench and Redis using the existing ten-pair settings. Per-arm host observations, guest program counters and before/after meminfo accompany the results. Counter samples only count positive registered programs that join unambiguously to definitions; static AOT/direct-call execution can be absent from these counters, so total executed-definition coverage remains unknown.

The next producers select all ext4 roots/holders, the virtio-net translation unit, and scheduler/timer roots/holders. Actual source inventories and native exceptions are recorded after 04 is restored. HTTP and Redis replication continue while complete prepared component packages are published and rolled back. Existing ext4 data is attached with snapshot writes; no persistent second image or base is created. Control/switch arms, two nginx compositions, and 0/1/16 scoped-rule arms use the same real applications. Small rule-cost versions reuse the retained M10 package rather than loading sixteen filesystem packages. Throughput and latency bins keep transition intervals; host-received phase labels are not exact atomic-switch timestamps.

Separate untimed switching runs use the existing hardware observer to record body/task witnesses, repeated publication/rollback, server process snapshots and application data/replication outcomes. These are bounded observations. They do not supply complete operation histories, prove all four guarantees, or establish deferred completion of every affected kernel operation. Scheduling/timer jobs retain both shared and process scope for cyclictest and the existing ROS2 controller payload; actual binding and behavior await execution.

Existing real case1 jobs NEW1910–1921 and ordinary case2 verifier verdicts 1905–1909 remain queued; their exact trial paths are referenced in the plan. Linux/LLVM/npm agent-build inputs are not staged: the retained root has GCC/make and Redis sources, but no corresponding three source payloads or git/node. Redis builds are not substituted for those tasks. Case4 retains operations-map35/EPERM on the frozen kernel. Case5 retains KOPS's missing reproducer/boundary and patched Native-source limits. No kernel patch, refusal or substitute case is introduced.

The retained-real-fix inventory command must run on 01 before its completion signal triggers 04 restoration. It inventories saved old/new loader inputs for the 103 pairs without recovering/recompiling sources. Those inputs are currently absent during the restore; normal verdict jobs require actual retained object maps and cannot yet be specified honestly. LTP/kselftest commands reuse the original compiled inputs, and run after the higher-priority application/case work.

Step 4 was completed separately in `../verifier/census-option-reliance-20261122/analysis.md`, `../usecases/component-composition/m10-1812-timing-reclamation/analysis.md`, and `../measure/final-image-footprint/analysis.md` (handoff d79d50a3c4). Successful A–F reliance and historical post-boot memory remain unavailable in those raw records. No old reader or guest was rerun here. The new workload meminfo snapshots will provide future post-boot observations.

Conclusion: commands and reusable observation paths are prepared for the restored sets. Submit each independent job when its real inputs exist, in plan priority order; no new application or whole-component success is claimed. Publish 01 column 4 from 1903, retain any real-fix inputs, then signal `minimal census done`; after 04 restoration, execute and report the actual outcomes.
