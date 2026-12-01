# Repinning copied a retained library onto itself

A repin runner can resolve its retained library and destination to the same file. Copying it again raises an exception rather than improving artifact retention.

## What happened

The 2026-10-06 repin round in [M2 history](../history/2026-10-10-m2-busybox-set-rounds.md) records the initial Python `SameFileError` and the skip for an already-retained library. Raw `results/m2-repin-2d3e88d-20261006.tar.gz` retains 86 files/12,032,107 bytes and the diagnosis. This is an orchestration failure, not stock admission or execution.

## Root cause

The copy operation did not distinguish an existing retained artifact from a new destination. Inference: logical path roles were assumed to imply different filesystem objects.

## Options and trade-offs

Always copying is simple but fails for identical files and wastes space. Skipping only the actual same-file case retains ordinary copy behavior with small orchestration effort. Broadly ignoring copy errors would conceal missing dependencies. This repair leaves source bytes, stock verifier inputs and runtime performance unchanged, supporting reproducibility rather than adding a product gate.

## Decision and rule location

[AGENTS.md execution evidence](../../AGENTS.md) requires honest run scope; the orchestration implementation and [historical repin record](../history/2026-10-10-m2-busybox-set-rounds.md) own this tool fact.

## Notice it early

Resolve source/destination identity before copying retained dependencies. Preserve the first failure separately from a successful resumed round.

## Related lessons

[canonical inputs tmp](canonical-inputs-tmp.md), [disk pressure](../../docs/dev/lessons/disk-pressure.md), [measurement identity drift](measurement-identity-drift.md).
