# Restoring pipe capacity does not undo a resumed write

**Question.** Can restoring the old capacity after growth fail because a
previously sleeping writer has already occupied the new slots?

**Setup.** A native KVM client grows a full two-slot pipe to four slots.
A worker either sleeps before any progress or after producing two full pages;
no-writer cases are controls. Once the worker has returned, the client tries
to restore two slots, waits through real RCU grace, reads one original page,
and retries. Three modes, three tail lengths, two holds and two repetitions
give 36 cases. The observer edits no native fields and takes no page pins.

**Result.** All 36 corrected cases pass. Initial restoration returns `EBUSY`
in all 24 writer cases and succeeds in all 12 controls. Consuming one page
lets every retry restore capacity, but all 24 completed calls and their tail
buffers remain. Eight full-page-tail cases regain the original queue counts
without regaining the original history. All 327,744 returned bytes match,
with 36 EOFs and no errors. Failed restore calls take 1,150–7,840 ns in this
run; these native observations establish no latency bound.

**What it teaches.** A capacity setter's reverse call is not an inverse of
the progress its wakeup enabled. Restoring counts after a read does not undo
the read or the completed write. A grace period does not remove queued output.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv),
[runtime lesson](../../../../../archive/lessons/px1-pipe-growth-restore.md),
[native-frame lesson](../../../../../archive/lessons/native-probe-record-exceeds-kbuild-frame.md),
and [updated writer-lifetime lesson](../../../../../archive/lessons/inherited-barrier-pipe-writers-hid-child-failure.md).
Raw: `results/px1-pipe-growth-restore-20261010a/`,
`results/px1-pipe-growth-restore-20261010b/` and
`results/px1-pipe-growth-restore-20261010c/`, seventeen retained gzip files,
50,923 bytes. The adjacent CSV has 41 records, 45,089 bytes. The first build
failed its native frame limit; the second attempt timed out because the
observer retained a writer file through the EOF drain. Both original sources
and failures are retained. The third attempt passes. TSC instability notices
remain in both guest consoles; no measured row needs reconstruction.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-growth-restore \
  --out results/px1-pipe-growth-restore-new-run
python3 experiments/proto/archive/process-versions/pipe-growth-restore/extract.py \
  --run results/px1-pipe-growth-restore-new-run \
  --out experiments/proto/archive/process-versions/pipe-growth-restore/new-measurements.csv
```

The existing image is read in place. This is native Linux with resident code,
not BTF migration, eBPF replacement or an implemented rollback protocol.
No whole-image batch ran. Next question: how many already sleeping writers
can one pipe growth release, and which wait entries remain?
