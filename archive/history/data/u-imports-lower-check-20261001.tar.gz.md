# u-imports-lower-check-20261001.tar.gz

Recorded 2026-10-10 from `results/u-imports-lower-check-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U; stored allocation 417,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/README.md](../../../docs/history/toolchain-before-end-state/u-imports-native/README.md):

> `results/u-imports-ref-filter-kvm-20261001/guest.log` is the four-vCPU stock
> verifier check of the generated reference wrappers. A balanced `fget`/`fput`
> program loaded; a program that omitted `fput` failed with `Unreleased
> reference id=2`. Neither probe was attached or executed.
>
> Run `sh archive/experiments/u-imports/check-lower.sh results/u-lower-<run>
> results/u-imports-<run>/pairs.tsv` to check the LLVM import rename and its
> BTF extern name. The 2026-10-01 check is in
> `results/u-imports-lower-check-20261001/`.

Recorded command/input/tool observations:

- `u-imports-lower-check-20261001/eventfd/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-imports-lower-check-20261001/eventfd/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-lower-check-20261
- `u-imports-lower-check-20261001/eventfd/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-lower-check-20261

Observed results (source statements, including failed attempts):

- `u-imports-lower-check-20261001/object-btf.txt`: 'timeout' type_id=11 bits_offset=128
- `u-imports-lower-check-20261001.tar.gz:artifact-counts`: regular_files=23
- `u-imports-lower-check-20261001.tar.gz:artifact-counts`: member_bytes=2873410
- `u-imports-lower-check-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1
- `u-imports-lower-check-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 32 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 23 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-lower-check-20261001.tar.gz.001.csv](u-imports-lower-check-20261001.tar.gz.001.csv).
