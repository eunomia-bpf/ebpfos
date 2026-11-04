# Adjusted-view access closure join — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**70/21,462 configured-image functions confirmed closure-complete (0.3262%;
unchanged).** V `3e09d35d` adds a successful caller/object selection for four
already-counted source bodies, increasing successful selections **35→36** and
paired cases **63,552→65,600**, with zero differences. Complete subsystem
admissions / concurrent KVM switches remain **0 / 0**; all-eBPF boot is untested.

Original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`, `bpf_dynptr_adjust` and
`bpf_dynptr_data` remain distinct source bodies in one six-body program with
`dynptr_fixture` and `dynptr_view_driver`. M2 independently loads the exact
producer object in the saved canonical four-vCPU KVM. All six BTF bodies are
present, the complete source/final graph join succeeds, and there is no
external native implementation or unresolved indirect edge in this selection.
Fresh stock verifier statistics:

Object SHA256:
`728d9438d2a5d7fff5577064df86fbd926dd475bad42abdf64c4ae23cfef398a`.
Canonical source/admission image: `2d3e88d9f`, image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate producer execution image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
its release identifies `48cdc97851709d4851015923566107d7a905c752`, stock
verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
LLVM is 18.1.3. These are two separately identified stock admission/execution
beds, not a claim that current checkout source equals either image.

The private fixture retains the original 64-byte backing and `64-base`
logical extent; it now actually dereferences 448 adjusted one-byte views.
Empty one-past views are observed by identity only. This establishes more
caller-context execution behavior than the earlier identity-only selection;
it does not establish arbitrary public descriptor exports, other dynptr kinds,
shared authority, lifetime or concurrent access.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-dynptr-full-access-20261007.tar.gz](../../results/v-dynptr-full-access-20261007.tar.gz), [results/v-dynptr-full-access-20261007-control.tar.gz (record)](../../archive/history/data/v-dynptr-full-access-20261007-control.tar.gz.md), [results/m2-dynptr-access-round-20261007.tar.gz (record)](../../archive/history/data/m2-dynptr-access-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#dynptr-access).
