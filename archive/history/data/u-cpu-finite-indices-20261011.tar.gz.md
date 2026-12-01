# u-cpu-finite-indices-20261011.tar.gz

Recorded 2026-10-10 from `results/u-cpu-finite-indices-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-finite-indices-20261011.md](../../archive/experiments/u-imports/cpu-finite-indices-20261011.md):

> Raw `results/u-cpu-finite-indices-20261011/` is compressed and retained;
> key data includes identities, every host
> verdict and final differential pair. All 33 paired compiler products match
> except `kop-bindings.so`; its two builds use the same frozen headers except
> this rule. LLVM verification passes all **40** existing/extended host cases,
> including nested unknown and out-of-object indices that still reject.
> The 31-node threshold limits compiler expansion; it changes no source loop
> or verifier budget. Each executed path performs one existing GS operation.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-finite-indices-20261011/diagnostics/host/source_select.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-finite-indices/rule-products/kop-bindings.so", "-passes=ebpfos-koperation-bindings,verify", ".build/u-cpu-finite-indices/host/source_select.bc", "-o", ".build/u-cpu-finite-indices/host/source_select-lower.bc"], "rc": 0}
- `u-cpu-finite-indices-20261011/diagnostics/host/nested_unknown.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-finite-indices/rule-products/kop-bindings.so", "-passes=ebpfos-koperation-bindings,verify", ".build/u-cpu-finite-indices/host/nested_unknown.bc", "-o", ".build/u-cpu-finite-indices/host/nested_unknown-lower.bc"], "rc": 0}
- `u-cpu-finite-indices-20261011/diagnostics/host/logical_sign.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-finite-indices/rule-products/kop-bindings.so", "-passes=ebpfos-koperation-bindings,verify", ".build/u-cpu-finite-indices/host/logical_sign.bc", "-o", ".build/u-cpu-finite-indices/host/logical_sign-lower.bc"], "rc": 0}
- `u-cpu-finite-indices-20261011/artifacts/control-first/prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-cpu-finite-indices-20261011/artifacts/control/prepare.log.gz`: IMPLICIT_INTEGER_RESULT_ABI functions=0
- `u-cpu-finite-indices-20261011/artifacts/control/prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 377 regular files and read 87 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-cpu-finite-indices-20261011/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-cpu-finite-indices-20261011.tar.gz.001.csv](u-cpu-finite-indices-20261011.tar.gz.001.csv).
