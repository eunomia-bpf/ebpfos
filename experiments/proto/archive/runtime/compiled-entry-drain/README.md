# Closing a compiled entry gate before replacing two helpers

**Question.** Can an admitted BPF entry gate exclude late callers during a
failed two-helper publication, and must the publisher also wait for a caller
that entered before closure?

**Setup.** A C++ BPF caller holds a permit in an atomic word containing a
closed bit and active-call count. A test kfunc pauses it before two real global
helper calls. On other CPUs, compiled entries close the gate and attempt
48 late calls per trial, across publication and rollback. Candidate A attaches;
candidate B is rejected because an original-version extension occupies B.
Sixteen trials patch while the old caller remains held; sixteen controls
release and join it before patching. A separate native Linux KVM boot uses
the same gate/body and static calls as the functional comparison.

**Result.** Per guest, all 1,536 late attempts are denied without running
either helper. Closing alone leaves one active caller; all 16 such callers
later use new A / original B and leave A's state change after rollback.
All 16 drained controls use original / original and preserve unchanged state
through rollback. Reopened original calls and later successful new calls work
in all trials. The 96 completed calls / 192 helper calls per guest match;
locals, counts, gate state and timeout checks report zero errors. The compiled
base reports zero recursion misses. All 97 loads admit under unchanged budgets.

**What it teaches.** A compiled gate can stop new entries in this schedule.
Closure and completion of existing calls are separate conditions: publication
must wait for both before changing the helper bindings. This diagnostic adds
atomic accounting per entry and does not establish the design's zero-cost
ordinary calls or a general runtime switching protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [admission](admission.csv), [attempts](attempts.csv) and
[updated lesson](../../../../../archive/lessons/px1-entry-gate-existing-sleepers.md).
Measured raw: `results/proto-compiled-entry-drain-20261011-03/`.
Earlier host-only build failures: the same prefix ending `-01/` and `-02/`.
All raw output is compressed.

```sh
python3 experiments/proto/archive/runtime/compiled-entry-drain/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/compiled-entry-drain/extract.py --run results/NEW-RUN
```

The runner reuses the existing image and retained small header archive named
in `run.py` (`--headers` selects another complete archive). No canonical
IR/BTF or image is copied. No product or kernel code changes.
Next question: a caller racing closure after reading the gate word but before
its compare/exchange acquires a permit.
