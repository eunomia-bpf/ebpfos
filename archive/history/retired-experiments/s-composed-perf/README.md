# Compiled-call performance diagnostics

Repository rules: [CONTRIBUTING.md](../../../../CONTRIBUTING.md). End-state architecture:
[design.md](../../../../docs/design.md).

Native function substitution, caller slots, argument/result bridges, takeover,
fallback and their benchmark-image/guest recipes are removed. Their earlier
measurements remain in Git history and archived raw results; they are not
current admission or end-state execution evidence.
[Removal inventory](../../2026-10-06-transitional-removal.md).

## Retained fixtures

- `caller.bpf.c`, `callee.c` and `check-link.sh`: compiled-to-compiled direct
  and transitive linking, incompatible ABI and ambiguous-export diagnostics.
- `time-source.cpp`: C++ LLVM instrumentation of a directly linked compiled
  source body; no native binding or fallback.
- `timer-trigger.bpf.c`, `timer-state.h` and `measure.c`: stock test triggers
  and timing fixtures, with native BusyBox run separately as an oracle.
- `bitfield-abi.cpp`, `bitfield-layouts.c` and aggregate-result fixtures:
  source ABI/layout diagnostics and independent native oracle inputs.
- `gate-regression.c`: retained component-graph gate reference-model test;
  no native function substitution.
- Python summaries and boundary/timing tests: parsers of historical reports,
  not code producers or live native-call counters.

Run the retained host link diagnostic with current LLVM:

```sh
sh archive/history/retired-experiments/s-composed-perf/check-link.sh \
  .build/u-endstate-compiler/link-host-test
python3 archive/history/retired-experiments/s-composed-perf/test-boundaries.py
python3 -m unittest discover -s archive/history/retired-experiments/s-composed-perf -p 'test_*.py'
```

Host diagnostics do not establish stock admission or execution. Current
closure tests must link the complete source closure, admit it with the stock
verifier and compare four-vCPU KVM execution against native Linux run
separately. Component switching still needs the compiled runtime, migration,
quiescence and rollback proof; historical route timings establish none of it.
