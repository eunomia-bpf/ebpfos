# sch-body-providers-20261016-01

Recorded 2026-10-10 from `results/sch-body-providers-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/body-providers-20261016/analysis.md](../../archive/experiments/sch-file-link/body-providers-20261016/analysis.md):

> Raw evidence is `results/sch-body-providers-20261016-01/`: commands, source
> members, preparation logs, verifier logs and `kvm/{compiled,failure}` receipts.
> The existing execution image is
> `results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
> LLVM18.1.3, BPFv4,7369 original registered IDs, vmlinux SHA256
> `20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
> It retains the historical2048 subprogram cap and is **not** the
> pristine stock256 configuration. This is a focused159-original source check
> and307-entry guest offer, never a whole-image batch. No budgets are changed.

Recorded command/input/tool observations:

- `sch-body-providers-20261016-01/before/3945/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-body-providers-20261016-01/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-body-providers-20261016-01/before/3945/image.bc -o /workspaces/repository/.build/sch-body-providers-20261016-01/before/3945/unit.bc
- `sch-body-providers-20261016-01/before/3926/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-body-providers-20261016-01/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-body-providers-20261016-01/before/3926/image.bc -o /workspaces/repository/.build/sch-body-providers-20261016-01/before/3926/unit.bc
- `sch-body-providers-20261016-01/after/3945/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-body-providers-20261016-01/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-body-providers-20261016-01/after/3945/image.bc -o /workspaces/repository/.build/sch-body-providers-20261016-01/after/3945/unit.bc

Observed results (source statements, including failed attempts):

- `sch-body-providers-20261016-01/kvm.log.gz`: {"arm": "compiled", "rc": 0, "linked_in_place": 278, "kernel_sched": 236, "peak_active": 278, "waves": 2, "admitted": 278, "load_failures": 29, "cold_failures": 0, "duplicate_observations": 0, "rolled_back": 278, "errors": 0, "workload_ok": true, "injected_failure": false, "new_timing_samples": 0}
- `sch-body-providers-20261016-01/kvm.log.gz`: {"arm": "failure", "rc": 0, "linked_in_place": 278, "kernel_sched": 236, "peak_active": 278, "waves": 2, "admitted": 278, "load_failures": 29, "cold_failures": 0, "duplicate_observations": 0, "rolled_back": 278, "errors": 0, "workload_ok": false, "injected_failure": true, "new_timing_samples": 0}
- `sch-body-providers-20261016-01/current-functions.json.gz`: [0].status=emitted
- `sch-body-providers-20261016-01/current-functions.json.gz`: [0].site.status=prepared
- `sch-body-providers-20261016-01/current-functions.json.gz`: [1].status=emitted
- `sch-body-providers-20261016-01/entry42/3713/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":1,"functions":[{"arguments":4,"checked_loop_branches":0,"function":"__bpf_trace_sched_dl_update_tp","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `sch-body-providers-20261016-01/entry42/3713/component/entry-sites.json.gz`: refused[0].status=emitted_native_contract_argument_0
- `sch-body-providers-20261016-01/entry42/3713/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/sch-body-providers-20261016-01/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/sch-body-providers-20261016-01/entry42/3713/component/private-library-0.bc", "-o", "/workspaces/repository/.build/sch-body-providers-20261016-01/entry42/3713/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10,188 regular files and read 7,541 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-body-providers-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-body-providers-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-body-providers-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-body-providers-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-body-providers-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-body-providers-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sch-body-providers-20261016-01.001.csv](sch-body-providers-20261016-01.001.csv), [sch-body-providers-20261016-01.002.csv](sch-body-providers-20261016-01.002.csv), [sch-body-providers-20261016-01.003.csv](sch-body-providers-20261016-01.003.csv), [sch-body-providers-20261016-01.004.csv](sch-body-providers-20261016-01.004.csv), [sch-body-providers-20261016-01.005.csv](sch-body-providers-20261016-01.005.csv), [sch-body-providers-20261016-01.006.csv](sch-body-providers-20261016-01.006.csv), [sch-body-providers-20261016-01.007.csv](sch-body-providers-20261016-01.007.csv), [sch-body-providers-20261016-01.008.csv](sch-body-providers-20261016-01.008.csv), [sch-body-providers-20261016-01.009.csv](sch-body-providers-20261016-01.009.csv), [sch-body-providers-20261016-01.010.csv](sch-body-providers-20261016-01.010.csv), [sch-body-providers-20261016-01.011.csv](sch-body-providers-20261016-01.011.csv), [sch-body-providers-20261016-01.012.csv](sch-body-providers-20261016-01.012.csv), [sch-body-providers-20261016-01.013.csv](sch-body-providers-20261016-01.013.csv), [sch-body-providers-20261016-01.014.csv](sch-body-providers-20261016-01.014.csv), [sch-body-providers-20261016-01.015.csv](sch-body-providers-20261016-01.015.csv), [sch-body-providers-20261016-01.016.csv](sch-body-providers-20261016-01.016.csv), [sch-body-providers-20261016-01.017.csv](sch-body-providers-20261016-01.017.csv).
