Frozen generated scheduler replay, 2026-09-08

Actual v32 runtime to v72b image:12 explicit fields across4 CPUs, source/compiler layout identity unchanged. Rebound rq current/idle pointers to relocated init_task and task sched_class to relocated idle_sched_class. This is frozen image construction, not live migration, dynamic pointer authority, or BusyBox execution.110 focused request/provenance tests pass. Full request generation remains PASS1466 components/138175 instructions/7062 compiler calls.

The real v72b upstream compiler run failed at108464 after current_task reload became scalar (412 processed instructions), raw results retained separately in results/upstream-jit-busybox-compiler-20260908-v72b/. No compiler artifact or successor BusyBox execution was produced.
