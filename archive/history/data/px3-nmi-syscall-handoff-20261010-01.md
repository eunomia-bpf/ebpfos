# px3-nmi-syscall-handoff-20261010-01

Recorded 2026-10-10 from `results/px3-nmi-syscall-handoff-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 106,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/nmi-syscall-handoff/README.md](../../../experiments/proto/archive/native-abi/nmi-syscall-handoff/README.md):

> Raw: `results/px3-nmi-syscall-handoff-20261010-01/` retains compressed guest
> ELF/flat binary, KVM host, build/disassembly and execution logs, commands and
> summary. This README analyzes the run; neighboring measurements.csv
> commits all 522 records (58,454 bytes): 256 injection/return pairs, eight body
> cells, guest verdict and host counts. Numeric fields are decimal. Body value
> fields are final samples; counters and host snapshots cover every NMI. Raw
> remains retained. Reproduce:
> `python3 experiments/proto/archive/native-abi/nmi-syscall-handoff/run.py --out results/<new-run>`.

Recorded command/input/tool observations:

- `px3-nmi-syscall-handoff-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-nmi-syscall-handoff-20261010-01/summary.json`: failures=0
- `px3-nmi-syscall-handoff-20261010-01/measurements.csv`: rows=523
- `px3-nmi-syscall-handoff-20261010-01/summary.json`: user_errors=0
- `px3-nmi-syscall-handoff-20261010-01:artifact-counts`: regular_files=8
- `px3-nmi-syscall-handoff-20261010-01:artifact-counts`: member_bytes=84019

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-nmi-syscall-handoff-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-nmi-syscall-handoff-20261010-01.001.csv](px3-nmi-syscall-handoff-20261010-01.001.csv).
