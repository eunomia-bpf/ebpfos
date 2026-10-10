# q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz

Recorded 2026-10-10 from `results/q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 213,532,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `26931561a73c` (whole closure, pass `26931561a73c`, driver `unrecorded`, preflight on, sections on, guest features `b10f15f42304`): compiled **268/1031**, stock verified **94/1031** (ordinary 268/94; dead-entry retry +0/+0); vs prior +1 compiled / -7 verified; first failures: unmapped_x86_operation=737, unresolved_external_btf=84, verifier_invalid_access=39, verifier_pointer_type=38, unmapped_inline_asm=19, verifier_unknown_opcode=12, backend_select=2, llvm_error=2, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: opcode:pushf=302, opcode:sti=278, section:.altinstructions=46, opcode:cli=29, opcode:shrl=26 (all); hub table, denied native imports: 0 load cases; 3 four-vCPU KVM batches; raw `results/q-kop-cr-read-canonical-fullfeatures-20261004`. Arena compat isolates; it does not verify. The pinned image lacks a CR-read descriptor. The new `irq_enter_rcu` BPF object and lost `d_op_flags` admission contain no CR read, so attributable CR-rule movement is 0 compiled / 0 admitted / 0 composed; this full-feature comparison uses a different KOperation table from the default cut.

Recorded command/input/tool observations:

- `q-kop-cr-read-canonical-fullfeatures-20261004/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-cr-read-canonical-fullfeatures-20261004/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-cr-read-canonical-fullfeatures-20261004/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-cr-read-canonical-fullfeatures-20261004/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-cr-read-canonical-fullfeatures-20261004/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-cr-read-canonical-fullfeatures-20261004/whole-forms.tsv`: rows=53395
- `q-kop-cr-read-canonical-fullfeatures-20261004/whole-forms.tsv`: counts.kind.module_asm=16233
- `q-kop-cr-read-canonical-fullfeatures-20261004/whole-forms.tsv`: counts.kind.asm=32547
- `q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz:artifact-counts`: member_bytes=1479246707
- `q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=12
- `q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=536

The extract contains 24,181 observation/field/table rows from 41 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6,298 regular files and read 5,509 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-cr-read-canonical-fullfeatures-20261004/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz.001.csv](q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz.001.csv), [q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz.002.csv](q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz.002.csv), [q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz.003.csv](q-kop-cr-read-canonical-fullfeatures-20261004.tar.gz.003.csv).
