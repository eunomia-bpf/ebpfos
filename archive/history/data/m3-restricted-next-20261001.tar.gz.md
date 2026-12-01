# m3-restricted-next-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-restricted-next-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/nbd-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/nbd-summary.md):

> NBD (`drivers/block/nbd.c`) produced one five-instruction, non-sleepable
> `BPF_PROG_TYPE_RAW_TRACEPOINT` program. Its generated PDU layout is 48 bytes
> with status at offset 28. The stock verifier in the real KVM guest loaded it
> (`fd=3`, guest exit 0):
> `results/m3-restricted-next-20261001/nbd-load-final/guest.log`.
> The same loader accepted both rebuilt null_blk programs:
> `results/m3-restricted-next-20261001/nullblk-load-final/guest.log`.

Recorded command/input/tool observations:

- `m3-restricted-next-20261001/nbd/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE '-DKBUILD_MODNAME="nbd"' -MD -MF /workspaces/repository/results/m3-restri
- `m3-restricted-next-20261001/nbd/arch/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-restricted-next-20261001/nbd/arch/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-restricted-next-20261001/nbd

Observed results (source statements, including failed attempts):

- `m3-restricted-next-20261001/nbd-load/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-next-20261001/nullblk-load-final/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-next-20261001/nbd/compile.log`: /workspaces/repository/kernel/drivers/block/nbd.c:2749:1: warning: returning 'unsigned int *' from a function with result type 'int *' converts between pointers to integer types with different sign [-Wpointer-sign]
- `m3-restricted-next-20261001/nbd/compile-attempt-0.log`: /workspaces/repository/kernel/drivers/block/nbd.c:2749:1: warning: returning 'unsigned int *' from a function with result type 'int *' converts between pointers to integer types with different sign [-Wpointer-sign]
- `m3-restricted-next-20261001/nbd-load/guest.log`: [    1.462546] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `m3-restricted-next-20261001/nbd-load-final/guest.log`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `m3-restricted-next-20261001/nbd-load-final/guest.log`: M3_RESTRICTED_LOAD_PASS programs=1
- `m3-restricted-next-20261001/nbd-load-final/provider-build.log`: context=softirq imports=0 rejected=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The headerless route inputs are interpreted from the [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/69661f1d0/tools/componentizer/context/build_route.py) and [consumer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/route_pass.cpp): callback (or `none`), request size, timer offset and status offset, with sizes and offsets in bytes. The linked CSV preserves the original cells under these names. These are archived configuration inputs to a retired native block-completion mechanism; they supply no current component authority. The guest load markers retain their historical load-only scope.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 369 regular files and read 98 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-restricted-next-20261001.tar.gz.001.csv](m3-restricted-next-20261001.tar.gz.001.csv).
