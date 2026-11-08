# BusyBox tracefs callback replacement

Build two versions of original `tracefs_d_revalidate`, load them through the
compiled component runtime, switch while a lookup is held, and remove the
entry through its recorded inverse. Native Linux runs in a separate guest.
The workload exercises ordinary tracefs files and event directories and keeps
one open file across all switches. Source layouts remain unchanged.

```sh
clang++-18 $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core passes support) \
  -std=c++17 -O2 tools/componentizer/component_link/context_object.cpp \
  -o /tmp/rt-context
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-tracefs \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_tracefs.py \
  --run results/NEW-RUN --out /tmp/NEW-TABLES
```

The seven-group mode retains all six preceding components. The diagnostic uses
one extra blocked signal bit, explicitly consumed before the next trial; it
never invents a real-time signal beyond Linux's supported range. Publication,
quiescent waits and entry inverses use the existing verified compiled C runtime.
Python only selects inputs, runs tools/guests and extracts the report.

[Analysis and CSVs](tracefs-analysis.md) record actual entry admission, BusyBox
calls, held-call epochs, persistent file identity, source and field-table
comparisons, separate-native results and instrumented timing. No new compiler
rule, verifier condition, native-set registration or KOperation is introduced.
