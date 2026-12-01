# e1-upstream-tags2-20261001.tar.gz

Recorded 2026-10-10 from `results/e1-upstream-tags2-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 6,799,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> | Run | Read blocker | Write blocker | Raw log |
> |---|---|---|---|
> | 1 | Arena pointer returned by allocation treated as scalar without the Clang 18 fallback cast | Same | `results/e1-upstream-20261001/guest.log` |
> | 2 | Arena argument to local subprogram lacked `arg:arena` BTF tag | Same | `results/e1-upstream-cast-20261001/guest.log` |
> | 3 | `may_goto` loop still exceeds jump-sequence analysis | Arena pointer return from local subprogram unsupported | `results/e1-upstream-tags2-20261001/guest.log` |

Recorded command/input/tool observations:

- `e1-upstream-tags2-20261001/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `e1-upstream-tags2-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-upstream-tags2-20261001/guest.log`: libbpf: prog 'e1_pipe_read': BPF program load failed: No space left on device
- `e1-upstream-tags2-20261001/guest.log`: libbpf: prog 'e1_pipe_read': failed to load: -28
- `e1-upstream-tags2-20261001/qemu-exit-code.txt`: 1
- `e1-upstream-tags2-20261001/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `e1-upstream-tags2-20261001/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `e1-upstream-tags2-20261001.tar.gz:artifact-counts`: regular_files=36
- `e1-upstream-tags2-20261001.tar.gz:artifact-counts`: member_bytes=14702007
- `e1-upstream-tags2-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8

The extract contains 47 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [e1-upstream-tags2-20261001.tar.gz.001.csv](e1-upstream-tags2-20261001.tar.gz.001.csv).
