# u-imports-unused-entry-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-unused-entry-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 22,573,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/P-UNUSED-ENTRY-ADMISSION.md](../../archive/experiments/u-imports/P-UNUSED-ENTRY-ADMISSION.md):

> The wrapper was compiled with Clang 18.1.3 (`-target bpf -fshort-wchar -O0`),
> linked to P's `pre-abi.ll.gz`, and lowered with LLVM 18.1.3 `llc -mcpu=v3`.
> The BPF object has a call relocation to the separate `bad_file_open`
> subprogram, no unresolved symbols, and the subprogram's `.text` bytes match
> P's earlier codegen object exactly. Raw source, object, and comparison bytes:
> `results/u-imports-unused-entry-20261002/`.

Recorded command/input/tool observations:

- `u-imports-unused-entry-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00213-gf22125085ecf (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #19 SMP PREEMPT_DYNAMIC Fri Oct  2 02:56:44 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-unused-entry-20261002/guest.log`: libbpf: BTF loading error: -22
- `u-imports-unused-entry-20261002/guest.log`: [    1.442614] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `u-imports-unused-entry-20261002/guest.log`: [    1.837904] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `u-imports-unused-entry-20261002/guest.log`: [    1.843044] busybox (82) used greatest stack depth: 13848 bytes left
- `u-imports-unused-entry-20261002.tar.gz:artifact-counts`: regular_files=33
- `u-imports-unused-entry-20261002.tar.gz:artifact-counts`: member_bytes=28865489
- `u-imports-unused-entry-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10

The extract contains 27 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-unused-entry-20261002.tar.gz.001.csv](u-imports-unused-entry-20261002.tar.gz.001.csv).
