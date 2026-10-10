# q-kop-ready-canonical-20261004.tar.gz

Recorded 2026-10-10 from `results/q-kop-ready-canonical-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 90,214,400 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The complete matching-image standard-closure rerun at `d3a743d9` compiled
> 265/1,031 BPF objects and admitted 95 in three real four-vCPU KVM guest
> batches. The 84-case dead-entry BTF retry compiled 84 and admitted six more,
> giving 101/1,031 stock-verifier admissions after merging. These equal the
> previous standard-closure totals. Raw compiler, verifier, boot, input hashes,
> ready sidecar, and coverage output are in
> `results/q-kop-ready-canonical-20261004/standard/`; the console summary is
> `results/q-kop-ready-canonical-20261004/run.log`. The rerun did not measure
> composed BusyBox execution. **Measured movement: zero newly compiled roots,
> zero newly verifier-admitted roots, and zero newly unblocked canonical roots.
> No new composed execution was demonstrated.**

Recorded command/input/tool observations:

- `q-kop-ready-canonical-20261004/standard/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-ready-canonical-20261004/standard/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-ready-canonical-20261004/standard/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-ready-canonical-20261004/standard/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-ready-canonical-20261004/standard/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-ready-canonical-20261004/run.log`: guest=1 verified=38
- `q-kop-ready-canonical-20261004/run.log`: guest=2 verified=68
- `q-kop-ready-canonical-20261004/run.log`: guest=3 verified=95
- `q-kop-ready-canonical-20261004.tar.gz:artifact-counts`: member_bytes=274555632
- `q-kop-ready-canonical-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=20
- `q-kop-ready-canonical-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=614

The extract contains 89,053 observation/field/table rows from 68 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7,426 regular files and read 6,753 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-ready-canonical-20261004/standard/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-ready-canonical-20261004/standard/btf-retry/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-ready-canonical-20261004/standard/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-ready-canonical-20261004/standard/section-features.tsv: 768 rows disagree with the table header
- q-kop-ready-canonical-20261004/standard/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-ready-canonical-20261004.tar.gz.001.csv](q-kop-ready-canonical-20261004.tar.gz.001.csv), [q-kop-ready-canonical-20261004.tar.gz.002.csv](q-kop-ready-canonical-20261004.tar.gz.002.csv), [q-kop-ready-canonical-20261004.tar.gz.003.csv](q-kop-ready-canonical-20261004.tar.gz.003.csv), [q-kop-ready-canonical-20261004.tar.gz.004.csv](q-kop-ready-canonical-20261004.tar.gz.004.csv), [q-kop-ready-canonical-20261004.tar.gz.005.csv](q-kop-ready-canonical-20261004.tar.gz.005.csv), [q-kop-ready-canonical-20261004.tar.gz.006.csv](q-kop-ready-canonical-20261004.tar.gz.006.csv), [q-kop-ready-canonical-20261004.tar.gz.007.csv](q-kop-ready-canonical-20261004.tar.gz.007.csv), [q-kop-ready-canonical-20261004.tar.gz.008.csv](q-kop-ready-canonical-20261004.tar.gz.008.csv), [q-kop-ready-canonical-20261004.tar.gz.009.csv](q-kop-ready-canonical-20261004.tar.gz.009.csv), [q-kop-ready-canonical-20261004.tar.gz.010.csv](q-kop-ready-canonical-20261004.tar.gz.010.csv), [q-kop-ready-canonical-20261004.tar.gz.011.csv](q-kop-ready-canonical-20261004.tar.gz.011.csv).
