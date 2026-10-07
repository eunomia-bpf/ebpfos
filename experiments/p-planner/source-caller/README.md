# Historical native source-caller experiment

Native slot binding, fallback counters and the caller/substitution test device
are removed. The old [reports](../../../docs/history/toolchain-before-end-state/p-source-caller/README.md)
are archived evidence only. The arithmetic `source.c` remains a compiler
diagnostic input; there is no current native-caller execution recipe.

Current tests require complete compiled source closures and native Linux run
separately as the oracle. See [design](../../../docs/design.md).
