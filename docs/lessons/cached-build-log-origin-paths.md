# Cached build logs keep the producer's source paths

The [October16 scheduler binding replay and CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T055459Z/cached-origin.md)
reads a restored `types.so` command whose source operand names the concurrent
BusyBox snapshot. Both have the same523bda0f7 source content. Replacing only
the current scheduler path misses that operand, builds the old plugin, and
correctly gets an unknown-pass refusal when invoking the proposed new mode.
The initial compiler and refusal logs are retained; no KVM call occurs.

Select the actual source operand in a replayed command and replace it with
the intended frozen candidate source and headers. A cached result's original
argv is historical producer evidence, not proof that a command ran in the
current directory. Preserve that distinction rather than changing old log
headers or disabling valid content-addressed reuse. Compiler success alone
does not establish that the intended change was compiled.
