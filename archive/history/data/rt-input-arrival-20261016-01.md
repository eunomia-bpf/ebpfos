# rt-input-arrival-20261016-01

Recorded 2026-10-10 from `results/rt-input-arrival-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/runtime-arrival-readback.md](../../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/runtime-arrival-readback.md):

> Primary RT source5948cbc1a,raw `results/rt-input-arrival-20261016-01/`,retains three4CPU/2GiB KVM boots(native/normal/failure),the actual source/producer and guest logs. The native source image is2c41a879a1ea,with SCH581e444ce tools and the historical2048-subprogram limit;WK180014 compiler a3dabadab/image56dee84a9d81 differs. No causal compiler delta is inferred. Previously linked has_pid_permissions remains its separately verified graph,despite this WK census's newer rejection.

Recorded command/input/tool observations:

- `rt-input-arrival-20261016-01/prepare-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/source/experiments/rt-live/ondemand_prepare.py", "--manifest", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/manifest.json.gz", "--units", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/units", "--source-btf", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/source-image", "--image", "/workspaces/repository/results/rt-rebind-20261016-01/execution-image/vmlinu
- `rt-input-arrival-20261016-01/prepare-command.json.gz`: {"requested": 1, "emitted": 1, "compiled": 0, "native": 0}
- `rt-input-arrival-20261016-01/build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/source/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/merged.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o", "--authority-

Observed results (source statements, including failed attempts):

- `rt-input-arrival-20261016-01/kvm/failure/controller.log.gz`: libbpf: prog '__wk_load_component': BPF program load failed: -EINVAL
- `rt-input-arrival-20261016-01/kvm/failure/controller.log.gz`: libbpf: prog '__wk_load_component': failed to load: -EINVAL
- `rt-input-arrival-20261016-01/retirement.json.gz`: retained_count=847
- `rt-input-arrival-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-input-arrival-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-input-arrival-20261016-01/prepare/19176/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":1,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"i8042_command","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":3,"unresolved_calls":0}],"source_modified":false}
- `rt-input-arrival-20261016-01/prepare/19176/component/entry-sites.json.gz`: entries[0].status=prepared
- `rt-input-arrival-20261016-01/prepare/19176/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/prepare/19176/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/input-arrival/prepare/19176/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,594 regular files and read 1,306 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-input-arrival-20261016-01/prepare-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-input-arrival-20261016-01/build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-input-arrival-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-input-arrival-20261016-01/kvm/failure/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-input-arrival-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-input-arrival-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-input-arrival-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-input-arrival-20261016-01/kvm/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-input-arrival-20261016-01.001.csv](rt-input-arrival-20261016-01.001.csv), [rt-input-arrival-20261016-01.002.csv](rt-input-arrival-20261016-01.002.csv), [rt-input-arrival-20261016-01.003.csv](rt-input-arrival-20261016-01.003.csv), [rt-input-arrival-20261016-01.004.csv](rt-input-arrival-20261016-01.004.csv), [rt-input-arrival-20261016-01.005.csv](rt-input-arrival-20261016-01.005.csv), [rt-input-arrival-20261016-01.006.csv](rt-input-arrival-20261016-01.006.csv), [rt-input-arrival-20261016-01.007.csv](rt-input-arrival-20261016-01.007.csv).
