# Refresh layout-stopped originals through the shared source command

Raw: `results/rt-source-refresh-20261018-01/`.

The current five layout stops retain an older task_struct definition:176
members versus178 in the current image. Recompile unmodified C against that
image's source headers rather than weakening the exact layout check. The
source command previously replaced only the C file path;its saved Kbuild
includes and forced headers could still select the preceding source tree.

The generic --source-tree option now moves saved source headers,forced
includes,source paths and source prefix maps together,while preserving build
configuration includes. Default replay and sibling source roots remain intact.
A real host Clang control demonstrates stale header constant103 versus fresh
142;two configured-tree and nine shared source/handoff controls pass. These
are host diagnostics,not execution. The five-name current-image source/load/
link/native differential replay is pending.
[Controls](source-refresh-20261018-01-data/host-controls.csv).

The91 historical pointer-return runtime refusals remain unsupported:the
replacement attach check and global-function exit checker both require scalar
returns. No pointer is hidden in an integer and no verifier rule changes.
The183 stronger trace-callback argument contracts also stay checked;an erased
void-pointer prototype does not establish the required payload lifetime.
