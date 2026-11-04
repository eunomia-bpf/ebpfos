# Consumed pipe bytes survive cancellation of queued work

**Question.** If a work invocation has consumed a prefix before sleeping,
which pipe effects survive cancellation of its queued successor?

**Setup.** One four-vCPU native KVM guest, 24 cases: cancel/flush,
1/7/64-byte chunks, 3/20 ms holds, two repeats. A private pipe contains
four chunks A/B/C/D. RCU starts work that reads A and sleeps. A real timer
queues the same work again. Shut down the timer and start the drain while
that first work sleeps; release its gate and inspect the pipe through EOF.

**Result.** All 24 cases pass. Both drains preserve the consumed A and
allow the entered body to consume B. Cancellation removes 12 successors,
leaving C/D readable; flushing runs 12 successors that consume C/D.
There are 72 native reads, 1,728 consumed bytes, 576 residual bytes,
24 checked EOFs and zero content or body-overlap errors.

**What it teaches.** Cancelling pending work cannot undo the running body's
already consumed prefix or abort its remaining source operations. A drain
must preserve actual progress and the source's permitted shutdown effects.
This native control keeps code resident and supplies no eBPF admission or
component-retirement proof.

**Evidence.** [Analysis](analysis.md), [35-record CSV](measurements.csv),
[extended cancellation-history lesson](../../../../../archive/lessons/px1-work-cancel-pipe-history.md).
Compressed raw is retained under
`results/px1-work-prefix-cancel-20261010a/` (interrupted host attempt) and
`results/px1-work-prefix-cancel-20261011b/` (successful KVM run and extraction
failure/repair). Their twelve gzip files total 1,624,399 bytes.

Run this prototype only, from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/work-prefix-cancel \
  --out results/px1-work-prefix-cancel-<unique-run>
```

Reproduce this saved extraction from the repository root:

```sh
python3 experiments/proto/archive/runtime/work-prefix-cancel/extract.py \
  --run results/px1-work-prefix-cancel-20261011b \
  --out experiments/proto/archive/runtime/work-prefix-cancel/measurements.csv
```

The extractor describes these saved attempts and four exact serial
insertions. Inspect new output before adapting it; publish each analysis
and small CSV before deleting its raw data.

**Next question.** Does permanently disabling this running work item reject
later timer submissions while preserving its already consumed pipe prefix?
