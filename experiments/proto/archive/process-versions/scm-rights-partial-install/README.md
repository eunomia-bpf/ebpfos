# Descriptor exhaustion leaves an installed SCM_RIGHTS prefix

**Question:** If receiving two files runs out of descriptor slots partway
through, does Linux retain the installed file and release the uninstalled one?

**Setup:** Send two distinct native pipe-like readers in one Unix datagram,
then close their source descriptors and sender. Keep companion writers for
inspection. Lower the receiver's soft `RLIMIT_NOFILE` to 32, fill every slot,
then free exactly zero, one or two. Receive with ancillary space for both files.
Test both ring/linear send orders six times in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. Read checked payloads through installed
files, hold them for 30 ms, and close them.

**Result:** All 36 cases passed. Zero slots released both readers; one slot
installed the first and released the second; two slots installed both.
Truncated cases still returned the data byte with `MSG_CTRUNC` and consumed
the message. Every installed reader kept its original layout, read its own
32-byte payload and remained alive during the hold. All 72 objects were freed
and module unload succeeded. One-slot `recvmsg` took 5.880–15.180 µs.

**What it teaches:** Receiving files can publish a successful prefix before
descriptor allocation fails. A component runtime must account for each
installed owner separately; truncation does not roll back those installations.
This native diagnostic executes no eBPF or component replacement.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-partial-install).
Raw: [`results/px1-scm-rights-partial-install-20261010a/`](../../../../../results/px1-scm-rights-partial-install-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-partial-install --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-partial-install/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-partial-install/measurements.csv
```

Next question: if a peek installs only the first of two files because of
descriptor exhaustion, does the queued message retain both files for a later
receive after slots become available?
