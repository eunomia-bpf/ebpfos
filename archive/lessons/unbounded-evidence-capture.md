# A faster workload overwhelmed its complete-history capture

A fixed-duration workload with per-operation logging generates evidence at machine speed. If its capture fails or drops events, continued execution cannot supply the missing complete history.

## What happened

The [2026-07-31 preflight07 report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight07-bounded-history-repair.md) records 2,241,443 lines and 457 MiB in five seconds after moving work from 9p to local ext4. Ftrace retained 94,519 of 137,000 entries; a partial JSON record followed by cleanup and 426 failures invalidated the history. The repair used an exact bounded history, stopped on write failure and ran separate aggregate sanitizer stress. [Preflight08](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight08-selection-coverage-failure.md) reduced histories to 312 KiB and retained all trace entries but exposed a different coverage failure. Raw preflight07/08 roots under `results/experiments/namei-ext-target-lifetime-preflight/`.

## Root cause

The logging protocol’s volume grew with workload speed, while the disk and trace ring stayed finite; failed writes did not stop the old cell.

## Options and trade-offs

Bigger buffers postpone loss at memory/disk cost. Bounded full histories retain exactly-once and ordering checks, while separate aggregate stress keeps breadth at lower capture cost. Silently sampling or continuing after loss changes the evidence claim. Compress raw outputs after capture; do not copy canonical inputs. This is measurement effort, not an admission change or compiler speed result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

Estimate records per second before a long run and check retained versus written events. Exercise output failure; require the cell to stop without inventing completion.
