# rt-period-arrival-20261016-01

Recorded 2026-10-10 from `results/rt-period-arrival-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/linked281-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/linked281-readback.md):

> Raw source `results/rt-period-arrival-20261016-01/` retains the3KVM arms and current/baseline manifests. WK's `results/wk-sched-compiler-refresh-20261016T151203Z/sched/runtime281-readback/` retains compressed source extracts,4 exact named-verifier logs, actual arm tables and this executed reader. WK adds0 compiler/KVM/link/timing calls; canonical IR/BTF/images are not copied.

Recorded command/input/tool observations:

- `rt-period-arrival-20261016-01/prepare-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/source/experiments/rt-live/ondemand_prepare.py", "--manifest", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/manifest.json.gz", "--units", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/units", "--source-btf", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/source-image", "--image", "/workspaces/repository/results/rt-rebind-20261016-01/execution-image/v
- `rt-period-arrival-20261016-01/prepare-command.json.gz`: {"requested": 1, "emitted": 0, "compiled": 0, "native": 1}
- `rt-period-arrival-20261016-01/build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/source/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/merged.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o", "--authori

Observed results (source statements, including failed attempts):

- `rt-period-arrival-20261016-01/before-reader.log.gz`: assert summary['errors'] == summary['cold_failures'] == 0
- `rt-period-arrival-20261016-01/kvm/failure/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `rt-period-arrival-20261016-01/retirement.json.gz`: retained_count=847
- `rt-period-arrival-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-period-arrival-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-period-arrival-20261016-01/prepare/4090/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":3,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"replenish_dl_new_period","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":3,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `rt-period-arrival-20261016-01/prepare/4090/component/entry-sites.json.gz`: refused[0].status=no_entry_trace_site
- `rt-period-arrival-20261016-01/prepare/4090/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/prepare/4090/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/period-arrival/prepare/4090/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,611 regular files and read 1,311 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-period-arrival-20261016-01/prepare-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-period-arrival-20261016-01/build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-period-arrival-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-period-arrival-20261016-01/kvm/failure/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-period-arrival-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-period-arrival-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-period-arrival-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-period-arrival-20261016-01/kvm/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-period-arrival-20261016-01.001.csv](rt-period-arrival-20261016-01.001.csv), [rt-period-arrival-20261016-01.002.csv](rt-period-arrival-20261016-01.002.csv), [rt-period-arrival-20261016-01.003.csv](rt-period-arrival-20261016-01.003.csv), [rt-period-arrival-20261016-01.004.csv](rt-period-arrival-20261016-01.004.csv), [rt-period-arrival-20261016-01.005.csv](rt-period-arrival-20261016-01.005.csv), [rt-period-arrival-20261016-01.006.csv](rt-period-arrival-20261016-01.006.csv), [rt-period-arrival-20261016-01.007.csv](rt-period-arrival-20261016-01.007.csv).
