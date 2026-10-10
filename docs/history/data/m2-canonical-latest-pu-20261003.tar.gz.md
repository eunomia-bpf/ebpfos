# m2-canonical-latest-pu-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-canonical-latest-pu-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 148,213,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> The table's `first_failure` column is a historical reference from P's earlier candidate, while each round's `coverage.tsv` is the current outcome. `unresolved_external_btf` is a libbpf relocation failure before the stock verifier. An earlier round's 73 such first failures include 63 `__SCT__` static-call names (`results/m2-canonical-latest-pu-20261003/extern-residue.tsv`); their live targets need an update-preserving binding.

Recorded command/input/tool observations:

- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-latest-pu-20261003/guests/1/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-latest-pu-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `m2-canonical-latest-pu-20261003/extern-residue.tsv`: rows=73
- `m2-canonical-latest-pu-20261003/ready-koperations/classes.tsv`: rows=62
- `m2-canonical-latest-pu-20261003/ready-koperations/classes.tsv`: counts.status.ready=47
- `m2-canonical-latest-pu-20261003.tar.gz:artifact-counts`: member_bytes=414833055
- `m2-canonical-latest-pu-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18
- `m2-canonical-latest-pu-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=929

The extract contains 109,145 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,124 regular files and read 92 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-canonical-latest-pu-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-canonical-latest-pu-20261003.tar.gz.001.csv](m2-canonical-latest-pu-20261003.tar.gz.001.csv), [m2-canonical-latest-pu-20261003.tar.gz.002.csv](m2-canonical-latest-pu-20261003.tar.gz.002.csv), [m2-canonical-latest-pu-20261003.tar.gz.003.csv](m2-canonical-latest-pu-20261003.tar.gz.003.csv), [m2-canonical-latest-pu-20261003.tar.gz.004.csv](m2-canonical-latest-pu-20261003.tar.gz.004.csv), [m2-canonical-latest-pu-20261003.tar.gz.005.csv](m2-canonical-latest-pu-20261003.tar.gz.005.csv), [m2-canonical-latest-pu-20261003.tar.gz.006.csv](m2-canonical-latest-pu-20261003.tar.gz.006.csv), [m2-canonical-latest-pu-20261003.tar.gz.007.csv](m2-canonical-latest-pu-20261003.tar.gz.007.csv), [m2-canonical-latest-pu-20261003.tar.gz.008.csv](m2-canonical-latest-pu-20261003.tar.gz.008.csv), [m2-canonical-latest-pu-20261003.tar.gz.009.csv](m2-canonical-latest-pu-20261003.tar.gz.009.csv), [m2-canonical-latest-pu-20261003.tar.gz.010.csv](m2-canonical-latest-pu-20261003.tar.gz.010.csv), [m2-canonical-latest-pu-20261003.tar.gz.011.csv](m2-canonical-latest-pu-20261003.tar.gz.011.csv), [m2-canonical-latest-pu-20261003.tar.gz.012.csv](m2-canonical-latest-pu-20261003.tar.gz.012.csv).
