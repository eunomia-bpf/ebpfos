# Coverage with a complete-source memory replacement

Six successful KVM guests use the frozen272-entry set, replacing only its
memory predicate with bodies obtained from complete original/modified
mm/vma.c. Separate counted guests observe47 compiled entries during
stable record batches: 27 scheduler entries and45 members of the
canonical1,012-name BusyBox trace. The native batch window observes51.
[Entries](source-entries.csv), [modules](source-modules.csv), [calls](source-calls.csv).

The memory predicate records98,304 calls to each compiled version across the
first six batches. After native rollback, both compiled memory counters stay
unchanged during the last16,384-transaction batch. Those counters do not by
themselves measure the restored native calls. All816 observer attachments
succeed with zero recursion misses. Windows include control/background guest
work; these are not per-task call stacks. Installed bodies include earlier
forwarding and instrumentation implementations.

The50 source definitions in each new translation unit are a compilation
inventory, not50 admitted or installed functions. Prior88-entry full-workload
coverage has a different scope. Full-subsystem execution remains open.
Raw: `results/ev-eval-20261016-16/`. The borrowed Linux7.1.8 #6 image, four vCPUs/2GiB and actual TSC readbacks are retained. This is partial native Linux with the inherited2,048-subprogram cap, versus upstream256, and unchanged million-instruction limit.
