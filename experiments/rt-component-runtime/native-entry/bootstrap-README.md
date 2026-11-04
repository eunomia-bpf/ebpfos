# Initial publication uses the compiled registration ledger

Fresh groups now start ABSENT at epoch zero and publish through one compiled
`set_bind`, including partial-activation reversal. Initial binding no longer
bypasses the group journal. The existing runtime initializer is exposed in
`tracing_set.h`; it is for fresh storage, never a reset of binding history.

KVM reproduces the previous bug with real descriptor exhaustion: one member
binds, the second returns EMFILE, and the group inverse refuses EBUSY. The
fixed six-entry group reverses the prefix, restores the descriptor slot,
retries successfully and rejects an inverse from the temporary incarnation.
All83 checks and a fresh119-check filesystem lifecycle regression pass.
[Analysis](bootstrap-analysis.md), [counterexample](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/counterexample.csv),
[fixed history](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/bootstrap.csv), [timings](../../../archive/experiments/rt-component-runtime/native-entry/bootstrap-data/timings.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-bootstrap \
  --source-group results/rt-busybox-load-20261014-03/source.bc.gz \
  --out results/rt-bootstrap-replay
python3 experiments/rt-component-runtime/native-entry/extract_setup.py --bootstrap \
  --run results/rt-bootstrap-replay \
  --regression results/rt-bootstrap-filesystem-regression-20261014-01 \
  --out /tmp/rt-bootstrap-tables
```

The descriptor shortage is a diagnostic on compiled initial publication; the
limit is restored before ordinary workloads. Native Linux runs separately.
Source bodies, field authority, layouts, image and compiler rules are unchanged.
The ledger still covers runtime entries; general source registrations and
all-user layout migration remain open.
