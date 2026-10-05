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

Works: reporter accepts the C++ driver's canonical stage names and preserves failure reasons (8 host reporting tests). Prior MC probe/BTF diagnostics: `results/m2-unified-reporting-20261005/`; earlier 580-form inventory: `results/m2-probe-debug-20261005/`. Host diagnostics are not admissions.
Latest host entry inspection: 1,013 ready, 18 missing native BTF functions; built/accepted/loaded/running null. Raw `results/r-unified-direct-20261005/`. No guest outcome or end-to-end first-stage split exists yet.
[Product Python findings](PRODUCT-PYTHON.md) resolved: R ported `runtime/unified_cohort.py` to orchestration only; cleanup removed `runtime/share_route_types.py`. No product generator found among Python additions at `f5c907ae`.
Next: consume the full-cohort C++ compiler and L1 direct-entry KVM round; publish its end-to-end count and target the largest first-stage cluster. Latest measured unified result: unavailable; headline movement: unmeasured → unmeasured. Arena compat provides isolation, not verification.
