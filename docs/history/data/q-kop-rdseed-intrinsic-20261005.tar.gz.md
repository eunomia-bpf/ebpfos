# q-kop-rdseed-intrinsic-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-rdseed-intrinsic-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 311,296 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Raw compiler inputs, builds, failures, tests, canonical data and guest log:
> `results/q-kop-rdseed-intrinsic-20261005/`. Unchanged Linux 7.1.8+ image SHA-256:
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
> compiler LLVM 18.1.3. These are compiled fixture executions, not composed
> BusyBox source roots.

Recorded command/input/tool observations:

- `q-kop-rdseed-intrinsic-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-rdseed-intrinsic-20261005/before-codegen.log`: 0.	Program arguments: llc -march=bpf -O2 -filetype=obj results/q-kop-rdseed-intrinsic-20261005/before.bc -o results/q-kop-rdseed-intrinsic-20261005/before.o
- `q-kop-rdseed-intrinsic-20261005/kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-rdseed-intrinsic-20261005/before-codegen.log`: LLVM ERROR: Do not know how to promote this operator!
- `q-kop-rdseed-intrinsic-20261005/before-test.log`: FAIL: test_rdseed64_intrinsic_preserves_value_and_success (__main__.DataTest.test_rdseed64_intrinsic_preserves_value_and_success)
- `q-kop-rdseed-intrinsic-20261005/before-codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/q-kop-rdseed-intrinsic-20261005/before.bc'.
- `q-kop-rdseed-intrinsic-20261005/before-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@intrinsic_fixture'
- `q-kop-rdseed-intrinsic-20261005/kvm/guest.log`: processed 2 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `q-kop-rdseed-intrinsic-20261005/kvm/guest.log`: INTRINSIC_PASS executions=64
- `q-kop-rdseed-intrinsic-20261005/before-table.tsv`: rows=0

The extract contains 9,997 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 63 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- q-kop-rdseed-intrinsic-20261005/canonical-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-rdseed-intrinsic-20261005/kvm/data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-rdseed-intrinsic-20261005.tar.gz.001.csv](q-kop-rdseed-intrinsic-20261005.tar.gz.001.csv), [q-kop-rdseed-intrinsic-20261005.tar.gz.002.csv](q-kop-rdseed-intrinsic-20261005.tar.gz.002.csv).
