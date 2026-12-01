# m3-vq-inventory-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-vq-inventory-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 4,673,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtqueue-inventory-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtqueue-inventory-summary.md):

> `tools/componentizer/context/inventory_vq.py` scans unchanged driver C for
> virtqueue registration, compiles each source through its saved x86 Kbuild
> command, checks callback definitions and store sites in LLVM IR, and extracts
> recursive closure imports. Raw commands, IR, logs and full table:
> `results/m3-vq-inventory-20261001/automated/`.

Recorded command/input/tool observations:

- `m3-vq-inventory-20261001/drivers_char_virtio_console/sources/drivers/char/virtio_console/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linu
- `m3-vq-inventory-20261001/drivers_scsi_virtio_scsi/sources/drivers/scsi/virtio_scsi/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/comp
- `m3-vq-inventory-20261001/drivers_block_virtio_blk/sources/drivers/block/virtio_blk/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/comp

Observed results (source statements, including failed attempts):

- `m3-vq-inventory-20261001/drivers_char_virtio_console/sources/drivers/char/virtio_console/forms.tsv`: rows=37
- `m3-vq-inventory-20261001/drivers_char_virtio_console/sources/drivers/char/virtio_console/forms.tsv`: counts.kind.module_asm=4
- `m3-vq-inventory-20261001/drivers_char_virtio_console/sources/drivers/char/virtio_console/forms.tsv`: counts.kind.asm=33
- `m3-vq-inventory-20261001.tar.gz:artifact-counts`: regular_files=67
- `m3-vq-inventory-20261001.tar.gz:artifact-counts`: member_bytes=23868414
- `m3-vq-inventory-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=5

The extract contains 517 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 67 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-vq-inventory-20261001.tar.gz.001.csv](m3-vq-inventory-20261001.tar.gz.001.csv).
