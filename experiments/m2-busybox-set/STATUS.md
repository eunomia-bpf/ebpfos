# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (840); call_argument_limit (36); bpf_stack_limit (17); … | 986 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `876825d79f0f`; raw `results/m2-unified-current-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-next-20261005/report`: compiler candidates 1 → 1; running not comparable; execution unmeasured in at least one report. Changed first outcomes 524; raw `results/m2-unified-current-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-current-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-current-20261005/report/summary.json`, `results/m2-unified-current-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: canonical round comparisons retain unknown build/execution counts and report first-stage movement (15 host reporting tests). Each report flags restored Python paths without gating measurement. Raw `results/m2-unified-current-20261005/`; host diagnostics are not admissions.
I's completed typed-fault table (`516db4ad`, published `9bc3cb94`) covers all 1,031 roots: 522 previous link stops move to codegen and two to lowering. Compiler candidates stay 1; sole candidate `ktime_get_coarse_real_ts64_mg`. Producer raw `results/i-route-compiler-20261005/unified-typed-fault/`; frozen table `results/m2-unified-current-20261005/build.tsv`. No admission or execution gain is claimed.
[Product Python findings](PRODUCT-PYTHON.md): 82/82 restored paths were captured at `659bebb4`; current report finds 0/82. Both snapshots remain under `results/m2-unified-next-20261005/` and `results/m2-unified-current-20261005/`. Unified imports remain orchestration-only; presence does not establish use.
Next: consume R's ongoing `results/r-unified-fentry-20261005/` full rerun and I's entry-preserving `6d49966b` rerun, then the L1 direct-entry KVM oracle. S's context/u32 slot still lacks arbitrary native signatures and full typed results; see I's `COMPILER-PORT.md`. Arena compat provides isolation, not verification.
