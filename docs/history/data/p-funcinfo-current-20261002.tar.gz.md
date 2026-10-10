# p-funcinfo-current-20261002.tar.gz

Recorded 2026-10-10 from `results/p-funcinfo-current-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 23,080,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/koperations-round-22/summary.md](../../../docs/history/retired-experiments/p-planner/koperations-round-22/summary.md):

> Raw build log, config, image, both guest logs, image-specific IDs, rebuilt
> object, command script, and disassembly comparison are under
> `results/p-funcinfo-current-20261002/`. The kernel build used an archived
> commit in `/tmp` to leave the shared checkout untouched. Arena compat
> isolation is not verification. Next generic work is a verifier-recognized
> entry-root contract; the synthetic null pointer correctly fails.

Recorded command/input/tool observations:

- `p-funcinfo-current-20261002/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026
- `p-funcinfo-current-20261002/inputs.txt`: compiler=Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-funcinfo-current-20261002/guest-rebound.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-funcinfo-current-20261002/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: No such file or directory
- `p-funcinfo-current-20261002/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -2
- `p-funcinfo-current-20261002/guest.log`: [    1.482574] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-funcinfo-current-20261002/guest.log`: [    1.875225] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `p-funcinfo-current-20261002/guest.log`: [    1.881097] busybox (81) used greatest stack depth: 13496 bytes left
- `p-funcinfo-current-20261002.tar.gz:artifact-counts`: regular_files=44
- `p-funcinfo-current-20261002.tar.gz:artifact-counts`: member_bytes=38915467
- `p-funcinfo-current-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-funcinfo-current-20261002/kop-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-funcinfo-current-20261002.tar.gz.001.csv](p-funcinfo-current-20261002.tar.gz.001.csv), [p-funcinfo-current-20261002.tar.gz.header-audit.csv](p-funcinfo-current-20261002.tar.gz.header-audit.csv).
