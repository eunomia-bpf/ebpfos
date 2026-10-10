# m2-canonical-new-pq-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-canonical-new-pq-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 149,561,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-canonical-round-notes.md](../../../docs/history/m2-busybox-set-canonical-round-notes.md):

> The `2c5f6c7c` round includes P's `acecafcb` immediate-move/NOT and `2c5f6c7c` per-CPU changes and Q's PUSHF64/CR3 recipe commits. The matching image predates Q's new descriptors. No function changed codegen or admission; `set_next_task_idle` moved from `verifier_pointer_type` to `verifier_invalid_access`. The first attempt hit a concurrent shared libbpf build collision; resume overwrote its failed build log. The same pinned run completed all guest batches, and two concurrent lock-test builds succeeded (`results/m2-canonical-new-pq-20261003/build-lock-{1,2}.log`).

Recorded command/input/tool observations:

- `m2-canonical-new-pq-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-new-pq-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-new-pq-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-canonical-new-pq-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-canonical-new-pq-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `m2-canonical-new-pq-20261003/ready-koperations/classes.tsv`: rows=62
- `m2-canonical-new-pq-20261003/ready-koperations/classes.tsv`: counts.status.ready=47
- `m2-canonical-new-pq-20261003/ready-koperations/classes.tsv`: counts.status.descriptor_needed=11
- `m2-canonical-new-pq-20261003.tar.gz:artifact-counts`: member_bytes=417574434
- `m2-canonical-new-pq-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=20
- `m2-canonical-new-pq-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=942

The extract contains 110,132 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,145 regular files and read 96 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-canonical-new-pq-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-new-pq-20261003/section-features.tsv: 318 rows disagree with the table header
- m2-canonical-new-pq-20261003/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-canonical-new-pq-20261003.tar.gz.001.csv](m2-canonical-new-pq-20261003.tar.gz.001.csv), [m2-canonical-new-pq-20261003.tar.gz.002.csv](m2-canonical-new-pq-20261003.tar.gz.002.csv), [m2-canonical-new-pq-20261003.tar.gz.003.csv](m2-canonical-new-pq-20261003.tar.gz.003.csv), [m2-canonical-new-pq-20261003.tar.gz.004.csv](m2-canonical-new-pq-20261003.tar.gz.004.csv), [m2-canonical-new-pq-20261003.tar.gz.005.csv](m2-canonical-new-pq-20261003.tar.gz.005.csv), [m2-canonical-new-pq-20261003.tar.gz.006.csv](m2-canonical-new-pq-20261003.tar.gz.006.csv), [m2-canonical-new-pq-20261003.tar.gz.007.csv](m2-canonical-new-pq-20261003.tar.gz.007.csv), [m2-canonical-new-pq-20261003.tar.gz.008.csv](m2-canonical-new-pq-20261003.tar.gz.008.csv), [m2-canonical-new-pq-20261003.tar.gz.009.csv](m2-canonical-new-pq-20261003.tar.gz.009.csv), [m2-canonical-new-pq-20261003.tar.gz.010.csv](m2-canonical-new-pq-20261003.tar.gz.010.csv), [m2-canonical-new-pq-20261003.tar.gz.011.csv](m2-canonical-new-pq-20261003.tar.gz.011.csv).
