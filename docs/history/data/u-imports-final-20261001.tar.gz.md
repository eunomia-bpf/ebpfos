# u-imports-final-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-final-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 1,794,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/README.md](../../../docs/history/toolchain-before-end-state/u-imports-native/README.md):

> The current inventory is `results/u-imports-final-20261001/`. Its import set
> differs from the 117-name baseline because the arch port and dummy argument
> packing changed concurrently. The four-unit admission retry is in
> `results/u-imports-admission-20261001/guest.log`; it uses source-derived
> programs and fails before verifier admission on remaining imports or sections.
> This is an admission probe, not execution or takeover of those components.

From [docs/history/m2-busybox-two-pipeline-recipes.md](../../../docs/history/m2-busybox-two-pipeline-recipes.md):

> ```sh
> sh experiments/m2-busybox-set/run-current.sh \
>   results/m2-whole-kernel-20261001/vmlinux-ir.bc \
>   /tmp/ebpfos-m2-lto-20261001/build/arch/x86/boot/bzImage \
>   results/u-imports-final-20261001/pairs.tsv \
>   results/m2-busybox-frontier-20261001/generator/lowering-table.tsv \
>   /tmp/ebpfos-m2-busybox-current-20261001
> test -e results/m2-busybox-current-20261001 || \
>   ln -s /tmp/ebpfos-m2-busybox-current-20261001 results/m2-busybox-current-20261001
> python3 experiments/m2-busybox-set/analyze-current.py \
>   --executed results/m2-busybox-set-20261001/executed-functions.tsv \
>   --rerun results/m2-busybox-current-20261001 \
>   --table results/m2-busybox-frontier-20261001/generator/lowering-table.tsv \
>   --report experiments/m2-busybox-set/current.md
> ```

Recorded command/input/tool observations:

- `u-imports-final-20261001/brd/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-imports-final-20261001/brd/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/brd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/u-imports-final-20261001/brd/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/u-imports-final-20261001/brd/bounds.s
- `u-imports-final-20261001/brd/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/brd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/u-imports-final-20261001/brd/brd.d -c /workspaces/repository/kernel/drivers/block/brd.c -o /workspaces/repository/results/u-imports-final-20261001/brd/brd.o
- `u-imports-final-20261001/brd/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/brd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/u-imports-final-20261001/brd/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/u-imports-final-20261001/brd/rq-offsets.s
- `u-imports-final-20261001/eventfd/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-imports-final-20261001/eventfd/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-final-20261001/eventfd/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/u-imports-final-20261001/eventfd/bounds.s
- `u-imports-final-20261001/eventfd/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-final-20261001/eventfd/eventfd.d -c /workspaces/repository/kernel/fs/eventfd.c -o /workspaces/repository/results/u-imports-final-20261001/eventfd/eventfd.o
- `u-imports-final-20261001/eventfd/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/eventfd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/u-imports-final-20261001/eventfd/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/u-imports-final-20261001/eventfd/rq-offsets.s

Observed results (source statements, including failed attempts):

- `u-imports-final-20261001/lock-pairs.tsv`: 4 data rows; columns: acquire, release, status
- `u-imports-final-20261001/sleep.tsv`: 123 data rows; columns: import, reachable_sleep, unknown_edge, sleep_target
- `u-imports-final-20261001/semantics/112.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/126.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/118.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/061.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/005.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/007.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/056.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/semantics/096.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001/pairs.tsv`: 1 data rows; columns: get, put, result
- `u-imports-final-20261001/bindings.tsv`: 172 data rows; columns: unit, import, status, btf_id

The extract contains 5,108 observation/field/table rows from 76 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 352 regular files and read 302 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-final-20261001/semantics/032.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/075.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/112.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/086.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/040.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/002.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/029.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/117.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/044.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/008.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/102.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/058.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/078.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/079.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/009.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/108.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/062.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/041.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/124.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/000.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/118.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/111.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/028.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/001.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/019.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/060.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/104.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/049.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/070.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/110.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/098.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/034.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/026.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/047.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/043.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/031.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/073.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/025.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/007.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/045.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/059.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/109.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/050.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/087.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/061.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/042.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/052.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/091.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/069.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/084.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/048.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/027.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/006.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/003.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/092.json: JSON parsing failed; preserved diagnostic lines only
- u-imports-final-20261001/semantics/105.json: structured text exceeds the preview; full table extraction pending
- u-imports-final-20261001/semantics/046.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [u-imports-final-20261001.tar.gz.key-001.csv](u-imports-final-20261001.tar.gz.key-001.csv).
