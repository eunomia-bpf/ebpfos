# Overlapping session snapshots were treated as divergent tasks

Two snapshots of one compiler-development task can contain the same session at different points in an append-only history. Requiring their session counts to add up rejects even byte-identical overlap, while choosing a copy solely by pathname can retain an older continuation. The merger needs to distinguish shared history from divergence. [August 16 repair](https://github.com/eunomia-bpf/ebpfos/commit/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f).

## What happened

On 2026-08-16 [f54ba4b1](https://github.com/eunomia-bpf/ebpfos/commit/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f) repaired the development state-image builder. The [previous complete script](https://github.com/eunomia-bpf/ebpfos/blob/d37b654bfd47582e734cf708b9ba75760345b80d/.devcontainer/build-state-image.sh) merged with ignore-existing behavior, then refused if the merged session count was smaller than the sum of the two input counts. Overlap therefore triggered refusal even for identical versions. This follows directly from the count expression; the commit supplies no named failing image build or missing-session artifact.

The [complete repaired script](https://github.com/eunomia-bpf/ebpfos/blob/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f/.devcontainer/build-state-image.sh) retains sanitized primary and secondary snapshots under separate import directories. For a shared session pathname it accepts equal bytes; if the shorter file is a byte prefix of the longer, it keeps the longer resumable version; otherwise it refuses a divergent collision. The count check now requires the merged count to be at least each individual input count. The [whole contemporary README](https://github.com/eunomia-bpf/ebpfos/blob/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f/.devcontainer/README.md) states that policy and the host-local credential boundary. This review read repository source only: it did not read session contents or credentials, build or publish an image, or execute a resumed task.

## Root cause

The original count test assumed disjoint session identities. Its ignore-existing merge preserved the primary copy without examining whether a secondary version continued that same history. Inference: with actual overlap the old script rejected before publication; without a content comparison, suppressing that rejection alone could have retained an older version. A particular lost task or published stale image is not established. [Before/after repair](https://github.com/eunomia-bpf/ebpfos/commit/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f).

## Options and trade-offs

Rejecting every overlap avoids choosing between histories but blocks identical or append-only migration. Keeping an arbitrary copy is inexpensive and can discard later work. Choosing the longer version only after exact prefix comparison preserves both histories in that supported case; retaining both sanitized snapshots costs state-storage space and preserves divergent inputs for inspection. Concatenating divergent logs could duplicate actions or invent an ordering and has no sound merge argument here. Byte-prefix comparison also does not prove complete JSONL records or semantic consistency of every state file. This is workspace recovery, not test-trajectory replay, a Linux lowering or verifier admission; it supplies no compiler or OS performance measurement. [Builder and documented trade-off](https://github.com/eunomia-bpf/ebpfos/commit/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f).

## Decision and rule location

The historical builder accepted identical and append-only versions, rejected divergent histories and retained sanitized originals. Today's shared-state care and single current TODO live in [AGENTS.md](../../AGENTS.md#git-workflow-and-roles) and [implementation.md](../../docs/implementation.md); this lesson adds no new authorization or identity gate. The compiler remains generic C++ LLVM/libbpf work under [Design Compilation](../../docs/design.md). The source-visible merge defect was repaired in its recorded scope; this evidence does not establish present image availability or a current recurrence.

## Notice it early

Compare same-identity snapshots before adding counts. Include identical, longer, shorter, disjoint and divergent histories in local merger controls, and check the selected continuation together with retention of the originals. Do not use session totals as proof that all source history was preserved. [Retained comparison algorithm](https://github.com/eunomia-bpf/ebpfos/blob/f54ba4b1a11c688a3f8d0e41a06611fdb6659f2f/.devcontainer/build-state-image.sh).
