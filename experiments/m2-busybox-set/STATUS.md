# BusyBox end-to-end measurement

**Canonical cohort:** 1,015 matching-image executed functions, 106,990 traced calls; Linux `de109b8a1`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261005-de109b8a1/` (image, linked IR, linker map, BTF, config, native symbols, measured CPU features and KOperation IDs).

**End-to-end running: not yet measured.** Fresh unified compilation and simultaneous substitution on this cohort are pending.

| First end-to-end stage | Class | Functions |
| --- | --- | ---: |
| Pending build | New matching-image cohort | 1015 |

Works: current L1 image boots in four-vCPU KVM. BusyBox output is `EBPFOS` plus `hello from the initramfs`; all executed names join exactly to its C++ IR inventory. Four CPU stats reconcile to 106,990 events, with zero overruns or drops. Fault and typed-enter/exit services have BTF IDs 29720/34258/34259. Raw `results/m2-repin-de109-20261005/`.

R, I, S, P, U, Q, V and LK: use the new persistent path and canonical table. Native cuts, entries, imports and KOperation IDs must use its BTF/IR; do not reuse old numerical IDs. [Handoff](REPIN.md).

Previous cohort: 1,031 functions on `f696333e3`; archived under `cohorts/1031-f696333e3/`. Its last unified compiler emitted 784 objects; old-image load found six admissions, 711 BTF-resolution failures and 67 verifier rejections. These are previous-cohort diagnostics, not a new baseline. Headline running remains unmeasured.

Next: complete the exact 784-object compatibility reload on the new image, then R rebuilds and substitutes the new cohort together. The reload changes neither ELF bytes nor source bodies; its source IR remains the previous pin. Component load flags use the non-sleepable FENTRY lease API.

Python restoration snapshot: 0/82 deleted paths present; `results/m2-repin-de109-20261005/python/`. Python here orchestrates/reports only; C++ reads IR and libbpf C reads BTF. Arena compat provides isolation, not verification.
