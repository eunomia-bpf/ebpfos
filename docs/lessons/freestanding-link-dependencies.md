# Host builds concealed unavailable freestanding library calls

A loader compiled against host libc can pass while the actual static boot-stage link fails. Its supported library surface is determined by the stage’s real flags and headers.

## What happened

On 2026-09-22 [commit 95c63cdd](https://github.com/eunomia-bpf/ebpfos/commit/95c63cdd) reproduced the stage link with -Os -nostdlib -static and nolibc: qsort and strcspn were unresolved. It separately found no provider/continuation binding fields in the then-live publication UAPI. [commit 8fc93d19](https://github.com/eunomia-bpf/ebpfos/commit/8fc93d19) and [commit 71504216](https://github.com/eunomia-bpf/ebpfos/commit/71504216) repaired freestanding support and replaced sort/scan with bounded local implementations. This was link evidence, not a KVM workload result.

The September 22 [a1ab05a7 correction](https://github.com/eunomia-bpf/ebpfos/commit/a1ab05a71c8ac0c3554e00cf74e1d04ec95eb916) replaced that reproduction with the actual donor-loader build script. The report distinguished the real compile failures: implicit declarations of qsort/strcspn and an unavailable PRIu64 macro, rather than describing every error as an unresolved link symbol. The fixture generated the needed contract constants with the existing emitters, invoked the production script and printed success only when that build succeeded. Its failed-build path retained the raw compiler errors and the separate publication-structure diagnosis. This is the commit's attributed build diagnosis and inspected fixture change, with no named new KVM execution or raw run supplied here. [Whole corrected script](https://github.com/eunomia-bpf/ebpfos/blob/a1ab05a71c8ac0c3554e00cf74e1d04ec95eb916/tests/component-provider-oracle/run-package-link-abi.sh).

## Root cause

The package module relied on host-library operations absent from its deployed environment. The separate UAPI gap could not be repaired merely by linking.

## Options and trade-offs

Adding libc expands the bootstrap closure and footprint. Small faithful bounded operations reduce dependencies but need ordering/duplicate semantics preserved. Compiling the real loader’s complete dependencies fits the present design at greater compiler effort. Host tests remain useful diagnostics; they cannot establish stock admission, boot execution or performance.

A copied flag set is inexpensive for isolation but can omit sources, generated contracts or flags from the deployed build; its failure then describes the reproduction. Calling the real build script costs setup and compilation work but reports the stage that actually fails and naturally stops reporting a repaired blocker. Compilation errors, link errors and absent publication fields need separate remedies. This adds no verifier rule or runtime-performance claim and supports [P8/P9](../design.md) without keeping the old native donor loader. [Production-build correction](https://github.com/eunomia-bpf/ebpfos/commit/a1ab05a71c8ac0c3554e00cf74e1d04ec95eb916).

## Decision and rule location

[Design Bootstrap/P8](../design.md) owns compiled loader dependencies; [AGENTS.md](../../AGENTS.md) requires real execution evidence. The historical nolibc link defect was repaired; full compiled loader closure remains open.

## Notice it early

Compile and link through the deployed build script early, with its generated headers. Preserve the first compiler diagnostic as well as unresolved link symbols; confirm that the diagnostic check becomes successful when the real stage builds. Test the real publication structure independently of provider preparation.
