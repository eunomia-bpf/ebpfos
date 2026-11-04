# Repeated peeks install file owners without consuming the queued owner

**Question:** Does `MSG_PEEK` install a reader descriptor while leaving the
queued owner alive, and do repeated peeks delay file release after the queue
is discarded?

**Setup:** One process, native ring/linear pipe-like objects and a Unix
datagram socket pair. Send a reader, close its original descriptor and sender,
then peek twice. Full peeks are followed by receiver close or a consuming
receive without ancillary space. A control peeks twice without ancillary
space, then closes the receiver. Read through installed descriptors, close
the first, hold the second for 30 ms, then close it. Six cases per layout/policy
in real four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. Full peeks installed two distinct descriptors
in each of 24 cases while leaving the message queued. Both retained the original
method/layout and consumed successive checked 32-byte payloads from the same
object. After removing the queue and closing the first descriptor, the second
kept the file alive throughout the hold; its close finally released it. Twelve
controls reported `MSG_CTRUNC` on each peek but retained the queued owner until
receiver close. All 36 objects were freed and module unload succeeded.
Full-peek cases observed final release 30.127–31.085 ms after source-close
start, including the imposed hold.

**What it teaches:** Non-consuming observation of a socket message can still
create file ownership. Dropping the queue does not undo descriptors already
installed by peeks. This native diagnostic executes no eBPF or replacement.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-peek-owners).
Raw: [`results/px1-scm-rights-peek-owners-20261010a/`](../../../../../results/px1-scm-rights-peek-owners-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-peek-owners --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-peek-owners/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-peek-owners/measurements.csv
```

Next question: if descriptor installation runs out of slots partway through
an `SCM_RIGHTS` message, are successfully installed files retained and the
uninstalled files released?
