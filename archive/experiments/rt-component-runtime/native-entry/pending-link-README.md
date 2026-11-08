# Switch the original pending-signal writer

Compile original `recalc_sigpending_tsk`, selected from WK's completed
BusyBox open-boundary table, into a ninth independently loaded group. Its
only source write is the existing locked byte OR at
`task_struct.thread_info.flags`, offset 0, width 1. The L1 context filter
allows that existing operation in a non-sleepable replacement entry; its
ordinary destination, scalar and function-field checks still apply.
Ordinary tracing observers remain excluded. No new KOperation is introduced.

The compiled C runtime prepares both versions, binds the actual Linux entry,
and updates it through its existing publication journal. Eight gated child
calls remain in the old version until the controller observes publication in
progress and explicitly releases them. Signal queues, deliveries and BusyBox
handler output are compared with native Linux in a separate KVM guest. The
other eight component journals must stay unchanged during each new switch.
Removal reverses the entry registration and checks both retired counters stop.
Completed signal state is retained.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-pending-link --context-tool /tmp/rt-random-context-fixed \
  --kernel-build .build/NEW-L1/image-final \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
```

The old [preparation/refusal diagnostic](pending-README.md) stays available
against its original L1 image. These diagnostics instrument ordinary calls;
their timings do not establish zero ordinary-call overhead. Source layouts
are unchanged. All-user layout migration, rollback and physical retirement
remain separate obligations.

[Analysis and CSVs](pending-link-analysis.md) retain actual verdicts, timings
and the recovered L1 build. Report extraction accepts `--authority-baseline`
for a freshly compiled comparison on the same image; attachment numbers are
read with `entry_types.cpp`, because BTF IDs change when Linux is relinked.
