# v-type-closures-2d3e88d-20261006.tar.gz

Recorded 2026-10-10 from `results/v-type-closures-2d3e88d-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 39,501,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw evidence: `results/v-type-closures-2d3e88d-20261006.tar.gz`, including
> source/final closure graphs, original and lowered IR, object/disassembly,
> source fixtures, commands, stock verifier log, both full guest logs,
> per-function outcomes and failed controls. The image, config, compiler
> header and image-release verifier source are retained to identify execution.
> Image SHA256:
> `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
> BPF object SHA256:
> `d245171781eb3fe8b7a0268da94f706d62098e95a689979db64405d3ee5e17cf`.
> The archive payload manifest is checked before expanded results are retired.
> Archive SHA256:
> `e3ac9c8e6ef0b6e90a8100d0729545f4f34ff049bd28c0ba848e53475c5fdeed`
> (83 checked payload files, 39,496,616 compressed bytes).

Recorded command/input/tool observations:

- `v-type-closures-2d3e88d-20261006/compiler.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `v-type-closures-2d3e88d-20261006/development/native-fentry-attribute.log`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-type-closures/final.bc -o /workspaces/repository/.build/v-type-closures/closure.o
- `v-type-closures-2d3e88d-20261006/development/unsupported-bit-update.log`: 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-type-closures/closure_asm.so -passes=v-closure-asm,verify /workspaces/repository/.build/v-type-closures/closure.bc -o /workspaces/repository/.build/v-type-closures/closure-bpf.bc

Observed results (source statements, including failed attempts):

- `v-type-closures-2d3e88d-20261006/development/bit-barrier-control/bpf-kvm.log`: libbpf: prog 'list_closure_driver': BPF program load failed: -EINVAL
- `v-type-closures-2d3e88d-20261006/development/bit-barrier-control/bpf-kvm.log`: libbpf: prog 'list_closure_driver': failed to load: -EINVAL
- `v-type-closures-2d3e88d-20261006/closure.tsv`: rows=3
- `v-type-closures-2d3e88d-20261006/closure.tsv`: counts.kind.definition=2
- `v-type-closures-2d3e88d-20261006/closure.tsv`: counts.kind.inline_assembly=1
- `v-type-closures-2d3e88d-20261006.tar.gz:artifact-counts`: member_bytes=78524567
- `v-type-closures-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3
- `v-type-closures-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-type-closures-2d3e88d-20261006/type-sizes.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-closures-2d3e88d-20261006.tar.gz.001.csv](v-type-closures-2d3e88d-20261006.tar.gz.001.csv).
