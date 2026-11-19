# WK whole-kernel runs (history)

These folders hold the October whole-kernel (WK) census runs and their data, kept as records. Their runbook and status, which still described the October canonical tree and the `tools.eval run` controller as current, moved on 2026-11-15 to archive/history/2026-11-15-wk-whole-kernel-README.md and archive/history/2026-11-15-wk-whole-kernel-STATUS.md (operator: "旧的会误导的不要关闭, 要拆掉丢掉").

The current build, boot and measurement path is the one persistent tree: tools/aot/tree.mk through experiments/edit-loop/pipeline_run.sh and the measurement command. The `run`, `resume-open-image` and `hub-checks` evaluation commands are removed.

Their historical recovery and hub watch/CLI source is preserved in
[archive/tools/eval/whole_image](../../archive/tools/eval/whole_image/README.md).
The current hub module retains the configuration, scoped-library and saved-
report functions used by existing callers; those APIs stay at their original
paths. Archived entry fragments are historical records, not runnable aliases.
