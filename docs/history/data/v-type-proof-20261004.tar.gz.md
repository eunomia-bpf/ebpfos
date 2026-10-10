# v-type-proof-20261004.tar.gz

Recorded 2026-10-10 from `results/v-type-proof-20261004.tar.gz`. Run date 2026-10-04 (name); lane V; stored allocation 120,676,352 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The generic matching-BTF fentry trial compiled 124/125 memory/type roots and
> admitted 0; adding the existing generic denied-import source fallback compiled
> 77/125 and admitted 0. Of the 72 (a) candidates, the latter trial compiled
> 45 and admitted 0. Exact-image BTF VAR import resolved the only relevant
> per-CPU target in a two-root KVM pilot but admitted 0/2 because the pointer
> was still loaded from mutable BPF-map data. Raw guest evidence is under
> `results/v-type-proof-20261004/`.

Recorded command/input/tool observations:

- `v-type-proof-20261004/fentry-denied/run/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-type-proof-20261004/fentry-denied/run/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-type-proof-20261004/fentry-denied/run/work/12983/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-type-proof-20261004/fentry-denied/run/work/12983/abi.bc -o /workspaces/repository/results/v-type-proof-20261004/fentry-denied/run/objects/12983.o

Observed results (source statements, including failed attempts):

- `v-type-proof-20261004/fentry-denied/run/guests/0/guest.log`: libbpf: object '2139__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `v-type-proof-20261004/fentry-denied/run/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-type-proof-20261004/fentry-denied/run/inventory/functions.tsv`: rows=20895
- `v-type-proof-20261004/fentry-denied/run/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `v-type-proof-20261004/fentry-denied/run/inventory/functions.tsv`: numeric.donor_calls.count=20895
- `v-type-proof-20261004.tar.gz:artifact-counts`: member_bytes=300267531
- `v-type-proof-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=23
- `v-type-proof-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=408

The extract contains 55,057 observation/field/table rows from 88 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,932 regular files and read 3,360 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-type-proof-20261004/btf-var-pilot/data-btf.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-proof-20261004/btf-var-pilot/data-uses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-proof-20261004.tar.gz.001.csv](v-type-proof-20261004.tar.gz.001.csv), [v-type-proof-20261004.tar.gz.002.csv](v-type-proof-20261004.tar.gz.002.csv), [v-type-proof-20261004.tar.gz.003.csv](v-type-proof-20261004.tar.gz.003.csv), [v-type-proof-20261004.tar.gz.004.csv](v-type-proof-20261004.tar.gz.004.csv), [v-type-proof-20261004.tar.gz.005.csv](v-type-proof-20261004.tar.gz.005.csv), [v-type-proof-20261004.tar.gz.006.csv](v-type-proof-20261004.tar.gz.006.csv).
