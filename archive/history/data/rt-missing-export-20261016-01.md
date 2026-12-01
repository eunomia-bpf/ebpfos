# rt-missing-export-20261016-01

Recorded 2026-10-10 from `results/rt-missing-export-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/missing-export-analysis.md](../../../experiments/rt-live/missing-export-analysis.md):

> Raw:`results/rt-missing-export-20261016-01/`. A first four-vCPU/2GB KVM boot
> with the frozen preceding controller reproduces the bug. All278 initial source
> entries verify and link. A real admitted sched_domains_mutex_lock graph, offered
> under the resident sched_domains_mutex_unlock name, independently loads but has
> no requested BTF export. It returns ENOENT without any resolver request. A second,
> unchanged entity_eligible graph copy verifies and resolves; the controller still
> records errors1, applies0 updates, exits1 and restores278. All834 entry checks
> pass. Its39 complete BusyBox blocks match the later separate native oracle;
> 362 partial bytes receive no credit. This is an expected controller failure,
> not a failed source differential. Before,
> before workload.

Recorded command/input/tool observations:

- `rt-missing-export-20261016-01/before-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/missing-export/before-source/experiments/rt-live/ondemand_run.py", "--work", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/missing-export/before-runtime", "--out", "/workspaces/repository/results/rt-missing-export-20261016-01/before", "--native-image", "/workspaces/repository/results/rt-rebind-20261016-01/execution-image/bzImage", "--image", "/workspaces/repository/results/rt-rebind-20261016-01/execution-image/bzImage", "--controller", "/wor
- `rt-missing-export-20261016-01/before-command.json.gz`: {"arm": "compiled", "rc": 1, "linked_in_place": 278, "kernel_sched": 236, "peak_active": 278, "waves": 1, "admitted": 278, "load_failures": 0, "retained_residents": 0, "cold_failures": 0, "offered_cold_failures": 0, "duplicate_observations": 276, "rolled_back": 278, "errors": 1, "workload_ok": false, "injected_failure": false, "update_attempts": 2, "update_admitted": 1, "update_load_failures": 0, "update_cold_failures": 1, "updates_applied": 0, "new_timing_samples": 0}
- `rt-missing-export-20261016-01/before-command.json.gz`: Traceback (most recent call last):

Observed results (source statements, including failed attempts):

- `rt-missing-export-20261016-01/before-command.json.gz`: {"arm": "compiled", "rc": 1, "linked_in_place": 278, "kernel_sched": 236, "peak_active": 278, "waves": 1, "admitted": 278, "load_failures": 0, "retained_residents": 0, "cold_failures": 0, "offered_cold_failures": 0, "duplicate_observations": 276, "rolled_back": 278, "errors": 1, "workload_ok": false, "injected_failure": false, "update_attempts": 2, "update_admitted": 1, "update_load_failures": 0, "update_cold_failures": 1, "updates_applied": 0, "new_timing_samples": 0}
- `rt-missing-export-20261016-01/before-command.json.gz`: if rc:raise RuntimeError(arm+' linker failed; retain raw diagnostics')
- `rt-missing-export-20261016-01/retirement.json.gz`: retained_count=838
- `rt-missing-export-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-missing-export-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-missing-export-20261016-01/kvm/native/summary.json.gz`: update_admitted=0
- `rt-missing-export-20261016-01/kvm/native/summary.json.gz`: update_load_failures=0
- `rt-missing-export-20261016-01/kvm/native/summary.json.gz`: update_cold_failures=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,164 regular files and read 1,760 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-missing-export-20261016-01/before-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-missing-export-20261016-01/before-build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-missing-export-20261016-01/build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-missing-export-20261016-01/before/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-missing-export-20261016-01/before/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-missing-export-20261016-01/before/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-missing-export-20261016-01/before/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-missing-export-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

19 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-missing-export-20261016-01.001.csv](rt-missing-export-20261016-01.001.csv), [rt-missing-export-20261016-01.002.csv](rt-missing-export-20261016-01.002.csv), [rt-missing-export-20261016-01.003.csv](rt-missing-export-20261016-01.003.csv), [rt-missing-export-20261016-01.004.csv](rt-missing-export-20261016-01.004.csv), [rt-missing-export-20261016-01.005.csv](rt-missing-export-20261016-01.005.csv), [rt-missing-export-20261016-01.006.csv](rt-missing-export-20261016-01.006.csv), [rt-missing-export-20261016-01.007.csv](rt-missing-export-20261016-01.007.csv), [rt-missing-export-20261016-01.008.csv](rt-missing-export-20261016-01.008.csv), [rt-missing-export-20261016-01.009.csv](rt-missing-export-20261016-01.009.csv), [rt-missing-export-20261016-01.010.csv](rt-missing-export-20261016-01.010.csv).
