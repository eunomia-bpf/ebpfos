# i-current-round-20261006.tar.gz

Recorded 2026-10-10 from `results/i-current-round-20261006.tar.gz`. Run date 2026-10-06 (name); lane I; stored allocation 3,121,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw build snapshot, all 556 input hashes and stock verdicts, exact 15
> composed objects/entry reports, compiler hashes/configuration, native identity
> and candidate inventories, harness sources/commands and both guest consoles
> are archived in `results/i-current-round-20261006.tar.gz` (**71
> hash-verified files /3,119,530 compressed bytes**). Completed owned guest
> directories are removed from the single reused active variant. No large IR
> or image is copied into results; product-path Python/regex added or restored:
> **zero**.

Recorded command/input/tool observations:

- `i-current-round-20261006/compose/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `i-current-round-20261006/compose/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `i-current-round-20261006/stock/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026

Observed results (source statements, including failed attempts):

- `i-current-round-20261006/compose/build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `i-current-round-20261006/compose/build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=31
- `i-current-round-20261006/compose/build.tsv`: rows=735
- `i-current-round-20261006/compose/build.tsv`: counts.stage.built=556
- `i-current-round-20261006/compose/build.tsv`: counts.stage.codegen=111
- `i-current-round-20261006.tar.gz:artifact-counts`: regular_files=72
- `i-current-round-20261006.tar.gz:artifact-counts`: member_bytes=9475511
- `i-current-round-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=15

The extract contains 44,448 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 72 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-current-round-20261006/stock/candidate-inventory.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-current-round-20261006/stock/compiler-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-current-round-20261006/stock/object-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-current-round-20261006.tar.gz.001.csv](i-current-round-20261006.tar.gz.001.csv), [i-current-round-20261006.tar.gz.002.csv](i-current-round-20261006.tar.gz.002.csv), [i-current-round-20261006.tar.gz.003.csv](i-current-round-20261006.tar.gz.003.csv), [i-current-round-20261006.tar.gz.004.csv](i-current-round-20261006.tar.gz.004.csv), [i-current-round-20261006.tar.gz.005.csv](i-current-round-20261006.tar.gz.005.csv).
