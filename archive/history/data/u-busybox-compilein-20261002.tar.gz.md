# u-busybox-compilein-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-compilein-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 35,131,392 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-COMPILE-IN.md](../../archive/experiments/u-imports/BUSYBOX-COMPILE-IN.md):

> After the workspace restart removed the prior `/tmp` LTO and guest artifacts,
> Workstream U used the rebuilt ACPI-enabled matching-image LTO input at pinned kernel
> `860ca4a0`, with Clang/LLVM 18.1.3. The saved 1,077-name BusyBox execution
> set from `results/m2-busybox-frontier-20261001/executed-frontier.tsv` has
> 1,071 unique definitions in this image; six names are absent. Compiler pass
> revision `c300741f`, the unchanged generated KOperation table, bound-pair
> table, and input hashes are recorded under
> `results/u-busybox-compilein-20261002/`.

Recorded command/input/tool observations:

- `u-busybox-compilein-20261002/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-compilein-20261002/guests/1/guest.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-compilein-20261002/image-inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `u-busybox-compilein-20261002/guests/0/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Invalid argument
- `u-busybox-compilein-20261002/guests/0/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -22
- `u-busybox-compilein-20261002/whole-forms.tsv`: rows=52429
- `u-busybox-compilein-20261002/whole-forms.tsv`: counts.kind.module_asm=15375
- `u-busybox-compilein-20261002/whole-forms.tsv`: counts.kind.asm=32451
- `u-busybox-compilein-20261002.tar.gz:artifact-counts`: regular_files=162
- `u-busybox-compilein-20261002.tar.gz:artifact-counts`: member_bytes=70963464
- `u-busybox-compilein-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=109

The extract contains 5,203 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 162 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-compilein-20261002.tar.gz.001.csv](u-busybox-compilein-20261002.tar.gz.001.csv).
