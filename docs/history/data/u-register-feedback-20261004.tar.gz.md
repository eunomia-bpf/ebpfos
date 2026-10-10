# u-register-feedback-20261004.tar.gz

Recorded 2026-10-10 from `results/u-register-feedback-20261004.tar.gz`. Run date 2026-10-04 (name); lane U; stored allocation 472,080,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/GLOBAL-DATA-PROBE.md](../../../experiments/u-imports/GLOBAL-DATA-PROBE.md):

> Raw coverage, both first-failure tables, KVM consoles, object staging,
> archive identity, and provider targets:
> `results/u-global-data-probe-20261004/`. The earlier 891-object baseline is
> `results/u-register-feedback-20261004/candidate891/`. Arena compatibility
> provides isolation, not verification.

Recorded command/input/tool observations:

- `u-register-feedback-20261004/control891/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 22:24:01 UTC 2026
- `u-register-feedback-20261004/control891/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 22:24:01 UTC 2026
- `u-register-feedback-20261004/control891/guest-3/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 22:24:01 UTC 2026

Observed results (source statements, including failed attempts):

- `u-register-feedback-20261004/control891/guest-6/guest.log`: libbpf: object '12976__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-register-feedback-20261004/control891/guest-6/guest.log`: Program unexpectedly failed with message: .
- `u-register-feedback-20261004/candidate-kop-ids.tsv`: rows=16
- `u-register-feedback-20261004/control891/decision-table.tsv`: rows=683
- `u-register-feedback-20261004/control891/decision-table.tsv`: counts.terminal_kind.libbpf_open=200
- `u-register-feedback-20261004.tar.gz:artifact-counts`: regular_files=2825
- `u-register-feedback-20261004.tar.gz:artifact-counts`: member_bytes=1260242775
- `u-register-feedback-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2673

The extract contains 57,709 observation/field/table rows from 34 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,825 regular files and read 127 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-register-feedback-20261004/candidate-kop-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-register-feedback-20261004/control-kop-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-register-feedback-20261004.tar.gz.001.csv](u-register-feedback-20261004.tar.gz.001.csv), [u-register-feedback-20261004.tar.gz.002.csv](u-register-feedback-20261004.tar.gz.002.csv), [u-register-feedback-20261004.tar.gz.003.csv](u-register-feedback-20261004.tar.gz.003.csv), [u-register-feedback-20261004.tar.gz.004.csv](u-register-feedback-20261004.tar.gz.004.csv), [u-register-feedback-20261004.tar.gz.005.csv](u-register-feedback-20261004.tar.gz.005.csv), [u-register-feedback-20261004.tar.gz.006.csv](u-register-feedback-20261004.tar.gz.006.csv), [u-register-feedback-20261004.tar.gz.007.csv](u-register-feedback-20261004.tar.gz.007.csv).
