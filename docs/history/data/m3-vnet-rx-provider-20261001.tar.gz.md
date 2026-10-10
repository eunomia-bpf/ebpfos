# m3-vnet-rx-provider-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-vnet-rx-provider-20261001.tar.gz`. Run date 2026-10-01 (name); lane M3; stored allocation 3,076,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-rx-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-rx-live-summary.md):

> The earlier virtio-net config IRQ takeover also passed all four phases in
> this kernel build, confirming both generated routes coexist. Raw provider
> and route IR: `results/m3-vnet-rx-provider-20261001/`; stock-verifier load:
> `results/m3-vnet-rx-provider-load-20261001/guest.log`; live kernel build
> and guest: `results/m3-vnet-rx-live-20261001/`; config regression:
> `results/m3-vnet-config-regress-20261001/guest.log`.

Recorded command/input/tool observations:

- `m3-vnet-rx-provider-20261001/x86/sources/drivers/net/virtio_net/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KE

Observed results (source statements, including failed attempts):

- `m3-vnet-rx-provider-20261001/filter.log`: context=irq imports=0 rejected=0
- `m3-vnet-rx-provider-20261001/x86/sources/drivers/net/virtio_net/forms.tsv`: rows=281
- `m3-vnet-rx-provider-20261001/x86/sources/drivers/net/virtio_net/forms.tsv`: counts.kind.module_asm=4
- `m3-vnet-rx-provider-20261001/x86/sources/drivers/net/virtio_net/forms.tsv`: counts.kind.asm=277
- `m3-vnet-rx-provider-20261001.tar.gz:artifact-counts`: member_bytes=10497818
- `m3-vnet-rx-provider-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3
- `m3-vnet-rx-provider-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m3-vnet-rx-provider-20261001/route.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-vnet-rx-provider-20261001/owner-bind.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-vnet-rx-provider-20261001.tar.gz.001.csv](m3-vnet-rx-provider-20261001.tar.gz.001.csv).
