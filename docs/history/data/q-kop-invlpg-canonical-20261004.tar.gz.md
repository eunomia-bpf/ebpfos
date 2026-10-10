# q-kop-invlpg-canonical-20261004.tar.gz

Recorded 2026-10-10 from `results/q-kop-invlpg-canonical-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 103,919,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Sole-form counts identify closures whose x86 preflight would clear if that one exact form were mapped; they do not predict verifier admission. Direct calls outside this IR and indirect calls are excluded. The preserved BusyBox trace used another kernel image; exact-name joins are comparative. A synthetic-entry verifier pass is load admission, not live execution. Arena compat isolation is not verification.
>
> Raw coverage, per-form ranking and guest logs: `/workspaces/repository/results/q-kop-invlpg-canonical-20261004`.
>
>
> ## CORE before the WK 212020 join

Recorded command/input/tool observations:

- `q-kop-invlpg-canonical-20261004/current/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-invlpg-canonical-20261004/current/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-kop-invlpg-canonical-20261004/current/work/12696/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-invlpg-canonical-20261004/current/work/12696/abi.bc -o /workspaces/repository/results/q-kop-invlpg-canonical-20261004/current/objects/12696.o

Observed results (source statements, including failed attempts):

- `q-kop-invlpg-canonical-20261004/current/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-kop-invlpg-canonical-20261004/current/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-kop-invlpg-canonical-20261004/whole-forms.tsv`: rows=53395
- `q-kop-invlpg-canonical-20261004/whole-forms.tsv`: counts.kind.module_asm=16233
- `q-kop-invlpg-canonical-20261004/whole-forms.tsv`: counts.kind.asm=32547
- `q-kop-invlpg-canonical-20261004/frontier/generator/lowering-table.tsv`: counts.call_kind.call=571
- `q-kop-invlpg-canonical-20261004/frontier/generator/lowering-table.tsv`: counts.call_kind.callbr=11
- `q-kop-invlpg-canonical-20261004/frontier/generator/lowering-table.tsv`: counts.call_kind.module=384

The extract contains 30,344 observation/field/table rows from 52 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,316 regular files and read 1,896 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- q-kop-invlpg-canonical-20261004/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-invlpg-canonical-20261004.tar.gz.001.csv](q-kop-invlpg-canonical-20261004.tar.gz.001.csv), [q-kop-invlpg-canonical-20261004.tar.gz.002.csv](q-kop-invlpg-canonical-20261004.tar.gz.002.csv), [q-kop-invlpg-canonical-20261004.tar.gz.003.csv](q-kop-invlpg-canonical-20261004.tar.gz.003.csv), [q-kop-invlpg-canonical-20261004.tar.gz.004.csv](q-kop-invlpg-canonical-20261004.tar.gz.004.csv).
