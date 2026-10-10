# q-kop-rdseed-asm-catalog-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-rdseed-asm-catalog-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 1,560,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Raw compiler inputs, tests, compressed paired canonical form/ready records,
> compiled object and guest output: `results/q-kop-rdseed-asm-catalog-20261005/`.
> Compiler LLVM 18.1.3; unchanged Linux 7.1.8+ image SHA-256:
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
> Fresh paired canonical form and ready records are identical; this landing
> changes no source eligibility. No full canonical admission or composed run
> was repeated. Measured BusyBox movement: **roots unblocked +0,
> admissions +0, composed functions +0**.

Recorded command/input/tool observations:

- `q-kop-rdseed-asm-catalog-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-kop-rdseed-asm-catalog-20261005/kvm/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-rdseed-asm-catalog-20261005/kvm/guest.log`: libbpf: prog 'cache_bad_pointer': BPF program load failed: Permission denied
- `q-kop-rdseed-asm-catalog-20261005/kvm/guest.log`: libbpf: prog 'cache_bad_pointer': failed to load: -13
- `q-kop-rdseed-asm-catalog-20261005/after-forms.tsv.gz`: rows=53395
- `q-kop-rdseed-asm-catalog-20261005/after-forms.tsv.gz`: counts.kind.module_asm=16233
- `q-kop-rdseed-asm-catalog-20261005/after-forms.tsv.gz`: counts.kind.asm=32547
- `q-kop-rdseed-asm-catalog-20261005.tar.gz:artifact-counts`: member_bytes=3378108
- `q-kop-rdseed-asm-catalog-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `q-kop-rdseed-asm-catalog-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 8,036 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 49 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-rdseed-asm-catalog-20261005/before-ready.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-rdseed-asm-catalog-20261005/after-ready.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-rdseed-asm-catalog-20261005.tar.gz.001.csv](q-kop-rdseed-asm-catalog-20261005.tar.gz.001.csv).
