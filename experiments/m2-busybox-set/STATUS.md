# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** No complete unified round is available.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| Pending unified round | No first-stage outcomes yet | 1,031 |
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: unified reporter and legacy-report separation (7 host tests); MC probe regression (1 host test), both BTF readers build, all 16 pinned KOperation IDs match. Raw: `results/m2-unified-reporting-20261005/`. Earlier 580-form inventory: `results/m2-probe-debug-20261005/`. Host diagnostics are not admissions.
Flagged [product Python drafts](PRODUCT-PYTHON.md): `runtime/unified_cohort.py` still generates IR/C and rewrites assembly; cleanup removed `runtime/share_route_types.py`. Neither is used as a round producer. Reporting imports no product generator.
Next: consume the full-cohort C++ compiler and L1 direct-entry KVM round; publish its end-to-end count and target the largest first-stage cluster. Latest measured unified result: unavailable; headline movement: unmeasured → unmeasured. Arena compat provides isolation, not verification.
