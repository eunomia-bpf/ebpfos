# Exec removes a blocked thread while an inherited file can survive

**Question:** If a sibling calls `execve` while a reader sleeps, does exec
unwind that read, and can a descriptor without `FD_CLOEXEC` keep its old object
alive in the new process image?

**Setup:** A child reader thread sleeps in a native ring or linear pipe-like
object. Child main re-execs `/client`. The reader descriptor either has
`FD_CLOEXEC` or has that flag cleared. Parent drops its reader alias before
exec and keeps the writer for inspection. The new image reports its descriptor
state, then uses any surviving reader for a separate data read. Six cases per
layout/flag combination in real four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 24 cases passed. Exec unwound every original wait with internal
`-ERESTARTSYS`; the old reader thread disappeared and no old read completion
was reported. All twelve descriptors without close-on-exec retained their
original layout and method, successfully reading 32 checked bytes in the new
image before close. All twelve close-on-exec descriptors returned `EBADF` and
their reader files had been released at inspection. All reader releases saw
clean wait state; all 24 objects were freed and module unload succeeded.
Exec trigger to image readiness took 0.772–2.163 ms.

**What it teaches:** Exec ends sibling execution without discarding every
kernel object. A surviving descriptor retains its existing object and
operations across the new user program image. This bounded native diagnostic
does not implement a per-process kernel view or execute compiled eBPF.

[Analysis](analysis.md), [24-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-pipe-reader-exec.md).
Raw: [`results/px1-pipe-reader-exec-20261010a/`](../../../../../results/px1-pipe-reader-exec-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-reader-exec --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/pipe-reader-exec/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/pipe-reader-exec/measurements.csv
```

Next question: if a sibling's `execve` fails with `ENOENT` before committing
to a new image, do the blocked read and its close-on-exec descriptor remain
intact?
