# Close the unterminated current-task refusal guard

The reported rung1 Native failure at `function_entries.c:195` (exit1 after
508.602seconds) and its adoption through LINK kernel commit
`3ed558e8ec7111f78560099c6a0def8c252660da` are recorded in
[native-entry-loops](../native-entry-loops/analysis.md). This record covers what
that repair does not reach: the same deletion mechanism broke a second file, and
the ordinary native prerequisite cannot reach the class at all.

`fab85d877f6c8e4890118ff5d7a4b428c0b590d9` removed the current-task id refusal
inside `#ifndef CONFIG_X86` and left the terminating line spelled `##endif`. That
line does not close the guard, so Clang reports
`error: unterminated conditional directive` at `kernel/ebpfos/koperation.c:980`
(archived in `objects-before.log.gz`). The rung1 configuration
(`# CONFIG_EBPFOS_KOPERATION is not set`) never compiles this translation unit,
which is why the ordinary native build stays silent about it and why the handoff
showed only one error. Any configuration that enables KOperations —
`configs/ebpfos.config`, `experiments/aot/section/kernel.config`,
`experiments/measure/ladder/06-full.config` — fails while compiling
`kernel/ebpfos/koperation.o`.

Kernel fix `102ae46c637e26bda7b70c5a96abed192ef80adc` restores `#endif` and only
that; no deleted check is restored, nothing else in the file was edited, and the
kernel push preceded the parent gitlink. Because `kernel/ebpfos/Kconfig` gates the
object on `CONFIG_EBPFOS_KOPERATION`, Kbuild skips it under the rung1 configuration,
so the focused check compiled the real target with `-DCONFIG_EBPFOS_KOPERATION`
under the retained recipe: exit0, zero errors, exact argv in `object-after-argv.json`
and the full log in `object-after.log.gz`. The canonical production
`--native-only` command then completed twice after the repair, both exit0, the
second with its full log captured (`native-after.log.gz`,0 errors,8m27.491s wall)
and its status in `native-after-status.json.gz`; it produced
`/workspaces/repro-inputs/native.bzImage`, `native.vmlinux` and the build tree
`vmlinux`/`bzImage`. No full rung was duplicated, no healthy process interrupted,
and the earlier memory prerequisite (22GiB available) was observed before each
start. This Native pass is a prerequisite, not a Source or A/B verdict.

## Class sweep and limits

Refusal deletion leaving an unwritable statement position is now the third
occurrence of one mechanism (`verifier.c`, `function_entries.c`, `koperation.c`),
so all 62 kernel `.c`/`.h` files touched by the refusal-deletion campaign were
checked for the two syntax shapes it produces: a `for`/`if`/`while`/`switch` header
whose next statement is a closing brace, and a malformed or unbalanced
preprocessor directive. Run against committed HEAD bytes, the first sweep
reproduces exactly the reported `function_entries.c` bodyless `for` and the second
reproduces exactly this `##endif`; both return zero findings against the repaired
tree. No third defect of either shape remains in the campaign's files.

Two redefinition errors appeared only when objects were compiled with every config
symbol forced on at once (`ebpfos_ptview_text_poke`/`ebpfos_ptview_mm` in
`ptview.c`, `ebpfos_prog_native_result2` through `koperation_native_results.h`).
Both are artifacts of that forced setting, not campaign damage: `ptview.c` uses
`mm->context.ptview`, which `arch/x86/include/asm/mmu.h` declares only under
`CONFIG_EBPFOS_PTVIEW`, and each object compiles cleanly under its own gate
(`-DCONFIG_EBPFOS_PTVIEW`, `-DCONFIG_EBPFOS_KOPERATION`), so no source change was
made for them. The sweeps cover only these two shapes in campaign-touched files;
they are not a whole-kernel syntax proof and claim no immutable snapshot of the
shared worktree. Kernel boot, completed Source and the A/B verdict remain pending;
the retained Native49/AOT51 results are unchanged.
