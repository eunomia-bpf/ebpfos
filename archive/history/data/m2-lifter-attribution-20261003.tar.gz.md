# m2-lifter-attribution-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-lifter-attribution-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 7,487,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-canonical-round-notes.md](../../../docs/history/m2-busybox-set-canonical-round-notes.md):

> The `c8bd1c71` row combines U `c6daca5b` section conventions and P `c8bd1c71` MC lifting, which landed during the preceding long run. Same-revision two-function KVM control without sections compiled `_raw_read_lock` and `get_fs_type` (2/2; 0 verifier admissions); with sections both stopped at BPF codegen (`results/m2-lifter-attribution-20261003/`, last round's `work/{5056,13456}/`). The section option stays opt-in. Preflight still stops 676 functions before either new pass can act.

Recorded command/input/tool observations:

- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: libbpf: failed to find BTF for extern '__SCT__tp_func_contention_begin': -2
- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: OPEN_FAIL -2
- `m2-lifter-attribution-20261003/no-sections/whole-forms.tsv`: rows=52656
- `m2-lifter-attribution-20261003/no-sections/whole-forms.tsv`: counts.kind.module_asm=15527
- `m2-lifter-attribution-20261003/no-sections/whole-forms.tsv`: counts.kind.asm=32516
- `m2-lifter-attribution-20261003.tar.gz:artifact-counts`: member_bytes=32096554
- `m2-lifter-attribution-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9
- `m2-lifter-attribution-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 13,151 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 76 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-lifter-attribution-20261003.tar.gz.001.csv](m2-lifter-attribution-20261003.tar.gz.001.csv), [m2-lifter-attribution-20261003.tar.gz.002.csv](m2-lifter-attribution-20261003.tar.gz.002.csv).
