# BTF context-pair generator (2026-10-05)

`cut_authority --context-pairs` reads the cut binding table and matching
image BTF. It matches imported `context_acquire` and `context_release` FUNC
tags with identical one-argument `void(struct raw_spinlock *)` prototypes,
then emits typed wrapper definitions, `KF_ACQUIRE`/`KF_RELEASE` ID entries,
and a pair table. The raw-spinlock type limits this first TRACING rule to a
non-sleeping context. Mutexes and unmatched imports produce no wrappers.
The wrappers are build outputs; the compiler and kernel build paths consume
them as described in `CONTEXT-PAIR-LOWERING.md`.

Clang 18.1.3, retained pahole 1.31, and libbpf decoded a test image with
both raw-spinlock and mutex context tags. The generator emitted the one
raw-spinlock pair and excluded the mutex; removing the imported release
emitted zero pairs. The emitted C definitions compiled and the host fixture
ran with exit zero. Raw input, generated output and command transcript:
`results/u-context-pairs-20261005.tar.gz`.

The currently pinned 636e image has no BTF context tags and generated zero
pairs from its 41,829 binding rows. The latest completed 1,062-root KVM set
therefore remains **791 compiled / 21 admitted / 18 clean running**, first
native permission **263**, distinct-kfunc-limit **zero**. This generator
step changes those measured counts by **0 / 0 / 0**. The next step is to
build the tagged current kernel pin and bind the generated wrappers in the
same image before a stock-verifier round.
