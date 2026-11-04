# Process exit unwinds a blocked reader, but aliases retain its file

**Question:** Does process exit remove a blocked reader's wait entry and
release its file before the object can retire?

**Setup:** Native ring and linear pipe-like objects, with distinct layouts
and read methods. A child reader thread sleeps in an empty object. Its sibling
calls `exit_group(17)`, or the parent sends `SIGKILL`. The parent keeps the
writer for inspection and either drops its reader alias before exit or keeps
it until after reaping. Three cases per layout/exit/alias combination in real
four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 24 cases passed. Every wait returned internal `-ERESTARTSYS`
and removed its wait entry; no read returned to user space. At reap, all
read bodies and waits were inactive. The reader file was released in all 12
cases without an alias; in the other 12 it remained until the parent closed
its alias. Every final reader release observed zero active read bodies,
waiters and registered wait entries. All 24 objects were freed and module
unload succeeded. Exit trigger to reap took 0.262–3.639 ms.

**What it teaches:** Task exit, wait cleanup, final file release and object
retirement are separate events. An inherited descriptor can retain the file
after every thread in the original process has died. This bounded native
comparison does not execute eBPF or replace code.

[Analysis](analysis.md), [24-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-pipe-reader-exit.md).
Raw: [`results/px1-pipe-reader-exit-20261010a/`](../../../../../results/px1-pipe-reader-exit-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-reader-exit --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/pipe-reader-exit/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/pipe-reader-exit/measurements.csv
```

Next question: if a sibling thread calls `execve` while the reader sleeps,
does exec unwind that read, and can a descriptor without `FD_CLOEXEC` keep its
old object alive in the new process image?
