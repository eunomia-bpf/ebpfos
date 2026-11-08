# Private source increment/decrement closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Two compiled / two stock-admitted / two running**, **1,024 paired cases,
zero differences** in separate four-vCPU native/BPF KVM guests. The exact
object also passes a fresh load in the saved canonical stock image.

| Original configured-image body | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `refcount_inc.3570` | 1 | 1 | 1 |
| `refcount_dec_if_one` (repeated body, new composed caller) | 1 | 1 | 1 |

This extends the numeric reference-counter protocol subset. Ownership
acquisition, alias invalidation, last-put destruction and shared concurrency
remain unproved. There is no general get/put proof or new L1 service.

Both full source bodies come from matching Linux `2d3e88d9f` linked IR. They
have no external source implementation or unresolved indirect target. Existing
C++ section lowering drops only `.smp_locks` metadata; existing LLVM MC lifting
emits the original locked 32-bit fetch-add and compare-and-exchange. Preserve
the increment's zero/negative/overflow branches, volatile saturation store
and the decrement's release ordering. `CONFIG_BUG=n` has already eliminated
warning output; this pilot does not delete a warning path from the source.

The increment's LTO symbol lacks its own source-image FUNC BTF record. The
existing C++ direct-debug-origin recovery supplies its nominal `refcount_t`
parameter declaration from complete saved BTF layout agreement. It grants
neither bounds nor reference ownership. Source write analysis records exactly
three four-byte `refcount_struct.refs.counter` footprints: atomic increment,
volatile saturation and atomic decrement. It changes metadata/ABI preparation,
not the source protocol. `llvm-diff-18` finds no source instruction differences
between extraction and the prepared native oracle.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-refcount-inc-closures-20261007/repeat`, `results/u-refcount-inc-closures-20261007/repeat/native-kvm.log`, `results/u-refcount-inc-closures-20261007/repeat/bpf-kvm.log`, [results/u-refcount-inc-closures-20261007.tar.gz](../../results/u-refcount-inc-closures-20261007.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#refcount-inc-closures).
