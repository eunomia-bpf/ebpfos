# m3-restricted-next-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-restricted-next-20261001.tar.gz`. Run date 2026-10-01 (name); lane M3; stored allocation 54,407,168 bytes.

The existing committed analysis describes the experiment and its inputs:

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
- `m3-restricted-next-20261001/nullblk-route-generic/route.tsv`: rows=1
- `m3-restricted-next-20261001.tar.gz:artifact-counts`: member_bytes=128596724
- `m3-restricted-next-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3
- `m3-restricted-next-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=21

The extract contains 818 observation/field/table rows from 31 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 369 regular files and read 98 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m3-restricted-next-20261001/nullblk-route-generic/route.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nbd-provider/layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nbd-load/provider/layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nbd-route/route.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nullblk-load-final/provider/layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nullblk-live/route/route.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nullblk-live/provider/layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-restricted-next-20261001/nullblk-regression/layout.tsv: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-restricted-next-20261001.tar.gz.001.csv](m3-restricted-next-20261001.tar.gz.001.csv).
