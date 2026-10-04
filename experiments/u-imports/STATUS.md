# U status (2026-10-04)

- The pre-P section pass drops nonexecution metadata, selects known CPU
  alternatives, and lowers scalar `EX_TYPE_UACCESS` loads. The 999-function
  matching-image sequence ended at 261 BPF / 94 stock admissions; the
  conditional fault-load change was 0/0. Raw: `results/u-sections-20261003/`.
- On the pinned 1,031-function cohort, whole closure gives 265 compiled / 95
  admitted on first pass (265/101 with M2 retry). The per-function cut gives
  855/140 on the original matching image. Provider binding at fixed point
  gives 867/169 after correcting two console-interrupted successful loads.
  Raw: `results/u-closure-20261004/`; see `CLOSURE-PROVIDERS.md`.
- The generated standard kfunc set registers 17 unique scalar imports on the
  current branch. A same-source pinned `f696333e3` variant has 18 entries:
  cut 855/140 to 855/142 and provider-selected 867/169 to 867/171.
  Raw: `results/u-cut-register-20261004/`; see
  `CUT-KFUNC-REGISTRATION.md`. Pointer-bearing imports still require sound
  lifetime and effect contracts for stock-verifier admission.
- Opt-in wide-ABI fallback and guest-admitted retry selection gives cut
  855/144 and provider-selected 867/173 on the generated-registration image.
  Raw: `results/u-abi-fallback-20261004/`; see `WIDE-ABI-RETRY.md`.
- The selector now retains a newly compiled, guest-admitted root and follows
  its provider edges. Full nine-batch KVM load: **868 compiled / 175 admitted**
  versus 867/173, with no lost admissions. Raw:
  `results/u-provider-propagation-20261004/`; see
  `PROVIDER-PROPAGATION.md`. The next provider caller compiled but did not
  pass the verifier. The latest separate composed route remains 23
  substituted / 20 exercised; no composed-count change or workload `D_L`
  was measured here.
- V's cut decision table has 276 denied native imports, 20 map leases and
  three stale KOperation IDs. Image-matched IDs remove all three first
  KOperation stops, then reach later failures: the paired 868/175 full KVM
  admission is unchanged; native permission 277, map lease 20, KOperation 0.
  The 276/277 difference is one formerly interrupted terminal. Raw:
  `results/u-cut-barriers-20261004/`; see `CUT-BARRIERS.md`.
- Exact denied-import/provider matching admits `vfs_create_mount`: the full
  KVM cut is **868/176**, native permission 276, map lease 20, KOperation 0.
  Raw: `results/u-provider-tail-20261004/`; see `PROVIDER-TAIL.md`.
- Next: typed pointer imports with lifetime contracts and missing-BTF
  fallbacks, then composed execution. Synthetic-entry admission is not live
  execution; arena isolation is not verification.
