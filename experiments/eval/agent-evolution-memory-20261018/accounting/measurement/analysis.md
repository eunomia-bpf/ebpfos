# Retained mixed-clock diagnostic

Raw: `results/wk-agent-accounting-20261019T001555Z/measurement/`.
Four real application KVM guests complete with checked group outputs. These
partial extracts were written before the shared reader encountered RAW
application/client timestamps with MONOTONIC kernel-selection timestamps and
refused the joined report. They are diagnostic data, not qualified matched
timing or a usefulness claim. The refusal is retained as
`mixed-clock-reader-refusal.json.gz` in the parent raw directory.

The [completed accounting analysis](../analysis.md) and its adjacent CSVs retain
the fresh, four-arm MONOTONIC cohort separately. Source bodies and entry objects
were reused. No clock label or reader check was changed to accept this cohort.
