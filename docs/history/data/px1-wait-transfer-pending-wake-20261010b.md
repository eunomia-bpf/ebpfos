# Pending wake state during wait-queue replacement

Recorded from `results/px1-wait-transfer-pending-wake-20261010b/`. A native module built with GCC 13.3.0 runs in a four-vCPU KVM guest: Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GNU ld 2.42 and QEMU 8.2.2. The retained commands boot the existing image in place; this is native Linux evidence, with no eBPF compilation or verifier attempt.

A waiter is registered on the old queue, then parks on an unrelated completion in `TASK_UNINTERRUPTIBLE`. An early interruptible wake invokes its retained callback without waking that task: `woken_wake_function` first records `WQ_FLAG_WOKEN`, then the mode mismatch makes the actual wake return zero. Queue and entry transfer occurs under both queue locks with no concurrent waker or waiter transfer; callback, task reference and code stay resident.

The [case extract](px1-wait-transfer-pending-wake-20261010b.cases.csv) compares unchanged membership, a replacement entry initialized with clear flags, and a replacement carrying the old pending flag. After the controller releases the unrelated completion, the real `wait_woken` consumes a retained event immediately. Clearing the flag loses the notification and reaches the timeout; no-event controls also expire. A zero callback return does not imply that no pending event was recorded. Sentinel callback/task-state values in no-event cases mean that no callback ran.

The [terminal verdict](px1-wait-transfer-pending-wake-20261010b.verdict.csv) passes the designed comparisons, including deliberate event loss. Queue heads are empty after joins; a detached node need not be self-linked after native `list_del`. The [earlier failed attempt](px1-wait-transfer-pending-wake-20261010a.md) retained no completed comparison because its control asserted self-linking after removal. The owner [analysis](../../../experiments/proto/archive/runtime/wait-transfer-pending-wake/analysis.md) and [lesson](../../lessons/px1-wait-transfer-pending-wake.md) explain this state-retention finding; the [original extract](px1-wait-transfer-pending-wake-20261010b.001.csv) preserves build and guest observations.

Current assessment: callback and task retention alone does not preserve this recorded early notification. Migration timings include locking/publication, and wait timings exclude the prior completion handoff; they establish no general replacement latency. This does not test transfer during sleep, concurrent wakers, readiness predicates, arbitrary queue flags or code reclamation.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
