# q-kop-register-width-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-register-width-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 262,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> All six host tests pass. A fresh data pass over the canonical linked module
> produced all fourteen outputs byte-identically to the previous driver run,
> including eleven C headers and 4,615 intrinsic-site records (all i64, none
> lowered). Raw reproduction, tests, compiler sources and output comparison:
> `results/q-kop-register-width-20261005/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-kop-register-width-20261005/before-tests.log`: FAIL: test_register_intrinsic_width_cannot_borrow_64_bit_encoding (__main__.DataTest.test_register_intrinsic_width_cannot_borrow_64_bit_encoding) (intrinsic='llvm.read_register.i32')
- `q-kop-register-width-20261005/before-tests.log`: AssertionError: 'MOV64rr' != ''
- `q-kop-register-width-20261005/canonical-data/opcode-manifest.tsv`: rows=21
- `q-kop-register-width-20261005/canonical-data/intrinsic-opcodes.tsv`: rows=4615
- `q-kop-register-width-20261005/canonical-data/intrinsic-opcodes.tsv`: counts.mc_opcode.MOV64rr=4615
- `q-kop-register-width-20261005/before-tests.log`: FAIL: test_register_intrinsic_width_cannot_borrow_64_bit_encoding (__main__.DataTest.test_register_intrinsic_width_cannot_borrow_64_bit_encoding) (intrinsic='llvm.read_register.i128')
- `q-kop-register-width-20261005/before-tests.log`: FAIL: test_register_intrinsic_width_cannot_borrow_64_bit_encoding (__main__.DataTest.test_register_intrinsic_width_cannot_borrow_64_bit_encoding) (intrinsic='llvm.write_register.i128')
- `q-kop-register-width-20261005/before-tests.log`: FAILED (failures=4)

The extract contains 9,613 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- q-kop-register-width-20261005/canonical-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-register-width-20261005.tar.gz.001.csv](q-kop-register-width-20261005.tar.gz.001.csv), [q-kop-register-width-20261005.tar.gz.002.csv](q-kop-register-width-20261005.tar.gz.002.csv).
