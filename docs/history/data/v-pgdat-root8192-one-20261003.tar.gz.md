# v-pgdat-root8192-one-20261003.tar.gz

Recorded 2026-10-10 from `results/v-pgdat-root8192-one-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 3,276,800 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `mod_node_page_state` first accesses a real field at offset 4160, beyond the
> 4096-byte diagnostic map. An experiment with an 8192-byte map
> (`results/v-pgdat-root8192-one-20261003/`) cleared that bounds error but
> then failed because a loaded per-CPU pointer was scalar; it admitted **0/1**.
> `get_task_pid` with a typed fentry argument cleared its initial scalar access
> but then failed on a native `struct pid` refcount write that the verifier
> correctly permits only as a read
> (`results/v-taskpid-fentry-one-20261003/`, **0/1**). No verifier budget or
> semantic rule was changed. The measured movement from these invalid-access
> trials is **0 compiled and 0 admitted**; no invalid-access compiler rule is
> landed. A live typed pointer binding and a corresponding policy-free write
> operation would need to be established before these source operations could
> run as composed components.

Recorded command/input/tool observations:

- `v-pgdat-root8192-one-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-pgdat-root8192-one-20261003/guests/0/guest.log`: libbpf: object '11360__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `v-pgdat-root8192-one-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-pgdat-root8192-one-20261003/whole-forms.tsv`: rows=52656
- `v-pgdat-root8192-one-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-pgdat-root8192-one-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-pgdat-root8192-one-20261003.tar.gz:artifact-counts`: member_bytes=22903404
- `v-pgdat-root8192-one-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9
- `v-pgdat-root8192-one-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 13,161 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 74 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-pgdat-root8192-one-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-pgdat-root8192-one-20261003.tar.gz.001.csv](v-pgdat-root8192-one-20261003.tar.gz.001.csv), [v-pgdat-root8192-one-20261003.tar.gz.002.csv](v-pgdat-root8192-one-20261003.tar.gz.002.csv).
