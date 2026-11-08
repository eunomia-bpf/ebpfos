# Admitted-provider binding on the dd9ff image (2026-10-05)

`runtime/run_provider_bound_round.py` feeds a prior stock-verifier admission
table to the C++ cut and import resolver, then compiles each selected root once
in its final form. It requires the same linked IR, BTF, program type and
kernel image as the prior admission. The C++ pass emits the provider target
table and turns a matching native import into a compiled callee. No new native
kfunc permission, verifier rule or limit is added.

The frozen R dd9ff cohort has 1,009 BusyBox-executed roots from Linux
`dd9ff6c42`, with image SHA-256
`5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.
The exact-image admission table contains 18 providers. The C++ resolver found
56 provider target edges in this cohort. Both new admissions call the already
admitted `is_mergeable_anon_vma`: each root's static native imports fell from
one to zero and compiled exports rose from zero to one. Their provider body
was compiled with each importer and passed the stock verifier there.

| Same image, full 1,009 roots | BPF compiled | Stock admitted | Clean composed running | First native permission | Typed container offset |
| --- | ---: | ---: | ---: | ---: | ---: |
| R baseline | 761 | 18 | 16 | 249 | 124 |
| Provider-bound | 761 | 20 | 17 | 247 | 124 |

Only `can_vma_merge_left` and `can_vma_merge_right` changed verifier verdict,
both denied to admitted. The new guest bound 20, exercised 18, and recorded
3,629 compiled calls and 17 fallbacks, all from the existing
`sigaction_compat_abi` route. The two new roots had 30 and 18 compiled calls
and zero fallback. The old standalone `is_mergeable_anon_vma` route became
uncalled, so clean running rose by one even though both new roots ran cleanly.
The four-vCPU KVM BusyBox output matched native control, exit was zero, and
the first divergence was absent. No “too many different kernel function calls”
diagnostic appeared in either dd9ff stock-load table; the earlier c775 five
limit failures had no admitted-provider edge, and the limit was unchanged.

The same two roots were independently rerun through the new driver: 2/2 BPF
compiled, 0→2 admitted, 2/2 clean composed, 48 compiled calls, zero fallback.
A 53-root pre-driver trial kept 21/53 compiled and moved 0→2 admitted. A dead
entry-argument trial changed four of 43 container-offset objects but admitted
zero; its code was reverted. The 124 dd9ff container-offset failures remain.

Raw full round: `results/u-provider-full-dd9-20261005.tar.gz` (SHA-256
`6f5b5348921b9c8aa5aec3aea8500ad678ec3b94f88c29bfaebd36d3a37c2dd6`).
Focused runs: `results/u-provider-two-dd9-20261005.tar.gz`,
`results/u-provider-current-20261005.tar.gz`, and the reverted offset trial
`results/u-offset-current-20261005.tar.gz`. Baseline:
`results/r-unified-dd9ff-20261005.tar.gz`. All expanded U results and the U
build were removed after archiving. The newer 1,062-function dd9ff M2 set has
not yet completed this provider-bound run; the 1,009-root comparison is exact
for its own frozen selection and image.
