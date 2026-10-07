# Historical per-function admission experiment

The native-entry/arena/poll-route compiler and loader have been removed.
The previous [README](../../docs/history/toolchain-before-end-state/f-native-entries/README.md)
and [status](../../docs/history/toolchain-before-end-state/f-native-entries/STATUS.md)
are archived measurements, not an available execution pipeline.

`summarize.py` remains a read-only report over old logs. Current compilation
uses the C++ splitter, idiom passes and compiled component linker. Current
coverage requires the whole source closure, stock admission and separate
native/BPF differential execution; see [M2](../m2-busybox-set/STATUS.md).
