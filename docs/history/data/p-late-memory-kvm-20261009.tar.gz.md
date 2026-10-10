# p-late-memory-kvm-20261009.tar.gz

Recorded 2026-10-10 from `results/p-late-memory-kvm-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 729,088 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p late memory kvm 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-late-memory-kvm-20261009/p-late-arithmetic-kvm-20261009/admission-verifier.log`: processed 588 insns (limit 1000000) max_states_per_insn 3 total_states 24 peak_states 24 mark_read 0
- `p-late-memory-kvm-20261009/p-late-arithmetic-kvm-20261009/bpf-verifier.log`: processed 588 insns (limit 1000000) max_states_per_insn 3 total_states 24 peak_states 24 mark_read 0
- `p-late-memory-kvm-20261009/p-late-arithmetic-kvm-20261009/compiler-identity.json`: compiler_source.abi_debug_pass.cpp=d6a10c1de9650a7dab241854b1ff6203f51fc84b28d9b169e93e88281c11a157
- `p-late-memory-kvm-20261009/p-late-private-bits-kvm-20261009/compiler-identity.json`: compiler_source.plan/x86_ir_pass.cpp=cd4cbd8bb329b4d5c5dc8679e3d84d89b7454f9210e243b5a3ac5387e48258f3
- `p-late-memory-kvm-20261009/p-late-private-bits-kvm-20261009/compiler-identity.json`: compiler_source.sections/pass.cpp=8568c6a29887add3cefe8b8897c4be32bcd8f6a334d7e0f52a01c5442b18c8a3
- `p-late-memory-kvm-20261009/p-late-private-bits-kvm-20261009/compiler-identity.json`: compiler_source.static_calls/pass.cpp=05653f9c05298b30b65e28ad82358b51fa4034d5fa2aab4b65e45adff19a58f2

The extract contains 2,919 observation/field/table rows from 13 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 101 regular files and read 73 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-late-memory-kvm-20261009.tar.gz.001.csv](p-late-memory-kvm-20261009.tar.gz.001.csv).
