# Hub snapshot dependency retry

Raw: `results/wk-20261012T032234Z/hub-snapshot-retry/`. [Key CSV](wk-20261012T032234Z-hub-snapshot-retry.csv).

Three pushed-rule scopes failed before compilation because their private source snapshots omitted `tools/kvm_guest.py`. The source-capture repair landed in `a1e4c4d02`, but the running watcher only recognized compiler C++ changes, `run.py` and `pipeline.py`; it skipped the repair to `hub_sources.py`. The retained watcher state records the three incomplete revisions. Their separately pushed analyses retain the actual import failures and no new verifier verdict.

The recorded old filter selects neither snapshot dependency; the repaired filter selects both `hub_sources.py` and `tools/kvm_guest.py`; watcher repairs themselves also trigger feedback. Eighteen host tests pass, covering source capture and pushed-event selection. This control starts zero compiler or KVM calls. Restarting the idle hub watcher preserves its cursor and incomplete queue; the sole whole-image controller remains running. Completed scoped verdicts and any full-image delta require their own saved KVM audits.

The idle watcher was restarted at 2026-10-12T08:08:05.594186+00:00 (PID 1215374 → 2042442). Its saved cursor and three incomplete revisions were unchanged at restart. Full controller 1990491 remained alive. `restart.json.gz` records the actual operation; subsequent scoped results remain pending.
