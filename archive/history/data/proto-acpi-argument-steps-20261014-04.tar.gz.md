# proto-acpi-argument-steps-20261014-04.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-argument-steps-20261014-04.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-argument-verified-steps/README.md](../../../experiments/proto/archive/loops/acpi-argument-verified-steps/README.md):

> ```sh
> python3 experiments/proto/archive/loops/acpi-argument-verified-steps/extract.py --raw results/proto-acpi-argument-steps-20261014-02 --compiled-raw results/proto-acpi-argument-steps-20261014-04 --fused-raw results/proto-acpi-argument-steps-20261014-06
> ```

Recorded command/input/tool observations:

- `proto-acpi-argument-steps-20261014-04/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-acpi-argument-steps-20261014-04/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-acpi-argument-steps-20261014-04/compiled/control.log.gz`: libbpf: prog 'argument_entry': BPF program load failed: -E2BIG
- `proto-acpi-argument-steps-20261014-04/compiled/1-verifier.log.gz`: stack depth 0+0+0+0+0+0
- `proto-acpi-argument-steps-20261014-04/compiled/1-verifier.log.gz`: processed 625 insns (limit 1000000) max_states_per_insn 1 total_states 32 peak_states 32 mark_read 0
- `proto-acpi-argument-steps-20261014-04/compiled/0-verifier.log.gz`: stack depth 0+16+0+0+0+0
- `proto-acpi-argument-steps-20261014-04/compiled/16-verifier.log.gz`: processed 671 insns (limit 1000000) max_states_per_insn 1 total_states 40 peak_states 40 mark_read 0
- `proto-acpi-argument-steps-20261014-04/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-acpi-argument-steps-20261014-04/compiled-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-acpi-argument-steps-20261014-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-steps-20261014-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-steps-20261014-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-steps-20261014-04/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-acpi-argument-steps-20261014-04.tar.gz.001.csv](proto-acpi-argument-steps-20261014-04.tar.gz.001.csv).
