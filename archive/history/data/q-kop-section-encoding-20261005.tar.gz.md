# q-kop-section-encoding-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-section-encoding-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 364,544 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The compiled intrinsic fixture passes stock verification and 64 executions
> in real four-vCPU KVM; its scalar cache address is still rejected (RC -13).
> LLVM is 18.1.3; the reused Linux 7.1.8+ image SHA-256 is
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
> No native recipe, source lowering rule or kernel code changed. No full
> codegen/admission/composed census was repeated. **Measured movement: roots
> unblocked +0; no new admission or composed-function gain established.**
>
> Raw reproductions, failing and passing tests, canonical data and guest
> output: `results/q-kop-section-encoding-20261005/`. Temporary image, VM
> filesystem and initramfs were removed after execution.
>
> <a id="status-preserve-explicit-relocations-in-mc-binding-decisions-2026-10-05"></a>
> ## Preserve explicit relocations in MC binding decisions (2026-10-05)

Recorded command/input/tool observations:

- `q-kop-section-encoding-20261005/kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-section-encoding-20261005/red-test.log`: FAIL: test_other_sections_cannot_borrow_a_text_opcode (__main__.DataTest.test_other_sections_cannot_borrow_a_text_opcode) (source='.section .data\nrdtsc')
- `q-kop-section-encoding-20261005/red-test.log`: AssertionError: 0 == 0
- `q-kop-section-encoding-20261005/data/opcode-manifest.tsv`: rows=20
- `q-kop-section-encoding-20261005/data/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `q-kop-section-encoding-20261005/data/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `q-kop-section-encoding-20261005.tar.gz:artifact-counts`: member_bytes=1729557
- `q-kop-section-encoding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `q-kop-section-encoding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 115 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- q-kop-section-encoding-20261005/0/candidate-opcodes.tsv: 3 rows disagree with the table header
- q-kop-section-encoding-20261005/0/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-section-encoding-20261005/kvm/ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-section-encoding-20261005/1/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-section-encoding-20261005/1/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-section-encoding-20261005/2/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-section-encoding-20261005/2/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-section-encoding-20261005.tar.gz.001.csv](q-kop-section-encoding-20261005.tar.gz.001.csv), [q-kop-section-encoding-20261005.tar.gz.002.csv](q-kop-section-encoding-20261005.tar.gz.002.csv).
