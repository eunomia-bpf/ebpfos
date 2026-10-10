# Concurrent builds changed the artifacts a round was using

Shared compiler and kernel output directories are mutable. Two builds can collide on generated files, or a long-running experiment can consume an artifact rebuilt by another lane, even when repository source changes are coordinated correctly.

## What happened

The [2026-10-03 canonical notes](../history/m2-busybox-set-canonical-round-notes.md) report a shared libbpf build collision in the `2c5f6c7c` round. Resume overwrote its failed build log; the pinned round eventually completed and two lock-test builds succeeded. The [differential record](../history/toolchain-before-end-state/difftest/STATUS.md) reports kernel/modules rebuilt together to avoid the shared build changing between image and module creation; [the failed package control](../history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/package-admission-summary.md) retains incompatible dummy/veth vermagic and no live execution. On 2026-10-06 [e7a2882a](https://github.com/eunomia-bpf/ebpfos/commit/e7a2882a) invalidated stale native pass builds, while [2e5cde56](https://github.com/eunomia-bpf/ebpfos/commit/2e5cde56) removed global whole-IR serialization. Raw: `results/m2-canonical-new-pq-20261003/build-lock-{1,2}.log`, `results/m3-v3-live-net-20261002/dummy/guest.log`.

## Root cause

Inference: Git/source identity did not lock the generated outputs actually being consumed. A resumed runner also treated its earlier failure log as a replaceable output, losing that diagnostic.

## Options and trade-offs

Output-local build locking protects the observed collision without serializing every independent lane. Freezing small compiler inputs and reusing a completed matching image avoids drift, but does not justify duplicating canonical IR/BTF/images on the shared disk. Global queues or arbitrary worker caps can obstruct unrelated work and were removed in the cited era commits. [Today's implementation](../implementation.md) separately assigns the whole-image batch to WK to avoid duplicate expensive work. These orchestration choices preserve Linux and stock verifier behavior; they establish no product speedup.

## Decision and rule location

[AGENTS.md shared-checkout and evidence rules](../../AGENTS.md) protect other lanes' work and require raw failures; [implementation](../implementation.md) owns batch and disk discipline. Current compiler/output selection must protect actual artifacts, rather than resurrect blanket serialization. The historical collision was repaired; shared-output mutation remains a recurring operational risk.

## Notice it early

Check the loaded compiler and guest artifacts, not only checkout HEAD. Retain the first failed log before resume, and build a required module against the exact image it will run with.
