# Three BusyBox components with the actual allocator entry

`--busybox-allocator` adds the original `pcpu_block_update` to the two existing
components. Twelve original Linux entries now execute in one guest, in three
independently published components. The allocator owns live integer metadata,
uses one object per version and binds its actual typed kernel entry. Eight
switches begin with an old allocator call held in flight. Removal leaves the
other components published and does not restore completed source work.

Separate native/compiled KVM runs pass 181 checks, including 64 complete state
comparisons against actual native allocator calls. A fresh prior candidate
cleanup run passes 161 checks. [Analysis](allocator-analysis.md),
[checks](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/checks.csv), [switches](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/allocator-trials.csv),
[fields](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/fields.csv), [timings](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/timings.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-allocator \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/rt-allocator-entry
python3 experiments/rt-component-runtime/native-entry/extract_allocator.py \
  --run results/rt-allocator-entry --out /tmp/rt-allocator-tables
```

The runner reads the matching image's original `mm/percpu.o` in place. The
existing C++ MC lifter lowers its two TZCNT operations before the closed-source
ABI/type audit. The adapter uses the resulting BPF target; normal source type
and ABI checks remain. The retained component/runtime compiler bundles and
L1 image are unchanged. No new compiler rule, KOperation or native import is
needed by this closed leaf.

`allocator_control.h` provides object preparation, gated children, workloads
and observations. Loading, binding, switching, quiescence and removal use the
existing compiled C runtime. BusyBox mount/copy/compare/unmount workloads run
between switches. A separate native-only pair of observers captures 32 actual
before/after states; private compiled replays compare all eight fields for
both versions. Those replays are distinct from actual entry execution.

The historical filesystem/rseq raw directories may retire after publication.
`extract_multi.py` uses their committed extracts from `multi-data/` through
`extract_setup.py --saved-regression`. Current execution checks still consume
the current raw outputs; historical table reuse is not fresh execution.

The live type stays 32 bytes. This establishes compatible entry replacement,
not migration of every real allocator object and alias. Full source effects,
complete compiled object preparation and incompatible all-user migration stay
open. Instrumented timings do not establish zero-cost ordinary calls.
