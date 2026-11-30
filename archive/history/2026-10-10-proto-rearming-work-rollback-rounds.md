# Self-rearming rollback — retained report

Archived on 2026-10-10. The [current report](../../experiments/proto/archive/runtime/rearming-work-rollback/analysis.md) remains one page. Original technical content below is preserved verbatim; commands retain repository working-directory context.

## Original README

# Rollback must restore pending callback progress

**Question.** If layout migration fails after disabling a self-rearming work
item, can the old callback chain resume without losing or duplicating work?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. One work item on
a private ordered Linux queue performs 64 logical steps. Its old private
state is `{next,count,flags}`; the candidate layout is `{flags,next,count}`,
both 24 bytes. Each step records an effect in a separate audit array,
increments `next` and `count`, and queues its successor. The audit array is
outside the state being migrated or restored.

Save an early snapshot, hold the first callback before its effect, and call
`disable_work_sync` from a separate task. Observe that task blocked, hold the
callback another 5 ms, then release it. The body records step zero and its
tail enqueue is rejected. Stage migration in separate storage and inject
`-EIO` after one, two or three field writes, always before publication.
Verify the partial candidate and all post-drain old bytes, discard the
candidate, and compare these abort policies:

- Restore the early snapshot, enable the work item and resume it once.
- Keep the post-drain state and enable the item, but omit resumption.
- Keep the post-drain state, enable the item and resume it once; repeat
  each field failure position three times.

**Result.** All 11 cases produced their expected result and the module
unloaded without kernel warnings. Every abort retained the old entry binding.

| Abort policy | Final count | Recorded effects | Duplicated steps | Missing steps |
|---|---:|---:|---:|---:|
| Restore early snapshot | 64 | 65 | 1 | 0 |
| Omit resumption | 1 | 1 | 0 | 63 |
| Keep current state and resume, nine cases | 64 each | 64 each | 0 | 0 |

The snapshot control replayed step zero. Its final counter alone looked
correct. The omitted-resumption control retained every post-drain byte and
the binding, but had an idle queue with no producer to finish the chain.
All nine successful rollbacks retained every post-drain byte before resuming,
preserved flags, and completed each step exactly once.

In those nine cases, disable and drain took 5.09–5.34 ms, including the
deliberate 5 ms hold. Migration, candidate validation, discard and abort-state
inspection took 0.45–2.86 microseconds. Enabling and completing the remaining
63 callbacks took 57.82–166.60 microseconds. These are descriptive timings
from one KVM run, including checks and scheduling, without a latency bound.
Every case ended disabled and drained with entry and callback pointers
cleared, candidate storage freed and its work queue destroyed.

**What it teaches.** Rollback preserves completed ordinary work while undoing
the update. Preserving bytes and a binding is insufficient if quiescence
suppressed the component's next enqueue: abort must also restore its pending
progress. An early checkpoint can duplicate externally recorded effects even
when the final state counter matches. This known, single chain needs one
resumption from its retained `next`, rather than replaying the completed step.

This native diagnostic uses manual migration and a separate in-memory effect
record. No candidate code is published or executed. It does not generate BTF
migration, discover arbitrary registrations, handle new arrivals or multiple
producers, recover arbitrary I/O, migrate embedded workqueue state, unload
individual code versions, prove a switching protocol or establish eBPF
admission. The old code remains mapped until the module unloads.

**Raw.** `results/px1-rearming-rollback-20261010a/`: `console.log.gz`,
`build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
`analysis.json`. The existing kernel image was read in place; temporary
module and initramfs files were removed.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/rearming-work-rollback \
  --out results/px1-rearming-rollback-new
```

Follow-up question: how should an effect ledger distinguish a callback's
suppressed self-requeue from distinct requests arriving while its work item
is disabled, given that Linux workqueue enqueues can coalesce?
