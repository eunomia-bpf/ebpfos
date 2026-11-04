# Folded assembly tables: admission and qualification — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Closure-complete headline unchanged: 84/21,462 (0.3914%).** The AVX512
stack failure is now a historical compiler control. The folded object loads,
but the separately run original native assembly traps on this CPU. This
does not qualify the root or the three dependent C wrappers. The repeated
SSE result supplies no additional functions or headline cases.

| Original body | Fresh canonical stock load | Saved execution evidence | New qualified roots |
| --- | --- | --- | ---: |
| `blake2s_compress_avx512` | 14,363 instructions; states4/25/25 | 1,024 BPF arithmetic cases; original native status132, `Illegal instruction` | 0 |
| `blake2s_compress_ssse3` | 14,220 instructions; states3/25/25 | 1,024 separate native/BPF pairs, zero differences; repeated selection | 0 |

Both fresh loads use four vCPUs and the saved canonical `2d3e88d9f` image,
LLVM18.1.3, and the unchanged stock 1,000,000-instruction/512-byte-stack
limits. Actual loaded FUNC records retain the source assembly body and
`write_closure_driver`. The BPF objects are:

- AVX: `d552ee27ef65e17c1e467bf9cec7676623312d232ea9a494a7a0e467c3d0b914`.
- SSE: `a993498a3d2aa94037e91b7e7c44e3e3065e7015b75e30036094725cd7d3470e`.

The recorded producer is `d19f47bb`. M2 rebuilt its C++ constant-loop,
constant-pointer-offset and subprogram passes, including committed headers.
Starting from each recorded lifted IR, the complete optimization/pass/codegen
sequence reproduces final IR and the loaded object byte-for-byte. This review
does not replay the initial MC source lift or prove instruction equivalence.
Two initially incomplete header snapshots failed to build the subprogram
plugin; those diagnostics are retained alongside the successful replay.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded evidence: [run analysis and key CSV](../../archive/history/data/m2-folded-avx-review-20261007.tar.gz.md); original raw `results/m2-folded-avx-review-20261007.tar.gz` was removed after publication.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#folded-blake-review).
