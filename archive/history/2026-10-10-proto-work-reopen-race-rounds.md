# Work reopening prototype — retained report

Commands retain their original repository working-directory context.


## Original README

# Reopening a callback after the last empty check

**Question.** Can a retained request become stranded when it arrives between
the switch's final empty-queue check and reopening its work item?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. One disabled Linux
work item serves a locked request FIFO. An ordered-queue blocker delays its
execution, and a producer submits 64 distinct IDs and payloads at a point
selected by completions. Rebind an idle old callback to a new native body;
both use the same consumer. Compare these reopening sequences:

- Check the FIFO empty, let the producer append and attempt scheduling while
  disabled, then enable and schedule only if the saved check was nonempty.
- Enable first, check empty, then release the producer before acting on the
  saved check. Repeat four times.
- Under the producer's FIFO lock, enable, check and schedule if nonempty.
  Place arrivals before that critical section four times and after it four
  times. No completion wait occurs under the spinlock.

Join the producer, release the blocker and flush. Inspect every delivery,
payload, pending request and work-item busy state.

**Result.** All 13 cases produced their expected result, and the module
unloaded without warnings.

| Sequence and arrival | Producer enqueues accepted | Runtime enqueues | Delivered | Stranded |
|---|---:|---:|---:|---:|
| Check then enable, in the gap | 0 | 0 | 0 | 64 |
| Enable then check, after check | 1 | 0 | 64 each | 0 |
| Shared lock, before reopening | 0 | 1 | 64 each | 0 |
| Shared lock, after reopening | 1 | 0 | 64 each | 0 |

The negative case had an enabled, idle work item and 64 retained requests
after flushing, with no remaining producer to schedule them. All 768 positive
requests were delivered exactly once with correct payloads. Each successful
case ran one new callback and no old callbacks.

Release and drain took 58.05–100.20 microseconds in successful cases, including
scheduling. The shared-lock reopening critical section took 0.17–1.71
microseconds. Raw `reopen_ns` measures different fragments in the other
policies: enable plus the scheduling decision in the negative, and only the
post-arrival decision in the enable-first control. Those fragments are not
comparable costs. Timings include clock overhead and establish no bound.

**What it teaches.** Preserving requests is insufficient when the decision
to resume uses a stale empty check. A request must either be visible to the
reopening decision or arrive after producers can schedule the new callback.
Enabling first avoids this forced gap; the shared lock also makes the
before/after relationship explicit. This is about the switch's scheduling
sequence, rather than Linux dropping a successfully queued work item.

This native diagnostic covers controlled interleavings with a known FIFO.
The callback blocker remains held until producers finish; this is not a
random concurrency stress test or a proof for arbitrary producers, interrupts,
running callbacks, layout changes or teardown. Both code bodies remain mapped,
and no eBPF admission is claimed. Cleanup discards the negative case's stranded
requests, clears both callback containers and the entry, and destroys the queue.

**Raw.** `results/px1-work-reopen-20261010a/`: `console.log.gz`,
`build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
`analysis.json`. The existing image was read in place and temporary module
and initramfs files were removed.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/work-reopen-race \
  --out results/px1-work-reopen-new
```

Follow-up question: when the registered entry is a wait-queue callback,
can removal and rebinding preserve a wakeup that races with replacing the
entry, including waiters already asleep?
