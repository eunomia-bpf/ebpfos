# v-stack-two-baseline-20261003.tar.gz

Recorded 2026-10-10 from `results/v-stack-two-baseline-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 3,174,400 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The stock verifier rejects two compiled functions after reading beyond a
> synthetic stack mirror: `hrtimer_update_next_event` receives a 56-byte
> diagnostic object although a reachable clock-base array access can reach
> offset 2048; `__dequeue_entity` can follow a merged tree pointer beyond a
> 40-byte diagnostic child. The emitted BPF objects and paired two-function
> KVM logs are in `results/v-stack-two-baseline-20261003/` and
> `results/v-stack-two-guard4-20261003/`. The candidate kept the checked map
> input when graph inference failed or a child pointer escaped its modeled
> uses. It left the source function bodies and the stock verifier unchanged.

Recorded command/input/tool observations:

- `v-stack-two-baseline-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-stack-two-baseline-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-stack-two-baseline-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-stack-two-baseline-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-stack-two-baseline-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-stack-two-baseline-20261003/whole-forms.tsv`: counts.kind.intrinsic=4613
- `v-stack-two-baseline-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-stack-two-baseline-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-stack-two-baseline-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,154 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 59 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- v-stack-two-baseline-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-stack-two-baseline-20261003.tar.gz.001.csv](v-stack-two-baseline-20261003.tar.gz.001.csv), [v-stack-two-baseline-20261003.tar.gz.002.csv](v-stack-two-baseline-20261003.tar.gz.002.csv).
