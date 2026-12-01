# rt-packet-registers-20261017-01

Recorded 2026-10-10 from `results/rt-packet-registers-20261017-01`. Run date 2026-10-17 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt packet registers 20261017 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-packet-registers-20261017-01/prepare/11677/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":19,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"pcpu_next_fit_region.bounded.group1","helper_calls":1,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":2,"checked_loop_branches":0,"function":"pcpu_next_fit_region.bounded.callback","helper_calls":0,"internal_callees":["pcpu_next_fit_region.bounded.step"],"internal_direct_calls":1,"machine_calls":3,"native_direct_calls":0,"unresolved_calls":0},{"arguments":5,"checked_loop_branches":0,"function":"pcpu_next_fit_region.bounded.
- `rt-packet-registers-20261017-01/prepare/14684/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":8,"functions":[{"arguments":2,"checked_loop_branches":0,"function":"name_to_int.bounded.group1","helper_calls":1,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":2,"checked_loop_branches":0,"function":"name_to_int.bounded.callback","helper_calls":0,"internal_callees":["name_to_int.bounded.step"],"internal_direct_calls":1,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":2,"checked_loop_branches":0,"function":"name_to_int.bounded.step","helper_calls":0,"internal_call
- `rt-packet-registers-20261017-01/baseline.json.gz`: [0].status=emitted
- `rt-packet-registers-20261017-01/baseline.json.gz`: [0].site.status=prepared
- `rt-packet-registers-20261017-01/baseline.json.gz`: [1].status=emitted
- `rt-packet-registers-20261017-01/prepare/14684/component/null-uses-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/packet-registers/tools/null.so", "-passes=ebpfos-checked-null-uses,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/packet-registers/prepare/14684/component/component-percpu-bounds-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/packet-registers/prepare/14684/component/component-null-uses-0.bc"], "rc": 0}
- `rt-packet-registers-20261017-01/prepare/14684/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/packet-registers/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/packet-registers/prepare/14684/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/packet-registers/prepare/14684/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 40 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-packet-registers-20261017-01/build.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-packet-registers-20261017-01/controls-host.json.gz: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [rt-packet-registers-20261017-01.001.csv](rt-packet-registers-20261017-01.001.csv).
