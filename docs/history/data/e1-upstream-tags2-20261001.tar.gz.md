# e1-upstream-tags2-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-upstream-tags2-20261001.tar.gz`. Run date 2026-10-01 (name); lane E1; stored allocation 6,799,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> | Run | Read blocker | Write blocker | Raw log |
> |---|---|---|---|
> | 1 | Arena pointer returned by allocation treated as scalar without the Clang 18 fallback cast | Same | `results/e1-upstream-20261001/guest.log` |
> | 2 | Arena argument to local subprogram lacked `arg:arena` BTF tag | Same | `results/e1-upstream-cast-20261001/guest.log` |
> | 3 | `may_goto` loop still exceeds jump-sequence analysis | Arena pointer return from local subprogram unsupported | `results/e1-upstream-tags2-20261001/guest.log` |

Recorded command/input/tool observations:

- `e1-upstream-tags2-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-upstream-tags2-20261001/qemu-exit-code.txt`: 1

The extract contains 7 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- e1-upstream-tags2-20261001/guest.log: 4263391 bytes of text not read

CSV extracts: [e1-upstream-tags2-20261001.tar.gz.key-001.csv](e1-upstream-tags2-20261001.tar.gz.key-001.csv).
