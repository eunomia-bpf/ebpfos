# u-imports-loader-c-ramfs-kvm-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-loader-c-ramfs-kvm-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 22,142,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/P-MACHINE-C-ROOTS.md](../../archive/experiments/u-imports/P-MACHINE-C-ROOTS.md):

> Two focused C expansions show the next boundary. Adding same-build
> `fs/seq_file.c` resolves debugfs's `single_open` import but stops on
> `seq_file_cache` state (`results/u-imports-loader-c-debugfs-20261002/`).
> Adding `mm/mmap.c` resolves ramfs's `mm_get_unmapped_area` import. Without
> the new root rule, that trial emits an ELF whose first KVM loader failure
> moves to `__traceiter_vm_unmapped_area` (raw
> `results/u-imports-loader-c-ramfs-kvm-20261002/guest.log`). With the rule,
> two traceiter C functions stay in the closure and expose four writable
> static-call/tracepoint globals; codegen stops on unadmitted state (raw
> `results/u-imports-machine-c-ramfs-linked-20261002/`). These are counted
> state boundaries, not native donor bindings or measured runtime `D_L`.

Recorded command/input/tool observations:

- `u-imports-loader-c-ramfs-kvm-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-loader-c-ramfs-kvm-20261002/guest.log`: libbpf: failed to find BTF for extern '__traceiter_vm_unmapped_area': -2
- `u-imports-loader-c-ramfs-kvm-20261002/guest.log`: OPEN_FAIL -2
- `u-imports-loader-c-ramfs-kvm-20261002/qemu-exit-code.txt`: 1
- `u-imports-loader-c-ramfs-kvm-20261002/guest.log`: [    1.252565] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `u-imports-loader-c-ramfs-kvm-20261002/guest.log`: [    1.657888] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `u-imports-loader-c-ramfs-kvm-20261002.tar.gz:artifact-counts`: regular_files=24
- `u-imports-loader-c-ramfs-kvm-20261002.tar.gz:artifact-counts`: member_bytes=27763841
- `u-imports-loader-c-ramfs-kvm-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-loader-c-ramfs-kvm-20261002.tar.gz.001.csv](u-imports-loader-c-ramfs-kvm-20261002.tar.gz.001.csv).
