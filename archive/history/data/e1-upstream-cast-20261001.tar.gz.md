# e1-upstream-cast-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-upstream-cast-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 6,705,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> | Run | Read blocker | Write blocker | Raw log |
> |---|---|---|---|
> | 1 | Arena pointer returned by allocation treated as scalar without the Clang 18 fallback cast | Same | `results/e1-upstream-20261001/guest.log` |
> | 2 | Arena argument to local subprogram lacked `arg:arena` BTF tag | Same | `results/e1-upstream-cast-20261001/guest.log` |
> | 3 | `may_goto` loop still exceeds jump-sequence analysis | Arena pointer return from local subprogram unsupported | `results/e1-upstream-tags2-20261001/guest.log` |

Recorded command/input/tool observations:

- `e1-upstream-cast-20261001/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `e1-upstream-cast-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-upstream-cast-20261001/guest.log`: PROGRAM e1_pipe_write FAIL fd=-2
- `e1-upstream-cast-20261001/qemu-exit-code.txt`: 1
- `e1-upstream-cast-20261001/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `e1-upstream-cast-20261001/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `e1-upstream-cast-20261001/guest.log`: processed 62 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `e1-upstream-cast-20261001/guest.log`: LOAD_RESULT -22

The extract contains 11 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-upstream-cast-20261001.tar.gz.key-001.csv](e1-upstream-cast-20261001.tar.gz.key-001.csv).
