# Pilots and documents displaced the whole-image compiler

Closure pilots, censuses, switching models and literature catalogs can each produce useful artifacts while leaving the actual configured kernel mostly uncompiled.

## What happened

The 2026-10-07 [course correction, ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5), records 287 documentation commits out of 587 and closure-complete movement from 59 to 98 of 21,462. [Implementation Current phase](../implementation.md) preserves those figures. The starting lessons also attributes a later 2,492 closure-complete figure to that correction; that is an inherited comparison, not a same-recipe causal speedup. The [closure-measurement archive](../history/m2-closure-measurement-rounds.md) records models and pilots with zero complete subsystem/switching admissions. [Stopped lanes](../implementation.md) include related-work/catalog and former closure lanes.

## Root cause

Inference: completing small deliverables and cataloging difficulties became the working loop before a full-image failure table existed. Detailed related-work and design documents did not themselves remove compiler barriers.

## Options and trade-offs

Pilots are cheap for identifying semantics and obtaining a representative native comparison, but selection hides how common a rule is. Formal models are useful for stating switching obligations, but cannot admit Linux bodies. Whole-image measurement costs CPU, memory and orchestration effort; it gives a common denominator and exposes the largest causes. It fits design P9 and keeps performance and fidelity work tied to actual compiled source.

## Decision and rule location

[Implementation Current phase](../implementation.md) makes WK the working loop, freezes expanded switching models, views and new catalogs until the core is admitted, and requires a generic rule plus a representative KVM differential.

## Notice it early

At review, ask whether the image table is running, which largest cluster changed, and whether closure-complete rose. Treat docs, censuses and host models as supporting work with their own limits.

## Related lessons

[scope before core](scope-before-core.md), [two pipelines](two-pipelines.md), [zero gain probes](zero-gain-probes.md).
