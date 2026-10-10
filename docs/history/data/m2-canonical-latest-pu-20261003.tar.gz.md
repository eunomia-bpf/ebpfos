# m2-canonical-latest-pu-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-canonical-latest-pu-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 148,213,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> The table's `first_failure` column is a historical reference from P's earlier candidate, while each round's `coverage.tsv` is the current outcome. `unresolved_external_btf` is a libbpf relocation failure before the stock verifier. An earlier round's 73 such first failures include 63 `__SCT__` static-call names (`results/m2-canonical-latest-pu-20261003/extern-residue.tsv`); their live targets need an update-preserving binding.

Recorded command/input/tool observations:

- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-latest-pu-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-latest-pu-20261003/btf-retry/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `m2-canonical-latest-pu-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m2-canonical-latest-pu-20261003/ready-koperations/lowering-table.tsv`: counts.kind.asm=572
- `m2-canonical-latest-pu-20261003/ready-koperations/lowering-table.tsv`: counts.kind.intrinsic=2
- `m2-canonical-latest-pu-20261003/ready-koperations/lowering-table.tsv`: counts.kind.module_asm=384
- `m2-canonical-latest-pu-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.call=563
- `m2-canonical-latest-pu-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.callbr=11
- `m2-canonical-latest-pu-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.module=384
- `m2-canonical-latest-pu-20261003/source-p-table.tsv`: counts.kind.asm=572
- `m2-canonical-latest-pu-20261003/source-p-table.tsv`: counts.kind.intrinsic=2
- `m2-canonical-latest-pu-20261003/source-p-table.tsv`: counts.kind.module_asm=384
- `m2-canonical-latest-pu-20261003/source-p-table.tsv`: counts.call_kind.call=563
- `m2-canonical-latest-pu-20261003/source-p-table.tsv`: counts.call_kind.callbr=11
- `m2-canonical-latest-pu-20261003/source-p-table.tsv`: counts.call_kind.module=384

The extract contains 169,233 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,124 regular files and read 91 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-canonical-latest-pu-20261003/ready-koperations/classes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-latest-pu-20261003/ready-koperations/mc-lifted-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-latest-pu-20261003/ready-koperations/candidates.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-latest-pu-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-latest-pu-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-latest-pu-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-latest-pu-20261003/guests/1/guest.log: 7116323 bytes of text not read
- m2-canonical-latest-pu-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-canonical-latest-pu-20261003.tar.gz.001.csv](m2-canonical-latest-pu-20261003.tar.gz.001.csv), [m2-canonical-latest-pu-20261003.tar.gz.002.csv](m2-canonical-latest-pu-20261003.tar.gz.002.csv), [m2-canonical-latest-pu-20261003.tar.gz.003.csv](m2-canonical-latest-pu-20261003.tar.gz.003.csv), [m2-canonical-latest-pu-20261003.tar.gz.004.csv](m2-canonical-latest-pu-20261003.tar.gz.004.csv), [m2-canonical-latest-pu-20261003.tar.gz.005.csv](m2-canonical-latest-pu-20261003.tar.gz.005.csv), [m2-canonical-latest-pu-20261003.tar.gz.006.csv](m2-canonical-latest-pu-20261003.tar.gz.006.csv), [m2-canonical-latest-pu-20261003.tar.gz.007.csv](m2-canonical-latest-pu-20261003.tar.gz.007.csv), [m2-canonical-latest-pu-20261003.tar.gz.008.csv](m2-canonical-latest-pu-20261003.tar.gz.008.csv), [m2-canonical-latest-pu-20261003.tar.gz.009.csv](m2-canonical-latest-pu-20261003.tar.gz.009.csv), [m2-canonical-latest-pu-20261003.tar.gz.010.csv](m2-canonical-latest-pu-20261003.tar.gz.010.csv), [m2-canonical-latest-pu-20261003.tar.gz.011.csv](m2-canonical-latest-pu-20261003.tar.gz.011.csv), [m2-canonical-latest-pu-20261003.tar.gz.012.csv](m2-canonical-latest-pu-20261003.tar.gz.012.csv), [m2-canonical-latest-pu-20261003.tar.gz.013.csv](m2-canonical-latest-pu-20261003.tar.gz.013.csv), [m2-canonical-latest-pu-20261003.tar.gz.014.csv](m2-canonical-latest-pu-20261003.tar.gz.014.csv), [m2-canonical-latest-pu-20261003.tar.gz.015.csv](m2-canonical-latest-pu-20261003.tar.gz.015.csv), [m2-canonical-latest-pu-20261003.tar.gz.016.csv](m2-canonical-latest-pu-20261003.tar.gz.016.csv), [m2-canonical-latest-pu-20261003.tar.gz.017.csv](m2-canonical-latest-pu-20261003.tar.gz.017.csv), [m2-canonical-latest-pu-20261003.tar.gz.018.csv](m2-canonical-latest-pu-20261003.tar.gz.018.csv), [m2-canonical-latest-pu-20261003.tar.gz.019.csv](m2-canonical-latest-pu-20261003.tar.gz.019.csv).
