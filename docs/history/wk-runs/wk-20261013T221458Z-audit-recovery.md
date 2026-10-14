# Empty JSON attempts in the completed-load replay

The `221458Z` whole-image workers joined all 17,251 valid load verdicts after 13 individual retries, but the independent audit initially stopped parsing an earlier empty JSON member. The summary was withheld as `unverified-summary.json.gz`; no new completed baseline or raw retirement followed.

[Attempt extract](wk-20261013T221458Z-audit-recovery.csv) records two empty JSON attempts, load IDs 9223 and 9236, retained in `26.tar.gz` and `28.tar.gz`. Both have later complete valid triplets. Their libbpf output contains `-ENOSPC` and `-E2BIG`, without a `Killed` marker; no process-kill cause is inferred. The independent compressed scan finds exactly 17,251 distinct valid load IDs and no duplicate valid verdicts.

The audit now treats an empty JSON member as an incomplete attempt, while requiring a complete valid retry for every such ID. Nonempty corrupt JSON and missing valid retries still fail. Original archives, loaded bytes, kernel configuration and verifier budgets are unchanged. The sole controller resumes report/audit from saved evidence; this repair issues no compiler or KVM call. Full-run counts and deltas remain pending a successful complete audit.

Raw failure, scan and replay evidence: `results/wk-20261013T221458Z/audit.log.gz`, `batch-failure.json.gz`, and `audit-recovery/`. The full-run analysis and CSV will record the final audited verdicts separately.

The prepared STATUS rewrite also omitted the previously published complete BusyBox worklist line. Its prepared report is repaired before publication, preserving the current three gradients and the 40-line page limit. Future reporting reconstructs that historical `184705Z` line directly from its committed `counts-01.csv`, retaining the 8,639-body union, owner partition and 7,227-function/248-binding minimum. It stays labelled as the earlier recorded-graph plan and supplies no current-run admission credit.
