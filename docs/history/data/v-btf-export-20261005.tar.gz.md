# v-btf-export-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-export-20261005.tar.gz`. Run date 2026-10-05 (name); lane V; stored allocation 152,252,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw inputs, compiler snapshots, recipes, objects, reports, tests and guest
> output: `results/v-btf-export-20261005.tar.gz`. No removed generator was
> restored or invoked; all 82 deleted Python paths remain absent. Disposable
> work is removed after archiving.

Recorded command/input/tool observations:

- `results/v-btf-export-20261005/preliminary/candidate/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-export-20261005/preliminary/control/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-export-20261005/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `results/v-btf-export-20261005/preliminary/candidate/0/guest.log`: OPEN_FAIL -4005
- `results/v-btf-export-20261005/preliminary/candidate/0/guest.log`: libbpf: failed to find BTF for extern 'jiffies': -2
- `results/v-btf-export-20261005/config-control.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `results/v-btf-export-20261005/config-control.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `results/v-btf-export-20261005/config-control.json`: steps[1].passes=ebpfos-indirect-dispatch,verify
- `v-btf-export-20261005.tar.gz:artifact-counts`: member_bytes=335014894
- `v-btf-export-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=15
- `v-btf-export-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=626

The extract contains 37,445 observation/field/table rows from 1423 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20,044 regular files and read 10,364 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- results/v-btf-export-20261005/comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-export-20261005.tar.gz.001.csv](v-btf-export-20261005.tar.gz.001.csv), [v-btf-export-20261005.tar.gz.002.csv](v-btf-export-20261005.tar.gz.002.csv), [v-btf-export-20261005.tar.gz.003.csv](v-btf-export-20261005.tar.gz.003.csv), [v-btf-export-20261005.tar.gz.004.csv](v-btf-export-20261005.tar.gz.004.csv), [v-btf-export-20261005.tar.gz.005.csv](v-btf-export-20261005.tar.gz.005.csv).
