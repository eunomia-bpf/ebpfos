# sch-boundary-joins-20261016-06

Recorded 2026-10-10 from `results/sch-boundary-joins-20261016-06`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/boundary-provider-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/boundary-provider-readback.md):

> Primary ea153492e,raw `results/sch-boundary-joins-20261016-06/`,retains actual frozen callback-identity compiler bundle and inputs,all50 compiled-only providers,279 verified-entry triples and full KVM logs. Image20746965c34b(vmlinux),Linux7.1.8 build6,LLVM18/BPFv4,historical2048-versus-upstream256 scope remains unchanged. SCH retired its owned build after archives passed readback;actual raw remains.

Recorded command/input/tool observations:

- `sch-boundary-joins-20261016-06/before/4328/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-boundary-joins-20261016-06/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-boundary-joins-20261016-06/before/4328/image.bc -o /workspaces/repository/.build/sch-boundary-joins-20261016-06/before/4328/unit.bc
- `sch-boundary-joins-20261016-06/before/4085/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-boundary-joins-20261016-06/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-boundary-joins-20261016-06/before/4085/image.bc -o /workspaces/repository/.build/sch-boundary-joins-20261016-06/before/4085/unit.bc
- `sch-boundary-joins-20261016-06/before/4156/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-boundary-joins-20261016-06/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-boundary-joins-20261016-06/before/4156/image.bc -o /workspaces/repository/.build/sch-boundary-joins-20261016-06/before/4156/unit.bc

Observed results (source statements, including failed attempts):

- `sch-boundary-joins-20261016-06/kvm.log.gz`: {"arm": "compiled", "rc": 0, "linked_in_place": 279, "kernel_sched": 237, "peak_active": 279, "waves": 2, "admitted": 279, "load_failures": 11, "cold_failures": 0, "duplicate_observations": 0, "rolled_back": 279, "errors": 0, "workload_ok": true, "injected_failure": false, "new_timing_samples": 0}
- `sch-boundary-joins-20261016-06/kvm.log.gz`: {"arm": "failure", "rc": 0, "linked_in_place": 279, "kernel_sched": 237, "peak_active": 279, "waves": 2, "admitted": 279, "load_failures": 11, "cold_failures": 0, "duplicate_observations": 0, "rolled_back": 279, "errors": 0, "workload_ok": false, "injected_failure": true, "new_timing_samples": 0}
- `sch-boundary-joins-20261016-06/source-members.json.gz`: [0].status=retained
- `sch-boundary-joins-20261016-06/source-members.json.gz`: [1].status=retained
- `sch-boundary-joins-20261016-06/source-members.json.gz`: [2].status=retained
- `sch-boundary-joins-20261016-06/final/4204/component/null-uses-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-boundary-joins-20261016-06/null-after.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/sch-boundary-joins-20261016-06/final/4204/component/component-percpu-bounds-0.bc", "-o", "/workspaces/repository/.build/sch-boundary-joins-20261016-06/final/4204/component/component-null-uses-0.bc"], "rc": 0}
- `sch-boundary-joins-20261016-06/final/4204/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":12,"functions":[{"arguments":2,"checked_loop_branches":1,"function":"wait_for_common_io","helper_calls":0,"internal_callees":["__finish_swait"],"internal_direct_calls":1,"machine_calls":6,"native_direct_calls":6,"unresolved_calls":0},{"arguments":2,"checked_loop_branches":0,"function":"__finish_swait","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":7,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `sch-boundary-joins-20261016-06/final/4204/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-boundary-joins-20261016-06/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-boundary-joins-20261016-06/final/4204/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-boundary-joins-20261016-06/final/4204/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,175 regular files and read 2,816 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-boundary-joins-20261016-06/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-boundary-joins-20261016-06/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-boundary-joins-20261016-06/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-boundary-joins-20261016-06/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-boundary-joins-20261016-06/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-boundary-joins-20261016-06/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sch-boundary-joins-20261016-06.001.csv](sch-boundary-joins-20261016-06.001.csv), [sch-boundary-joins-20261016-06.002.csv](sch-boundary-joins-20261016-06.002.csv), [sch-boundary-joins-20261016-06.003.csv](sch-boundary-joins-20261016-06.003.csv), [sch-boundary-joins-20261016-06.004.csv](sch-boundary-joins-20261016-06.004.csv), [sch-boundary-joins-20261016-06.005.csv](sch-boundary-joins-20261016-06.005.csv), [sch-boundary-joins-20261016-06.006.csv](sch-boundary-joins-20261016-06.006.csv), [sch-boundary-joins-20261016-06.007.csv](sch-boundary-joins-20261016-06.007.csv), [sch-boundary-joins-20261016-06.008.csv](sch-boundary-joins-20261016-06.008.csv), [sch-boundary-joins-20261016-06.009.csv](sch-boundary-joins-20261016-06.009.csv).
