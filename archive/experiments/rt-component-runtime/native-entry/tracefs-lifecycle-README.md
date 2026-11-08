# Tracefs object lifetime across component switches

Run the existing seven components while retaining real eventfs directory and
file references across eight switches. After each switch, remove a disabled
dynamic event through Linux's tracing interface, reject cached child lookups,
recreate its name, and distinguish the new directory from the retained old
one. Native Linux runs separately with the same operations.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-tracefs \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-tracefs-lifecycle \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_tracefs_lifecycle.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION --out /tmp/NEW-TABLES
```

Build `/tmp/rt-context` as in the [preceding README](tracefs-README.md).
The dynamic event uses the executable file offset of BusyBox's actual ELF
entry; the test never enables the probe. Linux owns event creation and deletion.
C++ only drives syscalls and observes the compiled runtime. Python orchestrates
tools, guests and reports. The existing verified C runtime performs publication,
quiescent waits and entry inverses; no product algorithm changes here.

[Analysis and CSVs](tracefs-lifecycle-analysis.md) retain actual freed-bit
rejections, object and path results, held calls, callback multiplicity,
source/authority comparisons, admission and timings. This does not change
layouts, discover source registrations or add a replaced function.
