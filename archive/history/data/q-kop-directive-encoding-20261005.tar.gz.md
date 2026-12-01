# q-kop-directive-encoding-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-directive-encoding-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 458,752 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Nine compiler tests pass, including the reproduced failures, symbolic values,
> positive literal bindings, intrinsic lowering and all eleven pinned data
> headers. A fresh data-pass run on the canonical matching linked module emits
> byte-identical headers and an identical 4,615-row intrinsic manifest
> (2,344 RSP reads and 2,271 RSP writes) compared with retained C++ results.
> Raw compiler inputs, before/after failures and reports are in
> `results/q-kop-directive-encoding-20261005/`.

Recorded command/input/tool observations:

- `q-kop-directive-encoding-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-directive-encoding-20261005/after-0/opt.log`: 0.	Program arguments: opt -load-pass-plugin=results/q-kop-directive-encoding-20261005/p.so -passes=p-x86-koperation-data,verify -disable-output /dev/null
- `q-kop-directive-encoding-20261005/after-6/opt.log`: 0.	Program arguments: opt -load-pass-plugin=results/q-kop-directive-encoding-20261005/p.so -passes=p-x86-koperation-data,verify -disable-output /dev/null

Observed results (source statements, including failed attempts):

- `q-kop-directive-encoding-20261005/after-0/opt.log`: LLVM ERROR: unbound KOperation assembly: .zero 1
- `q-kop-directive-encoding-20261005/after-6/opt.log`: LLVM ERROR: unbound KOperation assembly: rdtsc
- `q-kop-directive-encoding-20261005/after-0/opcode-manifest.tsv`: rows=20
- `q-kop-directive-encoding-20261005/after-0/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `q-kop-directive-encoding-20261005/after-0/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `q-kop-directive-encoding-20261005.tar.gz:artifact-counts`: member_bytes=2081977
- `q-kop-directive-encoding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `q-kop-directive-encoding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 341 regular files and read 110 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- q-kop-directive-encoding-20261005/before-6/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-directive-encoding-20261005/before-6/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-7/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-directive-encoding-20261005/before-7/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-5/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-directive-encoding-20261005/before-5/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-directive-encoding-20261005/before-8/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-directive-encoding-20261005/before-8/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-directive-encoding-20261005.tar.gz.001.csv](q-kop-directive-encoding-20261005.tar.gz.001.csv), [q-kop-directive-encoding-20261005.tar.gz.002.csv](q-kop-directive-encoding-20261005.tar.gz.002.csv), [q-kop-directive-encoding-20261005.tar.gz.003.csv](q-kop-directive-encoding-20261005.tar.gz.003.csv).
