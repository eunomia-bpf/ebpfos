# sc-operation-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-operation-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/operation-effects.md](../../archive/experiments/sc-static-calls/operation-effects.md):

> Raw: `results/sc-operation-effects-20261010/` (`withdrawn.patch`,
> `descriptors.cpp`, `descriptors.csv`, `saved-preparation.log`, `compiler.txt`,
> `command.json`), retained as `results/sc-operation-effects-20261010.tar.gz`
> after publication. Thirteen key facts.

Recorded command/input/tool observations:

- `sc-operation-effects-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-operation-effects-20261010/saved-preparation.log`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T035509Z/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T035509Z/asm-files.so", "-passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify", "/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc", "-o", "/workspaces/repository/.build/wk-whole-kernel/20261010T035509Z/assembly.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](sc-operation-effects-20261010.tar.gz.001.csv) records operation-descriptor lookups and a saved whole-kernel preparation command used to examine candidate memory effects. The linked experiment analysis withdrew the proposed product edits because a memory-operand annotation did not describe all call effects. The saved preparation exit is a host diagnostic; the descriptor observations establish no current admission gain or guest execution.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-operation-effects-20261010/descriptors.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-operation-effects-20261010.tar.gz.001.csv](sc-operation-effects-20261010.tar.gz.001.csv).
