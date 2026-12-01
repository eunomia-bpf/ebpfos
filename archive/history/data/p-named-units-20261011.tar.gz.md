# p-named-units-20261011.tar.gz

Recorded 2026-10-10 from `results/p-named-units-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Named extraction CSV, raw
> `results/p-named-units-20261011.tar.gz`: LLVM 18.1.3; only three requested
> canonical bodies extracted, with the initial three wrong selections retained.
> Use the C++ reader's `--select-function pit_timer_init,tsc_cs_tick_stable,___ratelimit`.
> Both timer bodies force IF on without saving its incoming value; the rate
> limiter passes merged saved flags to a scalar callee. These require entry or
> interprocedural IRQ contracts, not the existing local save/restore rule.
> The raw retains the initial missing-include build failure and corrected build;
> no BPF code generation, load or execution ran. WK alone measures the image.

Recorded command/input/tool observations:

- `p-named-units-20261011/build-command.txt`: clang++-18 -O2 -I/usr/lib/llvm-18/include -std=c++17 -fno-exceptions -funwind-tables -D_GNU_SOURCE -D__STDC_CONSTANT_MACROS -D__STDC_FORMAT_MACROS -D__STDC_LIMIT_MACROS -L/usr/lib/llvm-18/lib -lLLVM-18 -std=c++17 -I kernel/tools/lib -I kernel/tools/include tools/componentizer/whole_kernel/batch_units.cpp /workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a -lelf -lz -lzstd -o /tmp/p-irq-scope-20261011/named-units
- `p-named-units-20261011/commands.txt`: WK_UNITS=/tmp/p-irq-scope-20261011/named-units python3 tools/componentizer/whole_kernel/test_batch_selection.py
- `p-named-units-20261011/commands.txt`: /tmp/p-irq-scope-20261011/named-units --input /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc --select-function pit_timer_init,tsc_cs_tick_stable,___ratelimit --out results/p-named-units-20261011/named

Observed results (source statements, including failed attempts):

- `p-named-units-20261011/build-missing-includes.log`: tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-named-units-20261011/build-missing-includes.log`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 24 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-named-units-20261011.tar.gz.001.csv](p-named-units-20261011.tar.gz.001.csv).
