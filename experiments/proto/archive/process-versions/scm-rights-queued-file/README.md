# A queued Unix-socket message owns the file before any receiver installs it

**Question:** Does a reader sent with `SCM_RIGHTS` but still queued in a Unix
socket retain its file and operations after every installed reader descriptor
has been closed, and what finally releases that queued owner?

**Setup:** One process, a native ring or linear pipe-like object, and a Unix
datagram socket pair. Send the reader with a one-byte message, close its only
installed descriptor, close the sending socket, and hold the queue for 30 ms.
Inspect reader-file presence through the companion writer. Then receive the
descriptor, receive with no ancillary space, or close the receiving socket.
Six cases per layout/action in real four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. The reader file survived both closes and the
hold with no entered read or active wait. Receiving the descriptor retained
the original method/layout; all twelve such cases read 32 matching bytes and
released the file on descriptor close. Receiving without ancillary space
reported `MSG_CTRUNC` and released it in twelve cases. Closing the receiving
socket released it in the other twelve. All 36 allocations were freed and
module unload succeeded. File release was observed 30.172–32.571 ms after
starting the source-descriptor close, including the imposed hold.

**What it teaches:** A message queue owns file references even when no reader
descriptor is installed and no call is active. Closing the sender leaves the
receiver's queued owner alive. Retirement must account for that ownership and
the receive/discard paths that end it. This native diagnostic executes no eBPF
or component replacement.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-queued-file).
Raw: [`results/px1-scm-rights-queued-file-20261010a/`](../../../../../results/px1-scm-rights-queued-file-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-queued-file --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-queued-file/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-queued-file/measurements.csv
```

Next question: does `MSG_PEEK` install a reader descriptor while leaving the
queued owner alive, and do repeated peeks create references that delay final
file release even after the queue is discarded?
