# u-imports-lower-check-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-lower-check-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 417,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/README.md](../../../docs/history/toolchain-before-end-state/u-imports-native/README.md):

> Run `sh experiments/u-imports/check-lower.sh results/u-lower-<run>
> results/u-imports-<run>/pairs.tsv` to check the LLVM import rename and its
> BTF extern name. The 2026-10-01 check is in
> `results/u-imports-lower-check-20261001/`.

Recorded command/input/tool observations:

- `u-imports-lower-check-20261001/eventfd/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-imports-lower-check-20261001/eventfd/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/bounds.s
- `u-imports-lower-check-20261001/eventfd/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/eventfd.d -fpass-plugin=/workspaces/repository/results/u-imports-lower-check-20261001/lower.so -fpass-plugin=/workspaces/repository/results/u-imports-lower-check-20261001/unit.so -c /workspaces/repository/kernel/fs/eventfd.c -o /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/eventfd.o
- `u-imports-lower-check-20261001/eventfd/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/u-imports-lower-check-20261001/eventfd/rq-offsets.s

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 23 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-lower-check-20261001.tar.gz.key-001.csv](u-imports-lower-check-20261001.tar.gz.key-001.csv).
