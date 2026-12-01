# p-protected-call-20261012.tar.gz

Recorded 2026-10-10 from `results/p-protected-call-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/protected-call-20261012.md](../../../experiments/p-asm-files/protected-call-20261012.md):

> Raw: `results/p-protected-call-20261012/` (retained as `results/p-protected-call-20261012.tar.gz`); key CSV. Native Linux 7.1.8 #10 runs separately from private L1 Linux 7.1.8 #11. Compiler/image/config hashes, commands, failed attempts and summary recovery are retained. Canonical IR/BTF/images were read in place.

Recorded command/input/tool observations:

- `p-protected-call-20261012/family/codegen.log`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-protected-call/family/lifted.bc -o /workspaces/repository/.build/p-protected-call/family/closure.o

Observed results (source statements, including failed attempts):

- `p-protected-call-20261012/compiler-controls-fixed/aggregate_escape-requirements.log.gz`: error: unlowered x86 assembly: exception opcode=CALL64pcrel32 type=3 data=3 fixup=.text:5; recovery register state requires binding in write_closure_driver
- `p-protected-call-20261012/compiler-controls-fixed/aggregate_escape.report.json`: functions[0].abi_failure=
- `p-protected-call-20261012/compiler-controls-fixed/aggregate_escape.report.json`: functions[0].decode_failure=
- `p-protected-call-20261012/load-controls-scc-run.log`: CONTROL,fault_skips_callee_irq_cleanup,rejected,22,"BPF_EXIT instruction in main prog cannot be used inside bpf_local_irq_save-ed region"
- `p-protected-call-20261012/publication.json`: file_sha256.tools/componentizer/plan/x86_ir_pass.cpp=5b53ee53c353a30f930773ffce4772ef94b6456dddaa8e413b04c0079693679d
- `p-protected-call-20261012/publication.json`: file_sha256.docs/lessons/generator-used-as-llvm-pass-plugin.md=0898ba482554bb5cd9e15c3d5c6ccf167a0bce36f8e5f933b97719fd4e11fa5a

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 236 regular files and read 163 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-protected-call-20261012/compiler-controls/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-20261012/compiler-controls-fixed/features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-protected-call-20261012.tar.gz.001.csv](p-protected-call-20261012.tar.gz.001.csv).
