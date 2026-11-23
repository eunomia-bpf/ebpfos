# ROS2 process-scope control on the final image

Question: can real ROS2 processes use their prepared scheduling/timer version beside general workloads, and what state and timing are actually observed?

Setup: job 2077 prepares the scheduling/timer roots directly, with 741 components, 1,026 entries/740 objects in each baseline/candidate and one producer failure each. The candidate is image source with unroll four, a scope/code-generation control, not a new scheduling algorithm. Frozen c6426300d8 Native/AOT, unchanged configured guests, simulated ROS2 hardware/controller, PostgreSQL and stress-ng. Job 2153 collects ten alternating process-scope pairs; host reader 2180 and detailed reader 2207 use those retained arms. No frozen kernel, image, Native, compiler, JIT, verifier or application build runs.

| Observation | Native | AOT |
|---|---:|---:|
| Collected arms | 10 | 10 |
| Spawner/controllers/command/position/peer-worker status zero | 10 | 10 |
| Returned position [1.0], the requested target | 10 | 9 |
| Returned position [0.0] | 0 | 1 |
| Controller-manager wrapper status 1 | 10 | 10 |
| Entry publication/restoration in each arm | 514 / 514 | 514 / 514 |
| Actual trusted/verified programs loaded in each arm | 681 / 0 | 681 / 0 |

Every receipt returns -1 with 848 pipeline findings despite publication_error/restoration_error zero. Metadata's function_counts.verified=907 is not the actual execution tier. This is a partial publication with explicit load failures, not a complete scheduling/timer replacement. The manager wrapper's status includes the loader outcome; it is not independently attributed to the ROS2 child. Its status makes completed_status_pairs zero. All positions and statuses remain in ros2-pairs.csv; the one zero position does not establish full functional equality or identify a kernel cause.

Median paired AOT/Native ratio of maximum logged overrun is 1.661782; median reported state-delivery-gap ratio 1.15625, PostgreSQL throughput cost 1.109023. These logged maxima are not a complete control-loop latency distribution. Host load maxima span 3.98–34.20; host.csv and 40 memory snapshots retain every arm and expose contention. No causal real-time gain is inferred.

Separate untimed hardware jobs 2196/2197 hit the selected __schedule body: Native dds.shm.21413 PID1043/TGID1035 and AOT ros2_control_no PID1605/TGID1587. Both observation windows complete with no observer error. Both jobs still return failure because the wrapper exits one. Their timings stay separate. The Native witness is a DDS thread, not a claim that the dedicated control-loop thread was observed.

Shared-mode job 2152 reaches global publication/loading and then console inactivity before ROS2 startup; it provides no shared-arm application metrics. Retained diagnostic 2232 locates one CPU in entry_call_scan_range and three idle; this identifies the quiet scan phase, not a proven deadlock or its lock owner. The existing common-workload cgroup comparator leaves the publisher outside that configuration. The 848 findings are now traced to 52 EPERM and seven ENOENT object loads; the corrected command uses the proven per-image map_create holders and retained packaging repairs. [Diagnosis and prepared serial pairs](../../../measure/restore-wait-20261123/case3/analysis.md) preserve the old results. Clean shared-versus-scoped timing remains open until those commands execute. No kernel configuration or application period is changed to obtain a better result.

Conclusion: process-selected partial versions are exercised by real ROS2-related tasks and return the target state in 19/20 collected arms. Full functional equivalence, a distinct real-time implementation and the shared-scope comparison remain unestablished.
