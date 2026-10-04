# U status (2026-10-04)

- The pre-P section pass drops nonexecution metadata, selects known CPU
  alternatives, and lowers scalar `EX_TYPE_UACCESS` loads. The 999-function
  matching-image sequence ended at 261 BPF / 94 stock admissions; the
  conditional fault-load change was 0/0. Raw:
  `results/u-sections-20261003/`; section summaries in this directory.
- On the pinned 1,031-function cohort, ordinary closure is 265/95 on first
  pass (265/101 with M2 retry); the per-function native cut is 855/140.
  Binding admitted providers and selecting a passing object per root yields
  866/160 after provider binding; fixed-point propagation gives 867/169
  after correcting two console-interrupted successful loads (the initial
  table recorded 167). Raw four-vCPU KVM and selected per-root counts:
  `results/u-closure-20261004/` (`canonical-cut`, `canonical-provider`,
  `canonical-provider-round3`, `canonical-provider-round4`,
  `canonical-provider-round5`, `selected-round5`). Summary:
  `CLOSURE-PROVIDERS.md`. Static provider composition re-verifies
  the combined body; it is not cross-program dispatch. Runtime D_L still
  needs composed execution and the native-call counter.
- The cut import manifest has 1,352 distinct native candidates. One generated
  standard kfunc set registers 17 unique zero-argument scalar imports on the
  current branch, restricted to sleepable component programs. A same-source
  committed 17-entry image moves the KVM cut 855/138 to 855/140; the pinned
  `f696333e3` source/config variant with 18 entries moves 855/140 to
  855/142 and the provider-selected set 867/169 to 867/171.
  Raw: `results/u-cut-register-20261004/`; summary:
  `CUT-KFUNC-REGISTRATION.md`. The latest composed route result remains
  23 substituted / 20 exercised on its separate image; no new composed
  count or runtime D_L was measured here.
- Opt-in wide-ABI retry keeps available callee bodies for calls with over
  five arguments, then selects only compiled and guest-admitted retries.
  On the pinned cohort plus the matching-source generated-registration image,
  the cut moves 855/142 to 855/144; provider-selected objects move 867/171
  to 867/173, with no lost admissions. Raw:
  `results/u-abi-fallback-20261004/`; summary: `WIDE-ABI-RETRY.md`.
- Next: resolve pointer-bearing imports through tracked lifetime contracts,
  packed ABI externs, and missing BTF fallbacks; then composed execution.
- Synthetic-entry admission is not live execution; arena isolation is not verification.
