# Complete private 32-bit counter bodies — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The original configured `refcount_dec_if_one` and `refcount_warn_saturate`
bodies compile together with a private compiled fixture caller. Neither has
an external source callee. This extends the tested numeric counter subset;
it does not implement reference ownership, lifetime transfer or destruction.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `refcount_dec_if_one` | 1 | 1 | 1 |
| `refcount_warn_saturate` | 1 | 1 | 1 |
| Distinct bodies | 2 | 2 | 2 |

The existing C++ section pass removes only `.smp_locks` metadata. The existing
MC lifter handles the original locked 32-bit compare-and-exchange and its
success flag. The source volatile saturation store remains. Write analysis
records two exact four-byte `refcount_struct.refs.counter` footprints, one
atomic and one volatile, using the canonical `refcount_t` BTF layout. No
instruction-level rule, kernel change, native import or permission is added.
Canonical `CONFIG_BUG=n` has already eliminated warning output and the event
switch from source IR; the experiment does not remove an observable warning.

Separate real four-vCPU native/BPF KVM arms compare **1,024 paired cases,
zero differences** in returns, counter post-state and guards. Inputs cover
zero, one, nearby counts, signed boundaries, saturation boundaries and
wraparound bit patterns. The successful one-to-zero case and unsuccessful
CAS cases are both present. A compiled caller owns the full four-byte aligned
counter; no live native object is imported or taken over. These sequential
private observations do not establish races, alias invalidation or ownership.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-refcount32-closures-20261007.tar.gz](../../results/u-refcount32-closures-20261007.tar.gz), `results/u-refcount32-closures-20261007/repeat`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#refcount32-closures).
