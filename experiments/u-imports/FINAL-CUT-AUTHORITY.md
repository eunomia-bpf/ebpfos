# Final-cut native registration (2026-10-05)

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

The 322 broad-cut permission failures classify against the C++ BTF report as
220 mutable-pointer effects, 64 pointer-result lifetimes, 11 pointers without
verifier-visible size/type, 10 unavailable for non-sleeping tracing, eight
void effects, seven foreign pointers and two unsupported arguments. BTF
prototypes alone cannot supply the missing effect or lifetime rules. The
remaining 22 filtered typed-offset failures include embedded-container
reads, negative offsets, variable indexing and anonymous-record call checks.
The earlier broad 49-to-filtered 22 change mostly moves roots to extraction;
it is not a verifier fix. A focused `name_to_int` inlining probe stayed
rejected at the same anonymous-record call check.

Direct stock feedback found 22 admitted providers and three exact
compiled-export target edges. A focused C++ recut built all three affected
roots; two were admitted and one retained its existing write rejection.
Their BPF object hashes were unchanged from the source-fallback cut, so this
round did not reduce native calls or change admission. None of the five
broad-cut distinct-kfunc-limit roots has an admitted-provider edge in the
recorded target table; the verifier limit was left unchanged.

The final image and the preceding filtered run completed four-vCPU KVM
loading and composed BusyBox execution with identical native-control output
and no first divergence. Raw output: `results/u-c775-final-round-20261005.tar.gz`,
`results/u-c775-retain-round-20261005.tar.gz`,
`results/u-provider-c775-20261005.tar.gz`, and
`results/u-inline-trial-20261005.tar.gz`. R's broad reference is
`results/r-unified-c775-20261005.tar.gz`. The final archive includes both
the generated include and full binding manifest; images and IR remain out
of `results/`.
