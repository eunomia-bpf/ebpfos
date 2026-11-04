# Restoring request state cannot retract pipe bytes already read

**Question.** After another process consumes a successful pipe write, can
restoring the component's earlier request state make rollback invisible?

**Setup.** A native module changes four local request fields and writes to
a real Linux pipe. A separate reader process consumes none, one byte, or
the whole payload and acknowledges that observation before an injected EIO.
Three methods restore local fields only, also drain unread pipe output, or
fail before writing as a control. All retry from the restored entry state.
Three methods × one/seven bytes × three consumption plans × two distinct
byte patterns × two repeats give 72 KVM cases. The reader retains its early
bytes and reads the remainder through EOF after the retry.

**Result.** All 72 cases restored the saved fields exactly and ended with
successful retry results. Local-only restoration duplicated the whole payload
in all 24 cases. Draining unread output removed 56 bytes, but all 16 drain
cases with prior consumption still repeated that consumed prefix. The eight
drain cases without prior consumption and all 24 pre-write controls delivered
one copy. Readers received 424 bytes versus 288 for one copy per request.

**What it teaches.** Restoring component state and discarding unread output
cannot restore a separate process's observation. An unread-byte drain works
here only with a parked reader and one writer; it is not a generic inverse
for Linux pipe writes. This is a native rollback diagnostic with an injected
failure, not BTF migration or actual code replacement. See [analysis](analysis.md),
[CSV](measurements.csv), [rollback lesson](../../../../../archive/lessons/px1-rollback-consumed-pipe.md)
and [reader-buffer lesson](../../../../../archive/lessons/px1-reader-history-buffer-bound.md).

**Raw paths.** `results/px1-rollback-consumed-pipe-20261010a/` retains a failed
client build and its source, 3,112 compressed bytes; no guest ran in that
attempt. `results/px1-rollback-consumed-pipe-20261010b/` retains the passing
build/KVM output, 20,674 compressed bytes. The adjacent 22,761-byte CSV includes
all cases, verdicts, totals, the build failure and one exact serial reassembly.
Raw is retained. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/rollback-consumed-pipe --out results/px1-rollback-consumed-pipe-new
python3 experiments/proto/archive/runtime/rollback-consumed-pipe/extract.py --run results/px1-rollback-consumed-pipe-new --out /tmp/rollback-consumed-pipe.csv
```

Next question: if another component writes to the same pipe before rollback,
can draining unread bytes remove only the failed component's output?
