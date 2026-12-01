# v-source-return-containers-2d3e88d-20261006.tar.gz

Recorded 2026-10-10 from `results/v-source-return-containers-2d3e88d-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 53,075,968 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/v-native-read-trials/SOURCE-RETURN-CONTAINER-PILOTS.md](../../../docs/history/toolchain-before-end-state/v-native-read-trials/SOURCE-RETURN-CONTAINER-PILOTS.md):

> Raw archive: `results/v-source-return-containers-2d3e88d-20261006.tar.gz`,
> **53,069,826 bytes / 413 payload hashes verified**, SHA-256
> `435da8c4abe43f28d1c6f852e87fdeb00bfbf8adae341b4a576bffd9a0b74b01`.
> Archive readback and `gzip -t` pass. It contains exact source snapshots/cuts,
> objects, ABI/entry reports, compiler binaries and source, build commands/logs,
> failed loader attempt, all three guest wire/decoded outputs, native image,
> ELF and config. The cited image SHA-256 is
> `933b8dbf19b857402f2b40f1bd5575a68640c55a1a4cb9f17c280074a094e2a8`.
> Expanded completed results are removed; the one owned kernel variant is reused.

Recorded command/input/tool observations:

- `v-source-return-containers-2d3e88d-20261006/control-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:51:36 UTC 2026
- `v-source-return-containers-2d3e88d-20261006/control-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:51:36 UTC 2026
- `v-source-return-containers-2d3e88d-20261006/typed-load/guest-wire.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:51:36 UTC 2026

Observed results (source statements, including failed attempts):

- `v-source-return-containers-2d3e88d-20261006/control-load/guest.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `v-source-return-containers-2d3e88d-20261006/control-load/guest.log`: libbpf: prog 'ebpfos_program': failed to load: -EACCES
- `v-source-return-containers-2d3e88d-20261006/runtime-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,ebpfos-module-asm-return,verify
- `v-source-return-containers-2d3e88d-20261006/runtime-config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `v-source-return-containers-2d3e88d-20261006/runtime-config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `v-source-return-containers-2d3e88d-20261006.tar.gz:artifact-counts`: member_bytes=220106523
- `v-source-return-containers-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=4
- `v-source-return-containers-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 414 regular files and read 215 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-source-return-containers-2d3e88d-20261006/outcomes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-source-return-containers-2d3e88d-20261006/artifacts/source-cuts/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-source-return-containers-2d3e88d-20261006/artifacts/source-cuts/typed/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-source-return-containers-2d3e88d-20261006/artifacts/source-cuts/control/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-source-return-containers-2d3e88d-20261006.tar.gz.001.csv](v-source-return-containers-2d3e88d-20261006.tar.gz.001.csv), [v-source-return-containers-2d3e88d-20261006.tar.gz.002.csv](v-source-return-containers-2d3e88d-20261006.tar.gz.002.csv), [v-source-return-containers-2d3e88d-20261006.tar.gz.003.csv](v-source-return-containers-2d3e88d-20261006.tar.gz.003.csv).
