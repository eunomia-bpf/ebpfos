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

- `v-stack-two-baseline-20261003/guests/0/guest.log`: libbpf: object '4486__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `v-stack-two-baseline-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-stack-two-baseline-20261003/whole-forms.tsv`: rows=52656
- `v-stack-two-baseline-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-stack-two-baseline-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-stack-two-baseline-20261003.tar.gz:artifact-counts`: member_bytes=21896117
- `v-stack-two-baseline-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9
- `v-stack-two-baseline-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The extract contains 13,181 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 59 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-stack-two-baseline-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-stack-two-baseline-20261003.tar.gz.001.csv](v-stack-two-baseline-20261003.tar.gz.001.csv), [v-stack-two-baseline-20261003.tar.gz.002.csv](v-stack-two-baseline-20261003.tar.gz.002.csv).
