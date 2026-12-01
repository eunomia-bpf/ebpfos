# An incremental image retained an earlier test-context layout

A context-access rejection can be explained by the actual compiled BTF layout even when the current source already contains the fields being accessed.

## What happened

On 2026-10-10 the prototype workstream recorded the following evidence. This lessons workstream did not rerun it.

The typed-memory source gained three context fields just after its object was
built; the image still had a 32-byte context and rejected offset 40. Rebuilding
the same output directory produced the intended 56-byte context and exposed the
next write-check failure. Raw: `results/proto-typed-memory-gap-20261010/` old BTF
dump/build and `results/proto-typed-memory-gap-sysfs-20261010/` corrected KVM logs.
The compiled BTF layout, not current source text, explains a context-access verdict.

## Root cause

The context source changed just after its object had been built. The incremental output retained the older layout until the same output directory was rebuilt.

## Options and trade-offs

Comparing only current source is cheap but misses build timing. Inspecting the existing object’s BTF and rebuilding affected outputs costs time and preserves the actual ABI; it needs no duplicate canonical image. The corrected build exposes the next real verifier failure instead of altering semantics to fit the stale context. This is diagnostic infrastructure, not a product performance result.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns actual compiler/verifier evidence and disk discipline; the prototype build owns matching context source, object and guest layout.

## Notice it early

Compare emitted BTF size and field offsets with the accessor before changing verifier contracts.

## Related lessons

[descriptor id drift](descriptor-id-drift.md), [changed vmlinux](changed-vmlinux.md), [stale pointee layouts](stale-pointee-layouts.md).
