# Audited batch publication recovered from a stale Python import

Raw: `results/wk-20261011T002309Z/`, especially `batch-failure.json.gz`, `whole-run-audit.json.gz` and `publication-recovery/`. [CSV extract](wk-20261011T002309Z-publication-recovery.csv).

The original whole-image process completed compilation, restored 14,354 exact cached KVM verdicts and passed the named-body/closure audit. It then failed in evidence publication: a newly imported publisher requested `preserve_completed_clock` from a previously imported, older `retention` module. The exception handler encountered the same ImportError and the watcher exited. Saved compiler artifacts, rows and raw verdict triplets remain recoverable; no compiler or KVM result was lost.

A host control removes that helper from the imported module. The committed previous publisher reproduces the actual ImportError; the repaired publisher reloads the stateless retention dependency only when the observed helper is absent and retains the fixture's completed clock. Seven focused evidence regressions and all 136 working-checkout WK host tests pass. The incomplete-clock regression continues to withhold a completed clock. These host controls claim no KVM execution or admission.

The audited batch has 14,198 compiled, 2,958 own-body admitted and 2,737 closure-complete original functions out of 20,965; its audit records zero named gains or losses versus `wk-20261010T222602Z`. The original process cache snapshot is explicitly incomplete and records 5,689.595804 seconds through the publication failure. That 94.83-minute observation excludes recovery and is neither a completed rerun time nor a single-rule timing. Recovery publication and subsequent cleanup are separate actions; no timer is promoted to complete.
