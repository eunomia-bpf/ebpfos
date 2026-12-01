# proto-entry-object-fields-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-entry-object-fields-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/typed-memory/entry-object-fields/README.md](../../../experiments/proto/archive/typed-memory/entry-object-fields/README.md):

> Analysis, summary, cases,
> stages, bindings, admission
> and attempts. Raw is compressed and retained under
> `results/proto-entry-object-fields-20261011-02/`; the analysis also cites the
> initial host build failure in `results/proto-entry-object-fields-20261011-01/`.
> No product, kernel, image or verifier change was made.

Recorded command/input/tool observations:

- `proto-entry-object-fields-20261011-02/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-entry-object-fields-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-entry-object-fields-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-entry-object-fields-20261011-02/native-disassembly.log.gz`: 647: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-entry-object-fields-20261011-02/native-disassembly.log.gz`: 8ad: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-entry-object-fields-20261011-02/commit.log.gz`: create mode 100644 experiments/proto/archive/typed-memory/entry-object-fields/summary.csv
- `proto-entry-object-fields-20261011-02/native/kernel.log.gz`: [    1.448523] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-entry-object-fields-20261011-02/native/kernel.log.gz`: [    1.464100] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-entry-object-fields-20261011-02/native/kernel.log.gz`: [    1.483846] busybox (73) used greatest stack depth: 13352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 850 regular files and read 562 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-entry-object-fields-20261011-02/shared-base.json.gz: scalar docs/implementation.md too large for a key-data record
- proto-entry-object-fields-20261011-02/compiled/b-0-0-4-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-fields-20261011-02/compiled/b-1-0-14-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-fields-20261011-02/compiled/a-0-0-6-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-fields-20261011-02/compiled/b-0-1-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-fields-20261011-02/compiled/b-0-1-6-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-fields-20261011-02/compiled/b-0-0-13-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-fields-20261011-02/compiled/b-1-0-5-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

264 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-entry-object-fields-20261011-02.tar.gz.001.csv](proto-entry-object-fields-20261011-02.tar.gz.001.csv), [proto-entry-object-fields-20261011-02.tar.gz.002.csv](proto-entry-object-fields-20261011-02.tar.gz.002.csv).
