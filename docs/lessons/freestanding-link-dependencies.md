# Host builds concealed unavailable freestanding library calls

A loader compiled against host libc can pass while the actual static boot-stage link fails. Its supported library surface is determined by the stage’s real flags and headers.

## What happened

On 2026-09-22 [commit 95c63cdd](https://github.com/eunomia-bpf/ebpfos/commit/95c63cdd) reproduced the stage link with -Os -nostdlib -static and nolibc: qsort and strcspn were unresolved. It separately found no provider/continuation binding fields in the then-live publication UAPI. [commit 8fc93d19](https://github.com/eunomia-bpf/ebpfos/commit/8fc93d19) and [commit 71504216](https://github.com/eunomia-bpf/ebpfos/commit/71504216) repaired freestanding support and replaced sort/scan with bounded local implementations. This was link evidence, not a KVM workload result.

## Root cause

The package module relied on host-library operations absent from its deployed environment. The separate UAPI gap could not be repaired merely by linking.

## Options and trade-offs

Adding libc expands the bootstrap closure and footprint. Small faithful bounded operations reduce dependencies but need ordering/duplicate semantics preserved. Compiling the real loader’s complete dependencies fits the present design at greater compiler effort. Host tests remain useful diagnostics; they cannot establish stock admission, boot execution or performance.

## Decision and rule location

[Design Bootstrap/P8](../design.md) owns compiled loader dependencies; [AGENTS.md](../../AGENTS.md) requires real execution evidence. The historical nolibc link defect was repaired; full compiled loader closure remains open.

## Notice it early

Link with the deployed flags early and inspect unresolved symbols. Test the real publication structure independently of provider preparation.
