# Pipe-splice client build fails before guest execution

Recorded from `results/px1-splice-operations-transfer-20261010a/`. The native module builds, then G++ 13.3.0 refuses adjacent independent `if` statements on one line under `-Werror=misleading-indentation`. The [host diagnostics](px1-splice-operations-transfer-20261010a.build-attempt.csv) preserve the two conditions, compiler failure and warning-as-error status. Failed client source and tool versions remain compressed.

Current assessment: this is host fixture preparation, with no launched guest, pipe behavior or verifier verdict. Moving the second conditional onto its own line preserves the conditions without weakening warning flags. The [build-warning lesson](../../lessons/kbuild-misleading-switch-break.md) records the recurrence; the [producer report](../../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md) and separately recorded [completed run](px1-splice-operations-transfer-20261010b.md) retain successful native comparisons. Those results must not be assigned to this attempt.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
