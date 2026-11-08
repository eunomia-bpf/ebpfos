# Retain accepted signals through failed replacement

This extends the existing original `recalc_sigpending_tsk` component. Three
realtime signals with distinct payloads are accepted before each of eight
replacement attempts. An incompatible actual target makes publication fail;
compiled C recovers the registration journal, retaining its epoch and binding.
BusyBox handlers finish before the successful whole-call switch. The three
queued payloads must remain pending and then arrive exactly once, in order.

Removal also exercises a real `BPF_LINK_DETACH` refusal: a program descriptor
is deliberately supplied in place of the cold journal's link descriptor.
The compiled inverse retains its cursor, excludes another publication, and
keeps executing the bound version while BusyBox finishes more work. Repairing
only that descriptor permits the inverse to finish. Signals accepted before
removal remain queued through refusal and completion; no source snapshot is
restored. Native Linux runs separately with read-only observations.

Restore the generated L1 archive retained by the
[preceding signal step](pending-link-analysis.md) into one RT build tree. The
[packager build recipe](random-README.md) supplies the context tool below.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-pending-effects --context-tool /tmp/rt-random-context-fixed \
  --kernel-build .build/RESTORED-L1/image \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_pending_effects.py \
  --run results/NEW-RUN \
  --regression results/rt-busybox-pending-link-20261015-01 \
  --out /tmp/NEW-TABLES
```

The existing compiled C runtime implements publication, recovery and inverse
retry. C++ supplies the workload, deliberate descriptor faults and observation;
Python orchestrates and reports. This adds execution evidence for retained
source effects, without adding a component or a source callback/timer/work
registration ledger. Layouts, live aliases, all-user migration and physical
retirement remain open. Instrumented switch timings include diagnostic holds
and grace periods; they establish no zero ordinary-call overhead.

[Analysis and CSVs](pending-effects-analysis.md).
