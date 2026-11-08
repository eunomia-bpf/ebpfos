# Declared native calls and candidate cleanup

This is a loading and linking control for original `randomize_page`, followed
by the existing five-component BusyBox switch test. The actual replacement
entry refuses: this L1 image registers the native `get_random_u64` dependency
for component SYSCALL programs, while replacement uses TRACING programs.
No randomization entry is published and the replaceable count stays fourteen.

```sh
clang++-18 $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core passes support) \
  -std=c++17 -O2 tools/componentizer/component_link/context_object.cpp \
  -o /tmp/rt-context
python3 tools/componentizer/component_link/test_context_object.py --tool /tmp/rt-context
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-random \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_random.py \
  --run results/NEW-RUN --out /tmp/NEW-TABLES
```

The existing compiled C candidate batch first handles an empty refused
preparation, then loads two private SYSCALL variants. A delayed cleanup
refuses without closing either. A second actual-entry refusal reverses both
prepared descriptors, while every active component journal stays unchanged.
Both private versions execute on scalar argument pairs recorded from actual
native BusyBox execs. Their random results are checked against the native
RNG word observed during each invocation; independent guests' random words
are not equated. Private execution receives no live replacement credit.

The C++ component packager now keeps only declared program roots in entry
sections. A generated loop helper that inherited its parent's tracing
section moves to `.text`; native declarations stay in `.ksyms`. The focused
host regression rejects the old packager and passes the repair. This runner
builds the repaired packager for the new candidate. `--context-tool PATH`
also applies a selected packager to the existing five groups; the final
measurement uses that option for the complete regression.

[Analysis and CSVs](random-analysis.md) retain all failed attempts, the
unchanged entry-context restriction, private execution scope, observed
random words, successful cleanup and the BusyBox differential. No native
registration, verifier condition, budget or KOperation changes.
