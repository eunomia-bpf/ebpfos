# q-kop-intrinsic-binding-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-intrinsic-binding-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 1,269,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Seven host tests pass, including agreement between preflight and lowering.
> The previous compiler fails BPF instruction selection for a C fixture with
> these intrinsic calls (`LLVM ERROR: Do not know how to promote this operator!`).
> The new compiler lowers its four sites with `changed=4 unmapped=0`, and
> the resulting object passes the stock verifier. A real four-vCPU KVM run
> executes it 64 times (16 per CPU); timestamps are ordered between native
> before/after reads, AUX matches the pinned CPU's native RDTSCP, and JIT bytes
> match the generated PAUSE, RDTSC (two sites), and RDTSCP sequences. This is
> compiled fixture execution, not a BusyBox source root or composed workload.
> The unchanged Linux 7.1.8+ image has SHA-256
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
> compiler LLVM 18.1.3. Raw builds, failures, data, tests and guest output:
> `results/q-kop-intrinsic-binding-20261005/`.

Recorded command/input/tool observations:

- `q-kop-intrinsic-binding-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-intrinsic-binding-20261005/before-codegen.log`: 0.	Program arguments: llc -march=bpf -O2 -filetype=obj results/q-kop-intrinsic-binding-20261005/before.bc -o results/q-kop-intrinsic-binding-20261005/before.o
- `q-kop-intrinsic-binding-20261005/kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-intrinsic-binding-20261005/before-codegen.log`: LLVM ERROR: Do not know how to promote this operator!
- `q-kop-intrinsic-binding-20261005/kvm-first-build-failure.log`: /workspaces/repository/experiments/p-planner/kop-opcodes/intrinsic-fixture.c:4:10: fatal error: 'bpf/bpf_helpers.h' file not found
- `q-kop-intrinsic-binding-20261005/before-codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/q-kop-intrinsic-binding-20261005/before.bc'.
- `q-kop-intrinsic-binding-20261005/before-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@intrinsic_fixture'
- `q-kop-intrinsic-binding-20261005.tar.gz:artifact-counts`: member_bytes=19536114
- `q-kop-intrinsic-binding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `q-kop-intrinsic-binding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 8,043 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 54 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-intrinsic-binding-20261005/after-ready.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-intrinsic-binding-20261005/before-ready.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-intrinsic-binding-20261005.tar.gz.001.csv](q-kop-intrinsic-binding-20261005.tar.gz.001.csv).
