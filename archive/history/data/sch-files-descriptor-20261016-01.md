# sch-files-descriptor-20261016-01

Recorded 2026-10-10 from `results/sch-files-descriptor-20261016-01`. Run date 2026-10-16 (name); lane SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/implementation.md](../../../docs/implementation.md):

> | Lane | Model | Work | Oracle |
> |---|---|---|---|
> | SCH | assistant | Link scheduler source files in order: core.c, fair.c, rt.c, deadline.c, then the rest, using the existing compiler and RT linker. | All-file descriptor replay/CSVs: core85/331, fair16/87, rt5/42, deadline15/76; scheduler212/827,254 active together (+12 waits/syscalls after core+11). All22 remaining files replayed in order:364 preparations,108 distinct new offers,12 bind/96 refuse. Both KVM arms restore254;9,878 entry-byte checks and all complete workload blocks match. Individual hits/state differentials/costs unmeasured; no file complete. RT handoff: results/sch-files-descriptor-20261016-01/current-functions.json.gz. Core build removed; Lifted per-CPU NULL fix/CSVs: paired140 emitted objects,one new guard advances do_task_dead to its callback argument check;17 current-NULL replays gain0 links,all17 owner tables equal. Existing16 compiler controls pass. Active work moves to the measured per-CPU array index. P/SC native ABI/layout/dispatch and U/V typed storage/lifetime/extent work remain. |
> | WK | assistant (assistant model) | Whole-image batch: compile and verify every IR function on its own, cluster failures, derive closure-complete | `experiments/wk-whole-kernel/STATUS.md` (one page) and compressed per-function table |
> | U | Generic compiler rules, globals, storage and nullability | Unsized storage: compare zer [context excerpt ends]

Recorded command/input/tool observations:

- `sch-files-descriptor-20261016-01/topology/prepared/4328/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/plugins/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-files-descriptor-20261016-01/topology/prepared/4328/image.bc -o /workspaces/repository/.build/sch-files-descriptor-20261016-01/topology/prepared/4328/unit.bc
- `sch-files-descriptor-20261016-01/wait_bit/prepared/4194/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/plugins/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-files-descriptor-20261016-01/wait_bit/prepared/4194/image.bc -o /workspaces/repository/.build/sch-files-descriptor-20261016-01/wait_bit/prepared/4194/unit.bc
- `sch-files-descriptor-20261016-01/wait_bit/prepared/4190/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-files-descriptor-20261016-01/plugins/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-files-descriptor-20261016-01/wait_bit/prepared/4190/image.bc -o /workspaces/repository/.build/sch-files-descriptor-20261016-01/wait_bit/prepared/4190/unit.bc

Observed results (source statements, including failed attempts):

- `sch-files-descriptor-20261016-01/topology/prepared/4333/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":1,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"init_rootdomain","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":3,"unresolved_calls":0}],"source_modified":false}
- `sch-files-descriptor-20261016-01/topology/prepared/4346/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":2,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"sched_init_domains","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":2,"native_direct_calls":3,"unresolved_calls":0}],"source_modified":false}
- `sch-files-descriptor-20261016-01/current-functions.json.gz`: [0].status=emitted
- `sch-files-descriptor-20261016-01/current-functions.json.gz`: [0].site.status=prepared
- `sch-files-descriptor-20261016-01/current-functions.json.gz`: [1].status=emitted
- `sch-files-descriptor-20261016-01/cputime/prepared/3965/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":3,"functions":[{"arguments":3,"checked_loop_branches":0,"function":"task_cputime_adjusted","helper_calls":0,"internal_callees":["cputime_adjust"],"internal_direct_calls":1,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":4,"checked_loop_branches":0,"function":"cputime_adjust","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":2,"native_direct_calls":2,"unresolved_calls":0}],"source_modified":false}
- `sch-files-descriptor-20261016-01/cputime/prepared/3965/component/entry-sites.json.gz`: entries[0].status=prepared
- `sch-files-descriptor-20261016-01/cputime/prepared/3965/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/cputime/prepared/3965/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-files-descriptor-20261016-01/cputime/prepared/3965/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10,628 regular files and read 8,143 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-files-descriptor-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-files-descriptor-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-files-descriptor-20261016-01.001.csv](sch-files-descriptor-20261016-01.001.csv), [sch-files-descriptor-20261016-01.002.csv](sch-files-descriptor-20261016-01.002.csv), [sch-files-descriptor-20261016-01.003.csv](sch-files-descriptor-20261016-01.003.csv), [sch-files-descriptor-20261016-01.004.csv](sch-files-descriptor-20261016-01.004.csv), [sch-files-descriptor-20261016-01.005.csv](sch-files-descriptor-20261016-01.005.csv), [sch-files-descriptor-20261016-01.006.csv](sch-files-descriptor-20261016-01.006.csv), [sch-files-descriptor-20261016-01.007.csv](sch-files-descriptor-20261016-01.007.csv), [sch-files-descriptor-20261016-01.008.csv](sch-files-descriptor-20261016-01.008.csv), [sch-files-descriptor-20261016-01.009.csv](sch-files-descriptor-20261016-01.009.csv), [sch-files-descriptor-20261016-01.010.csv](sch-files-descriptor-20261016-01.010.csv), [sch-files-descriptor-20261016-01.011.csv](sch-files-descriptor-20261016-01.011.csv), [sch-files-descriptor-20261016-01.012.csv](sch-files-descriptor-20261016-01.012.csv), [sch-files-descriptor-20261016-01.013.csv](sch-files-descriptor-20261016-01.013.csv), [sch-files-descriptor-20261016-01.014.csv](sch-files-descriptor-20261016-01.014.csv), [sch-files-descriptor-20261016-01.015.csv](sch-files-descriptor-20261016-01.015.csv), [sch-files-descriptor-20261016-01.016.csv](sch-files-descriptor-20261016-01.016.csv), [sch-files-descriptor-20261016-01.017.csv](sch-files-descriptor-20261016-01.017.csv), [sch-files-descriptor-20261016-01.018.csv](sch-files-descriptor-20261016-01.018.csv), [sch-files-descriptor-20261016-01.019.csv](sch-files-descriptor-20261016-01.019.csv), [sch-files-descriptor-20261016-01.020.csv](sch-files-descriptor-20261016-01.020.csv), [sch-files-descriptor-20261016-01.021.csv](sch-files-descriptor-20261016-01.021.csv), [sch-files-descriptor-20261016-01.022.csv](sch-files-descriptor-20261016-01.022.csv), [sch-files-descriptor-20261016-01.023.csv](sch-files-descriptor-20261016-01.023.csv), [sch-files-descriptor-20261016-01.024.csv](sch-files-descriptor-20261016-01.024.csv), [sch-files-descriptor-20261016-01.025.csv](sch-files-descriptor-20261016-01.025.csv), [sch-files-descriptor-20261016-01.026.csv](sch-files-descriptor-20261016-01.026.csv), [sch-files-descriptor-20261016-01.027.csv](sch-files-descriptor-20261016-01.027.csv), [sch-files-descriptor-20261016-01.028.csv](sch-files-descriptor-20261016-01.028.csv).
