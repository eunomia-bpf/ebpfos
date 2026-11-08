# A signal compatibility entry in the BusyBox component set

Load two compiled versions of original `sigaction_compat_abi`, switch its real
Linux entry while a caller is held, and remove its registration through the
compiled runtime. Run native Linux separately as the oracle.

This execution image has compatibility support disabled: Linux's original hook
is weak and empty. The measurement covers a real void-return entry and signal
lock context, not compatibility flag mutation. The five earlier components keep
their original source modules and field authority tables.

```sh
clang++-18 $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core passes support) \
  -std=c++17 -O2 tools/componentizer/component_link/context_object.cpp \
  -o /tmp/rt-context
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-sigabi \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_sigabi.py \
  --run results/NEW-RUN --out /tmp/NEW-TABLES
```

The guest compares installed handlers, masks and exact restoration through
Linux's x86-64 `rt_sigaction` record. A retained diagnostic shows why a whole
libc record was the wrong restoration observation: libc adds its own restorer
flag. Ordinary call timing remains instrumented. [Analysis and CSVs](sigabi-analysis.md)
retain actual program identities, all failed attempts, held-call histories,
independent journal comparisons and the separate native differential.
