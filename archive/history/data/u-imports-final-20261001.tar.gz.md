# u-imports-final-20261001.tar.gz

Recorded 2026-10-10 from `results/u-imports-final-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/README.md](../../../docs/history/toolchain-before-end-state/u-imports-native/README.md):

> The current inventory is `results/u-imports-final-20261001/`. Its import set
> differs from the 117-name baseline because the arch port and dummy argument
> packing changed concurrently. The four-unit admission retry is in
> `results/u-imports-admission-20261001/guest.log`; it uses source-derived
> programs and fails before verifier admission on remaining imports or sections.
> This is an admission probe, not execution or takeover of those components.

Recorded command/input/tool observations:

- `u-imports-final-20261001/brd/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-imports-final-20261001/brd/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/brd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/u-imports-final-20261001/brd/bounds.d
- `u-imports-final-20261001/brd/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/u-imports-final-20261001/brd/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/u-imports-final-20261001/brd/brd.d -c

Observed results (source statements, including failed attempts):

- `u-imports-final-20261001/sleep.tsv`: rows=123
- `u-imports-final-20261001/semantics/090.log`: /workspaces/repository/kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `u-imports-final-20261001.tar.gz:artifact-counts`: member_bytes=19656626
- `u-imports-final-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `u-imports-final-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 352 regular files and read 303 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Source-probe recovery: the [supplemental CSV](u-imports-final-20261001.tar.gz.diagnostics.csv) preserves declaration names and types, parameter fields, direct attribute kinds and node-kind counts from the previously rejected AST streams. Each nonempty stream was decoded through its final value; separate pretty-printed objects retain separate declaration ordinals and original starting lines. Node-kind counts describe the AST tree and exclude `referencedDecl` summaries. Empty files remain explicit no-output observations, without inferred successful probes. The historical `discover.py` requests filtered Clang AST JSON, and `semantics.cpp::documents` already accepts consecutive objects; the later reporting reader incorrectly expected one complete JSON value per file.

The same supplement gives the lock table its writer-defined `acquire`, `release` and `status` fields. `bind.c` leaves unmatched acquisition and pending pointer/IRQ guard contracts explicit. These are proposed native-import contracts, not live reference authority or successful lock admission. The original extract remains intact; its earlier parse/header classifications are historical reader observations. These recoveries resolve the remaining extraction hold.

This run compiled the eventfd, pipe, block-device and dummy translation units and inventoried their undefined symbols against the native image, then inspected source annotations, proposed wrappers and possible sleeping-call reachability. Its adjacent extracts retain those diagnostics and source-probe outcomes. The separately cited admission attempt stops before verifier admission. The native-import architecture is retired; these source declarations do not support current compiler admission or eBPF execution. No compiler, guest or semantics consumer was rerun for this recovery.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-final-20261001.tar.gz.001.csv](u-imports-final-20261001.tar.gz.001.csv).
