# rt-busybox-arrivals-20261016-01

Recorded 2026-10-10 from `results/rt-busybox-arrivals-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/busybox-arrivals-analysis.md](../../../experiments/rt-live/busybox-arrivals-analysis.md):

> Raw:`results/rt-busybox-arrivals-20261016-01/`. Three fresh four-vCPU/2GB KVM
> boots run original native Linux separately, normal switching, and forced
> workload failure on the same retained RT image. Both compiled arms independently
> admit281, first publish279 residents then the two accepted arrivals together,
> reach281 active together and restore281 through two journals. Two other offered
> names fail loading; cold-link/controller errors0. All279 duplicate resident
> observations preserve the prior bindings. **All4,484 entry-byte checks match**
> selected direct targets, invalid/stale preparation preservation and native
> restoration. Arms,
> switch points, journals,
> entry checks.

Recorded command/input/tool observations:

- `rt-busybox-arrivals-20261016-01/prepare-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/source/experiments/rt-live/ondemand_prepare.py", "--manifest", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/manifest.json.gz", "--units", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/units", "--source-btf", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/source-image", "--image", "/workspaces/repository/results/rt-rebind-20261016-01/executi
- `rt-busybox-arrivals-20261016-01/prepare-command.json.gz`: {"requested": 9, "emitted": 4, "compiled": 0, "native": 5}
- `rt-busybox-arrivals-20261016-01/build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/source/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/merged.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o", "--a

Observed results (source statements, including failed attempts):

- `rt-busybox-arrivals-20261016-01/kvm/failure/controller.log.gz`: libbpf: prog '__wk_load_component': BPF program load failed: -ENOENT
- `rt-busybox-arrivals-20261016-01/kvm/failure/controller.log.gz`: libbpf: prog '__wk_load_component': failed to load: -ENOENT
- `rt-busybox-arrivals-20261016-01/retirement.json.gz`: retained_count=847
- `rt-busybox-arrivals-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-busybox-arrivals-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-busybox-arrivals-20261016-01/prepare/13089/component/null-uses-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/tools/null.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/prepare/13089/component/component-percpu-bounds-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/prepare/13089/component/component-null-uses-0.bc"], "rc": 0}
- `rt-busybox-arrivals-20261016-01/prepare/13089/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":6,"functions":[{"arguments":3,"checked_loop_branches":0,"function":"may_create_dentry","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":6,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `rt-busybox-arrivals-20261016-01/prepare/13089/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/prepare/13089/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/busybox-arrivals/prepare/13089/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,846 regular files and read 1,502 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-arrivals-20261016-01/prepare-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-busybox-arrivals-20261016-01/build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-busybox-arrivals-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-arrivals-20261016-01/kvm/failure/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-arrivals-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-arrivals-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-arrivals-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-arrivals-20261016-01/kvm/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-arrivals-20261016-01.001.csv](rt-busybox-arrivals-20261016-01.001.csv), [rt-busybox-arrivals-20261016-01.002.csv](rt-busybox-arrivals-20261016-01.002.csv), [rt-busybox-arrivals-20261016-01.003.csv](rt-busybox-arrivals-20261016-01.003.csv), [rt-busybox-arrivals-20261016-01.004.csv](rt-busybox-arrivals-20261016-01.004.csv), [rt-busybox-arrivals-20261016-01.005.csv](rt-busybox-arrivals-20261016-01.005.csv), [rt-busybox-arrivals-20261016-01.006.csv](rt-busybox-arrivals-20261016-01.006.csv), [rt-busybox-arrivals-20261016-01.007.csv](rt-busybox-arrivals-20261016-01.007.csv).
