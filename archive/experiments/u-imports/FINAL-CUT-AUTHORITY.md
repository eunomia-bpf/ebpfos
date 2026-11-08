# Final-cut native registration (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`runtime/unified_cohort.py` now invokes the C++ BTF authority tool once for
the provisional cut and again after source fallbacks and compiled-provider
bindings. The second invocation emits the include consumed by Kbuild. On the
frozen c775 1,009-function cohort, the provisional table had 27 names; the
final cut had 27 import sites referring to exactly three names:
`__accumulate_pelt_segments`, `delta_to_ns_safe`, and `name_to_int`. The
recompiled image registered those three through the standard TRACING kfunc
set. Its exact-image BTF generated the same include byte for byte. The image
SHA-256 is `0bca95de4dd6877923b6d3f1956565f65db5cd13c91ff94a4b154555f6f24d11`.

| c775 cut / image | Compiled | Stock admitted | Running composed | First native permission | First typed offset | Distinct-kfunc limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R broad cut, 27 registrations | 747 | 19 | 16 | 322 | 49 | 5 |
| U authority-filtered cut, 27 registrations | 145 | 22 | 18 | 0 | 22 | 0 |
| U authority-filtered cut, final 3 registrations | 145 | 22 | 19 | 0 | 22 | 0 |

Both filtered runs used the same source cohort and C++ compiler recipe. The
admitted function set is identical. `kernfs_active` was bound but uncalled in
the first run and exercised in the second; the extra running function is an
observed workload difference, not a registration gain. Lane I's native VAR
metadata linker change also entered the new image, moving four missing-VAR
ELF failures to later diagnostics without admitting them. The broad cut and
filtered cut compile different units: 824 filtered roots stop at unavailable
native imports before codegen. Thus the 322-to-zero permission comparison
does **not** mean 322 new functions passed the verifier.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-c775-final-round-20261005.tar.gz](../../results/u-c775-final-round-20261005.tar.gz), [results/u-c775-retain-round-20261005.tar.gz](../../results/u-c775-retain-round-20261005.tar.gz), [results/u-provider-c775-20261005.tar.gz](../../results/u-provider-c775-20261005.tar.gz), [results/u-inline-trial-20261005.tar.gz](../../results/u-inline-trial-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#final-cut-authority).
