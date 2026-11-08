# Timestamp normalization as a BusyBox component

Compile two versions of original `set_normalized_timespec64`, load their
source-derived field authority before verification, bind the actual exported
entry, and switch during a real file timestamp update. Seven preceding groups
remain published. Native Linux runs separately.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-tracefs-lifecycle \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-timestamp \
  --context-tool /tmp/rt-context \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_timestamp.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION --out /tmp/NEW-TABLES
```

Build the context tool as in [tracefs-README.md](tracefs-README.md). No new
KOperation or native boundary entry is added. The compiler reads the matching
Linux source unit in place. Product code is the original C function and the
compiled C runtime; C++ drives syscalls and observes results, and Python
orchestrates tools, guests and reports.

The guest retains a ramfs file across eight switches, compares exact atime/mtime
updates and EINVAL behavior, checks supported monotonic and refused coarse-clock syscalls, and changes
only its own guest realtime clock and time offset to exercise normalization arithmetic.
BusyBox repeatedly updates a real ramfs file. Ramfs reaches the original normalizer; tmpfs uses a different multi-grained timestamp path. The diagnostic checks both actual
output fields against each invocation's input, including signed borrow and
carry; times from independent clocks are not equated across boots.

This retained L1 disables POSIX timers. The test preserves EINVAL from the
coarse clock and ENOSYS from libc's `clock_adjtime` route, then uses the
available raw `adjtimex` syscall for its guest-only offset.

[Analysis and CSVs](timestamp-analysis.md) record the measured scope and
limitations. Source layouts remain unchanged. The source performs no
registrations; its entry binding is owned by the runtime's existing journal.
