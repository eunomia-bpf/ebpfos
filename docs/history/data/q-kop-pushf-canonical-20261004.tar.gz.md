# q-kop-pushf-canonical-20261004.tar.gz

Recorded 2026-10-10 from `results/q-kop-pushf-canonical-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 38,871,040 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The complete ordinary 1,031-root canonical matching-image rerun at
> `a501c028` produced **265 BPF objects and 95 stock-verifier admissions**
> in three four-vCPU KVM batches, equal to the published ordinary standard
> phase. Raw output: `results/q-kop-pushf-canonical-20261004/standard/`.
> Source preflight still runs before MC lowering and marks 737 roots blocked;
> this ordinary run therefore cannot observe the new balanced-pair binding
> for those roots. The previous six dead-entry retries were not repeated, so
> the published completed standard total of 101 admissions is not a fresh
> result from this rerun.

Recorded command/input/tool observations:

- `q-kop-pushf-canonical-20261004/standard/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-pushf-canonical-20261004/standard/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-pushf-canonical-20261004/standard/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-pushf-canonical-20261004/standard/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-kop-pushf-canonical-20261004/standard/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-kop-pushf-canonical-20261004/standard/whole-forms.tsv`: rows=53395
- `q-kop-pushf-canonical-20261004/standard/whole-forms.tsv`: counts.kind.module_asm=16233
- `q-kop-pushf-canonical-20261004/standard/whole-forms.tsv`: counts.kind.asm=32547
- `q-kop-pushf-canonical-20261004/standard/machine-table.tsv`: counts.call_kind.call=571
- `q-kop-pushf-canonical-20261004/standard/machine-table.tsv`: counts.call_kind.callbr=11
- `q-kop-pushf-canonical-20261004/standard/machine-table.tsv`: counts.call_kind.module=384

The extract contains 18,398 observation/field/table rows from 42 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,521 regular files and read 5,226 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [q-kop-pushf-canonical-20261004.tar.gz.001.csv](q-kop-pushf-canonical-20261004.tar.gz.001.csv), [q-kop-pushf-canonical-20261004.tar.gz.002.csv](q-kop-pushf-canonical-20261004.tar.gz.002.csv), [q-kop-pushf-canonical-20261004.tar.gz.003.csv](q-kop-pushf-canonical-20261004.tar.gz.003.csv).
