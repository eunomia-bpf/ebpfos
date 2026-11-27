# Independent plan review, 2026-11-27

Read-only reviewer safety_plan_review reviewed plan.md, selected-pairs.csv,
produce.py, strict projected inputs, and both historical function pairs.
Verdict: executable; no blocking scientific or execution defect found.

All 40 rows cover 27 pinned upstream fixes. Strict old/new labels match the
explicit patch direction. MS031 ext4_group_desc_csum matches its upstream
change and is a valid real preflight. Both historical bodies differ as
expected; configured-header compatibility remains an actual producer outcome.
MS009 tcp_add_backlog and MS010 tcp_sk_exit_batch are lexical-scanner misses;
direct translation-unit diffs confirm the intended function changes.

Keep producer/import/missing failures distinct from ordinary verifier refusal.
Do not count unrelated entry refusal as detecting the reported Linux fault:
MS001 UAF is reported in tcp_diag_dump, MS031 OOB in crc16, and MS040 NULL
write in reqsk_fastopen_remove. Record fault-site correspondence as yes/no/
unknown with evidence, as already specified in the plan. No broader experiment
or new admission condition is required. Reviewer changed no files or runtime.

The experiment producer accepts --pairs to select the retained MS031 preflight
through its committed entry point. Later production selects only the other
39 original rows; preflight outputs remain part of the same full matrix.
