# Runtime packaging did not preserve compiled absolute paths

An executable bundle is not necessarily relocatable. Embedded RUNPATH, library paths and helper locations can make a guest use missing or provisional host-build objects after the bundle is moved.

## What happened

The [July 29 Spindle review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-plan-review.md) and [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-implementation.md) record incomplete executable/environment packaging. Spindle and its test driver embed absolute build/prefix roots. The repaired guest extracted a per-boot build/prefix tree and bind-mounted it at the compile-time root, checked private-library ldd resolution and helper paths, and removed the mount afterward. These repairs made the package contract explicit; subsequent failed preflights still supply no completed staging result.

The August 2 [formal W6 review](https://github.com/eunomia-bpf/ebpfos/blob/945b68c9/docs/tmp/2026-08-02-w6-spindle-formal01-result-review.md) subsequently records three successful guest executions from the packaged environment and complete teardown of temporary mounts at results/experiments/spindle-staging/20260802T114220Z-w6-formal01/. This supplies bounded evidence that the repaired package worked for that pinned loader; it does not establish general ELF relocation or stock kernel compilation.

## Root cause

The package copied selected files while the actual ELF/helper contracts referred to the larger original absolute-path tree.

## Options and trade-offs

Preserve the tested tree at its compiled path through an isolated guest mount, at packaging and cleanup effort. Rebuilding a relocatable source configuration can work if the real tool supports it and requires fresh evidence. Editing ELF paths or substituting system libraries changes the executed subject. Copy only needed small workload artifacts, never canonical IR/BTF/images; compress raw records. Today’s compiled component linker must preserve real imports and source behavior under stock admission. No speed result follows.

## Decision and rule location

The historical package declared its nonrelocatable build/prefix contract. [Design Loading and linking and Measurement](../../docs/design.md), [workload path bases](workload-artifact-path-bases.md) and [AGENTS.md Git workflow](../../AGENTS.md) own actual dependencies and shared-state care.

## Notice it early

Inspect ELF dynamic paths and source helper constants, then resolve libraries from the actual guest working directory. Check the selected objects rather than only bundle filenames.


## Pipelined live-link manifests, October 17

[RT's whole-image rollout](../../experiments/rt-live/image-intake-analysis.md)
pipelines a next KVM batch from a completed normal-arm selection while the
forced-rollback export finishes. That provisional selection names the actual
build inputs. Passing those paths through canonical publication would keep
otherwise disposable build trees alive. Batch 06's collector compares the
executed triples with batch 05's durable canonical baseline, preserves all
1,757 byte-identical resident triples there, and copies the 383 new tested
triples to durable result paths. The 2,140-entry canonical manifest has no
build-path object/field references. This fixes packaging lifetime; it adds no
per-call check or new execution/equivalence claim. Actual source/tool ZIP
readback precedes intermediate retirement.
