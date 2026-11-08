# Cancellation and one-entry recovery under BusyBox

Run separate native and compiled four-vCPU KVM guests using the retained L1
image and compiler:

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-recovery \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/rt-recovery-steps-new
python3 archive/experiments/rt-component-runtime/native-entry/extract_recovery.py \
  --run results/rt-recovery-steps-new --out /tmp/rt-recovery-tables
```

The compiled C runtime marks a paused compatible update for cancellation, then
reverses one published entry per invocation using its saved transaction token.
A failed inverse retains RECOVERY and its cursor. The old synchronous API
uses the same inverse steps. The test cancels prefixes zero through seven,
causes real typed inverse refusals by diagnostic journal damage, repairs only
the affected descriptor, and continues. BusyBox appends, copies and reads data
between forward and reverse steps. Native Linux performs the same 64 file
operations separately. Existing four-component switches and differentials run
again; see [analysis and CSVs](recovery-analysis.md).

The zone candidate is a separate load-only diagnostic:

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run_zone.py \
  --out results/rt-zone-entry-new
```

It selects the unmodified `__zone_watermark_ok` body and applies the existing
compiler. The measured actual entry rejects its unbounded incoming index;
no zone program is attached or executed. A BusyBox-scoped WK admission does
not supply that entry contract. No verifier condition or Linux source guard
is changed to make it pass.

These are compatible code updates on unchanged source layouts. Returning
between inverses does not bound an individual synchronous grace period,
recover after owner death, close every source registration, or migrate every
live object and alias. One cold owner retains descriptors throughout.
