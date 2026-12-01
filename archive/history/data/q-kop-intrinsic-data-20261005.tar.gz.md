# q-kop-intrinsic-data-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-intrinsic-data-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 262,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Five host tests pass, including real LLVM call-site/metadata inspection,
> distinct XSAVE/XSAVE64 encodings, unknown and non-x86 inputs, unchanged IR,
> and byte compatibility of all eleven existing data headers. The generated
> pointer/tag data passed another four-vCPU KVM regression: six stock-verifier
> admissions, 384 executions, matching JIT/native bytes and four rejected
> negative cases. That tests existing descriptors; no new intrinsic lowering
> or source-body execution is claimed. The unchanged image has SHA-256
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
> Raw data, compiler/tests, source inventory and guest output:
> `results/q-kop-intrinsic-data-20261005/`.

Recorded command/input/tool observations:

- `q-kop-intrinsic-data-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-intrinsic-data-20261005/pointer-kvm/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-intrinsic-data-20261005/tests-first.log`: FAIL: test_real_intrinsic_sites_use_mc_encodings_without_mutating_ir (__main__.DataTest.test_real_intrinsic_sites_use_mc_encodings_without_mutating_ir)
- `q-kop-intrinsic-data-20261005/tests-first.log`: AssertionError: 10 != 11
- `q-kop-intrinsic-data-20261005/intrinsic-summary.json`: prior_Q_admitted_roots[0].intrinsic=llvm.read_register.i64
- `q-kop-intrinsic-data-20261005/intrinsic-summary.json`: prior_Q_admitted_roots[0].register=rsp
- `q-kop-intrinsic-data-20261005/intrinsic-summary.json`: prior_Q_admitted_roots[0].mc_opcode=MOV64rr
- `q-kop-intrinsic-data-20261005.tar.gz:artifact-counts`: regular_files=32
- `q-kop-intrinsic-data-20261005.tar.gz:artifact-counts`: member_bytes=1326770
- `q-kop-intrinsic-data-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 9,796 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-intrinsic-data-20261005.tar.gz.001.csv](q-kop-intrinsic-data-20261005.tar.gz.001.csv), [q-kop-intrinsic-data-20261005.tar.gz.002.csv](q-kop-intrinsic-data-20261005.tar.gz.002.csv).
