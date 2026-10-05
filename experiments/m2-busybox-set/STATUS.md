# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (524) | 524 |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (386); call_argument_limit (27); register_constraint_output:{cx} (13); … | 464 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `ce362c672ea3`; raw `results/m2-unified-next-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

**Python restoration flag:** 82/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-next-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-next-20261005/report/summary.json`, `results/m2-unified-next-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: compiler checkpoints retain all canonical roots and keep execution unmeasured; stock load and substitution failures remain distinct (13 host reporting tests). Each report now flags restored Python paths without gating measurement. Raw `results/m2-unified-next-20261005/`; host diagnostics are not admissions.
Full compiler table covers all 1,031 roots; its sole candidate is `ktime_get_coarse_real_ts64_mg`. No cohort guest outcome or admission result exists yet. Producer raw `results/r-unified-native-abi-20261005/`; frozen measurement `results/m2-unified-restoration-20261005/`.
[Product Python findings](PRODUCT-PYTHON.md): initial snapshot at `659bebb4` captures 82/82 restored paths (65 implementation names, 17 test names), including entry/C/ELF generators. Raw `results/m2-unified-next-20261005/python/`. Unified imports remain orchestration-only; presence does not establish use.
Next: consume R's ongoing `results/r-unified-fentry-20261005/` full rerun and I's `516db4ad` typed-fault integration, then the L1 direct-entry KVM oracle. M2's overlapping rerun was stopped and marked incomplete; the complete table above remains unchanged. Arena compat provides isolation, not verification.
