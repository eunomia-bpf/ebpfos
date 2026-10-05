# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (524) | 524 |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (386); error: couldn't allocate output register for constraint '{cx}' at line 5089044 (11); error: couldn't allocate output register for constraint '{ax}' at line 2151299292 (3); … | 464 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `ce362c672ea3`; raw `results/m2-unified-restoration-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.
Full classes and per-function outcomes: `results/m2-unified-restoration-20261005/report/summary.json`, `results/m2-unified-restoration-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: compiler checkpoints retain all canonical roots and keep execution unmeasured; complete rounds distinguish stock load from subsequent substitution failure (11 host reporting tests). Raw `results/m2-unified-checkpoint-20261005/`; earlier MC probe/BTF diagnostics `results/m2-unified-reporting-20261005/`. Host diagnostics are not admissions.
Full compiler table covers all 1,031 roots; its sole candidate is `ktime_get_coarse_real_ts64_mg`. No cohort guest outcome or admission result exists yet. Producer raw `results/r-unified-native-abi-20261005/`; frozen measurement `results/m2-unified-restoration-20261005/`.
[Product Python findings](PRODUCT-PYTHON.md): removed generators transiently reappeared after `6fdf3106`, then disappeared. Current report finds 0/82 cleanup paths present; raw `results/m2-unified-restoration-20261005/python/`. Unified imports remain orchestration-only; restoration reporting imports no generator and gates no run.
Next: consume the full-cohort C++ compiler and L1 direct-entry KVM round; publish its end-to-end count and target the largest first-stage cluster. Arena compat provides isolation, not verification.
