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

Works: reporter accepts the C++ driver's stages, preserves reasons and distinguishes stock-load rejection from subsequent publication/installation failure (9 host reporting tests). Raw tests and earlier MC probe/BTF diagnostics: `results/m2-unified-reporting-20261005/`. Host diagnostics are not admissions.
Latest host entry inspection with native ABI: 991 ready; missing native BTF 18, argument count 16, parameter type 4, return type 2. Built/accepted/loaded/running null; raw `results/r-unified-native-abi-20261005/`. No cohort guest outcome or end-to-end first-stage split exists yet.
[Product Python findings](PRODUCT-PYTHON.md) resolved: R ported `runtime/unified_cohort.py` to orchestration only; cleanup removed `runtime/share_route_types.py`. New Python inspected through `3a0d9cc1` is reports/tests; no product generator found.
Next: consume the full-cohort C++ compiler and L1 direct-entry KVM round; publish its end-to-end count and target the largest first-stage cluster. Arena compat provides isolation, not verification.
