# Selecting the image after hashing made an unchanged failure look changed

## What happened

The [October 11 recovery analysis/CSV](../history/wk-runs/wk-20261011T114649Z-source-input-recovery.md)
records 16 failed setup attempts and one interrupted attempt after the sole
watcher switched to L1 `c6e040983`. Missing assembly objects caused the first
failure; subsequent attempts printed the same selected-image source key yet
restarted about every six seconds. No compiler checkpoint or KVM verdict resulted.
Raw `results/wk-20261011T114649Z/source-input-recovery/` retains the attempt
inventory and stopped process. A host regression fails against the prior
watcher and passes after repair; the 196-test WK suite passes.

## Root cause

The outer failure-wait key used the default image. `run_once` then selected
the requested L1 image, so the wait compared different images even when no
compiler input changed. Selecting the requested image before the first key
makes an unchanged failure wait for an actual input change.

## Options and trade-offs

Immediate retries waste builds, disk and publication work without repairing
the missing input. Selecting the real image first preserves the existing
compiler-change watcher and costs no extra build or verifier work. Host mocks
cover the failure boundary; they establish no new-image admission or speedup.

## Decision and rule location

[run.py](../../tools/eval/whole_image/run.py) selects the image before
hashing. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution evidence and
[Design P9](../../docs/design.md) owns input-addressed incremental reuse.

## Notice it early

Compare the image selection on both sides of a failed attempt, rather than
inferring a compiler change from the retry. Keep the missing input and retry
error distinct; restoring an input does not supply a verifier verdict.
