# q-kop-cache-intrinsics-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-cache-intrinsics-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 1,282,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The first guest attempt passed verification but stopped before execution:
> the old byte counter counted CLFLUSHOPT's embedded CLFLUSH suffix as another
> CLFLUSH. The counter now consumes complete longest matches. That raw failed
> attempt is retained alongside the passing run in
> `results/q-kop-cache-intrinsics-20261005/`. The unchanged image SHA-256 is
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
> Linux 7.1.8+, compiler LLVM 18.1.3.

Recorded command/input/tool observations:

- `q-kop-cache-intrinsics-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-cache-intrinsics-20261005/before-codegen.log`: 0.	Program arguments: llc -march=bpf -O2 -filetype=obj results/q-kop-cache-intrinsics-20261005/before.bc -o results/q-kop-cache-intrinsics-20261005/before.o
- `q-kop-cache-intrinsics-20261005/guest-overlap-failure.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-cache-intrinsics-20261005/before-codegen.log`: LLVM ERROR: Cannot select: intrinsic %llvm.x86.clwb
- `q-kop-cache-intrinsics-20261005/before-test.log`: FAIL: test_cache_intrinsics_bind_the_original_pointer (__main__.DataTest.test_cache_intrinsics_bind_the_original_pointer)
- `q-kop-cache-intrinsics-20261005/before-codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/q-kop-cache-intrinsics-20261005/before.bc'.
- `q-kop-cache-intrinsics-20261005/before-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@intrinsic_fixture'
- `q-kop-cache-intrinsics-20261005.tar.gz:artifact-counts`: member_bytes=19573054
- `q-kop-cache-intrinsics-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `q-kop-cache-intrinsics-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 8,051 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 53 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-cache-intrinsics-20261005/after-ready.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-cache-intrinsics-20261005/before-ready.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-cache-intrinsics-20261005.tar.gz.001.csv](q-kop-cache-intrinsics-20261005.tar.gz.001.csv).
