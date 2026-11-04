# Caller-owned RTC aggregate result — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 wrapper and its
entire direct-call closure compile, pass the stock verifier and run together:

| Original source body | Compiled | Stock admitted | Running | New distinct U body |
| --- | ---: | ---: | ---: | ---: |
| `rtc_ktime_to_tm` | 1 | 1 | 1 | 1 |
| `rtc_time64_to_tm` | 1 | 1 | 1 | 0 |

Clang already represents the structure return as `void(result *, nanoseconds)`
with a hidden `sret` argument. The new C++ rule retains that pointer and every
body instruction, removes the target-specific ABI marker, and describes the
actual pointer/void signature in emitted defined-function BTF/debug types.
Source formal argument numbers shift by one; source locations stay. Both
compiled callers and callees use that explicit ABI. The same preparation is
used for the separately executed native oracle; no native entry adapter runs
in the BPF arm.

The write analysis maps result argument zero to the source return record.
Saved matching-image BTF omits this wrapper's FUNC record. A narrow fallback
selects its unique complete `rtc_time` record only when source debug record
name, size, integer field names, signedness, offsets and widths agree with BTF
and the LLVM storage layout. No other pointer argument receives a contract
without its source prototype. Ambiguous, signed-mismatched, nested or pointer
records are refused by this fallback. Coerced aggregate returns and general
by-value arguments remain unsupported. See the [design and soundness
argument](../../archive/history/2026-10-10-kernel-writes-before-typed-control.md#caller-owned-aggregate-return-storage).

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-rtc-return-closures-20261007.tar.gz (record)](../../archive/history/data/u-rtc-return-closures-20261007.tar.gz.md), `results/u-rtc-return-closures-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-u-imports-rounds.md#rtc-return-closures).
