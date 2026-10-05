# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (523) | 523 |
| codegen | call_argument_limit (28); <inline asm>:1:2: error: invalid register/token name (16); register_constraint_output:{cx} (14); … | 95 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 369 |

Compiler checkpoint `6310802d821b`; raw `results/m2-unified-round-next-20261005/r-fentry/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-next-20261005/report`: compiler candidates 1 → 369 (gained 368, lost 0); running not comparable; execution unmeasured in at least one report. Changed first outcomes 394; raw `results/m2-unified-round-next-20261005/r-fentry/report/changes.tsv`.

**Python restoration flag:** 82/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-round-next-20261005/r-fentry/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-round-next-20261005/r-fentry/report/summary.json`, `results/m2-unified-round-next-20261005/r-fentry/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Running means real BTF-generated entries checked in the same form that is installed together through L1 direct calls and retained through the BusyBox output comparison. Exercised functions and compiled-call share accompany each round; synthetic entries and ftrace redirection remain diagnostics.

`record-unified-round.py` consumes one canonical outcome table and one composed four-vCPU KVM guest log. Its table ranks failures by the first end-to-end stage; full classes and per-function outcomes remain under the round's raw path. Each published round is archived in `docs/history/m2-busybox-unified-rounds.md`.

The retired census and separate route totals are [historical diagnostics](../../docs/history/m2-busybox-two-pipeline-20261005.md). The interrupted census has no complete set or admission result. `record-round.py` now writes legacy diagnostics only to history.

Works: final native `entry_abi` failures retain their own stage; comparisons skip unknown roots rather than counting them as changed failures (18 host reporting tests). Raw `results/m2-unified-combined-20261005/report-tests.log`; host diagnostics are not admissions.
R's completed lowering/fentry arm (`92b0aae1`) covers all 1,031 roots: compiler candidates 1 → 369 (+368, zero lost); I's typed-fault fix is excluded. Producer `results/r-unified-fentry-20261005/`; frozen comparison `results/m2-unified-round-next-20261005/r-fentry/`. No admission or execution gain is claimed.
Separate I entry-preservation arm (`6d49966b`, published `6310802d`): 1 candidate / 988 codegen / 42 entry failures; zero candidates gained/lost, 28 first outcomes changed. Frozen comparison `results/m2-unified-round-next-20261005/i-entry-preserved/`. These arms are not a combined result.
[Product Python findings](PRODUCT-PYTHON.md): initial snapshot finds 0/82 restored paths; both completed reports subsequently capture 82/82. Raw snapshots are retained under `results/m2-unified-round-next-20261005/`. Unified imports remain orchestration-only; presence does not establish use.
Combined compiler snapshot: 101 known outcomes (65 objects pending guest, 27 codegen, nine entry); 930 roots pending build. Raw `results/m2-unified-combined-20261005/combined-partial/report/`. Only 60 known first outcomes changed; no full-set or execution delta is assigned. The completed 369-object table above remains the latest full result.
Python snapshot: 0/82 initially, 82/82 in the partial report; presence does not establish invocation. Raw `results/m2-unified-combined-20261005/{python-start,combined-partial/report/python}/`.
Next: consume the completed combined lowering/fentry + typed-fault + preserved-entry recipe, then its direct-entry KVM oracle. S's context/u32 slot still lacks arbitrary native signatures and full typed results; see I's `COMPILER-PORT.md`. Arena compat provides isolation, not verification.
