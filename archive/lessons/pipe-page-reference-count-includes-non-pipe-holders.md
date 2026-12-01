# A pipe page can have references outside the pipe

A total page reference count cannot be assigned to pipe owners alone. A
fixed guessed total rejected a passing native run; the durable observation
is how duplication and closure change the measured baseline, not an inferred
complete list of holders.

## What happened

On 2026-10-10 [e54b658ef](https://github.com/eunomia-bpf/ebpfos/commit/e54b658ef)
published the native tee control and retained failed extraction. Its
[analysis and CSV](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md)
record all 96 guest cases passing before the host parser rejected row 48.
All 48 file-backed seeds begin with three references, not the assumed two;
tee raises the shared count to four. Original-pipe closure removes one
reference, while source-file closure removes two in the 24 shared file-page
cases; both close orders end at one reference in the survivor. The guest
code already checked changes from the observed baseline and needed no rerun.

The [tee lifetime run](../history/data/px1-tee-pipe-buffer-lifetime-20261010a.md) retains a failed host extraction assumption: its first file-backed page snapshot had three references where the parser assumed two. The [case extract](../history/data/px1-tee-pipe-buffer-lifetime-20261010a.cases.csv) preserves that failed check separately from the passing native guest and subsequent extraction. The original parser and traceback remain compressed in the run.

The fixture obtains file-backed pages through `splice` from a memfd. Pipe references are only part of the page's ownership; the file mapping and other holders can contribute. The corrected reader uses the observed baseline and checks the extra reference from `tee`, the drop after each owner closes, and the surviving pipe's final reference. A hard-coded total cannot substitute for those observed changes. The saved snapshot does not identify every holder individually.

A completed `synchronize_rcu()` also leaves the queued pipe buffer's page and stored confirm/release methods intact. The last pipe can still read shared file-page mutation after the original owners close. This extends the [published-reference lesson](px1-rollback-published-reference.md): a grace period joins covered readers but does not consume independently owned queued objects. No code was unloaded, migrated or replaced in this fixture, so the result is a lifetime obligation rather than a tested replacement mechanism. LS owns the lesson index.

## Root cause

The extractor assumed cache plus original pipe exhausted the reference
population. The [native analysis](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md)
identifies shmem cache insertion and deferred LRU batching as possible
holders; the latter takes a folio reference until its batch is processed.
This is a plausible explanation of the extra reference, not an observed
identification: no batch membership was instrumented. A total count alone
does not name each live holder or every future method invocation.

## Options and trade-offs

These alternatives are inferred. Hard-coding a different initial total
would repair this sample at little effort but retain the unsupported holder
assumption. Ignoring counts would hide the observed duplication and survival
effects. Checking the observed baseline plus owner-specific transitions
preserves every raw total and catches the actual queue-lifetime behavior
without claiming a census. Instrumenting every holder could answer more
ownership questions but needs additional kernel diagnostics and may change
timing; none was performed here.

For the product, a reference count must not become a runtime path to verifier
admission. Linux's reference/locking discipline must be preserved, and
switching must account for independently owned operation-bearing objects,
as required by [Design Object lifetime and Safety](../../docs/design.md). This
parser repair changes no verifier semantics, Linux behavior or runtime
performance. Native timing windows include scheduling and instrumentation
and give no general lifetime bound. [Execution limits](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md).

## Decision and rule location

The [extractor](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/extract.py)
checks baseline changes and retains the initial failed source/traceback
compressed under `results/px1-tee-pipe-buffer-lifetime-20261010a/`.
The guest was not rerun. CONTRIBUTING.md owns honest execution reporting and
preserving failed evidence; the design owns source lifetimes and safe
switching. The duplicate short `px1-page-reference-count-is-not-queue-owner-count.md`
record is consolidated here with its evidence retained, rather than giving
the same extractor trap two files.

## Notice it early

Record totals before and after each operation and retain unexpected totals
before changing the oracle. Separate the passing guest from a failing host
extractor. Label a candidate extra holder as inferred until directly traced;
do not turn a final reference count into a complete ownership proof.
[Failed check and observed transitions](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md).

## Related lessons

[Duplicated-buffer lifetime](px1-tee-pipe-buffer-lifetime.md),
[spliced page ownership](px1-spliced-pipe-page-ownership.md),
[RCU and published references](px1-rollback-published-reference.md).

The [operations-rebinding follow-up](../history/data/px1-tee-operations-rebind-20261010a.md) distinguishes page ownership from stored method selection. Rebinding the source buffer after `tee` leaves the duplicate's old table intact; its later confirm/release calls occur after a completed grace period. Rebinding both existing buffers, or rebinding before duplication, selects new methods for subsequent reads in this quiescent fixture. The [case extract](../history/data/px1-tee-operations-rebind-20261010a.cases.csv) retains both stored versions and actual calls. A shared page reference does not make separately stored operation pointers share an update. Both method tables stay resident and delegate to unchanged Linux behavior; this is no tested code reclamation or concurrent publication protocol.
