# A receipt's contents can belong to an earlier attempt

On November29 case3 job2780 was invoked again at22:55 after its original
17:55start. Its durable request/trial path stayed the same, but the live
Pueue status and resource-start record now described the new invocation.
Twenty-eight completed guest metrics and the next incomplete guest's21:00
input/command records were older. The restarted driver attempted those
directories, hit the exclusive inputs-file write and replaced the window
table with missing rows despite the retained valid metrics. No guest was
launched by those FileExistsError attempts. The replaying host process was
stopped and its killed receipt retained separately; it is not the original
cohort's complete receipt. Why the job was invoked again is not established.

The existing scope runner now reuses metrics irrespective of an explicit
resume boundary and retains inputs-recorded incomplete attempts. Its input
record is written before guest launch. Continuation after the known failed
arm therefore restores the completed rows and runs only the remaining
original arms, without treating the new queue status as old execution data.

The November 19 archive reader repair adds a related metadata-order trap:
`tools/eval/whole_image/report.py:previous_reports` used an identity only when
its tar member followed the summary. A streaming archive with the same
identity before the summary therefore lost a matching baseline. The reader
now holds the compressed identity until needed, preserving a summary's own
context and its existing filters. The synthetic host control fails before
the repair and the affected two-item module passes afterward, including
nested externally bundled history. See the
[cleanup report](../../../experiments/testclean/applied/analysis.md); this fixes
metadata selection rather than asserting any new kernel result.

The follow-up catches independent missing fields in the same historical
lookup. A summary containing canonical-source context could still lack
image-comparison context; treating one field as evidence of the other
returned a partial record and caused a consumer `KeyError`. Recovery could
also overwrite a context already present in the summary. The reader now
recovers only the missing field, using only the identity fields it needs.
The direct-directory and tar variants pass all four missing-key combinations;
unrecoverable records remain unknown. Existing summary values and selection
filters are retained, with no new measurement or kernel verdict.
The first recovery repair read identity data even for a summary already
known to have a different source. A newer irrelevant record could therefore
block an older matching one. Source matching now precedes image-context
recovery; a recovered different or unrecorded source also needs no image
decoding. Six directory/tar candidate-skipping cases retain that boundary.

A durable path is not evidence that its *content* describes the run you are
citing it for. On 2026-11-14 the composition analysis reported
`inputs/export/batch-006/receipt.json` as the invocation of the running export
batch, including its `returncode 0`, and from that success concluded the batch
had completed. The file's mtime is **2026-11-13 14:54:36**, before the job that
was running (`799`) had started: it is the *previous* attempt's receipt. Its
parameters (`--memory-mib 4096 --load-jobs 0`) did agree with the live capture;
only the success did not carry over. The same paragraph had also extrapolated a
guest size and a concurrency count from a different cohort's command line
(`controls.py --jobs $(os.cpu_count())`, 2 GiB) rather than from this run.

## Rule

When citing a file for a claim about a run:

- Check the file's mtime against the run's start, not only its contents. A
  receipt written before the run is the previous attempt's.
- Distinguish what the file can support. Parameters may carry over between
  attempts; a return code, a completion or a count ties to one attempt.
- Prefer a retained identity that names its own scope and timestamp over a path
  under `/var/tmp` that disappears. The corrected citation here is
  `raw/kops-export-batch006-command-20261114T044632Z.json`, which records the
  argv, the image, the capture's mtime and an explicit sentence that the prior
  receipt's `rc 0` "is not a result for this live batch".
- Read the producer's clamps before inferring concurrency from a command line.
  Here `tools/aot/census_export` clamps `--jobs` to `guest_capacity` for the
  outer batch width, and `runtime/aot/image_export.c` clamps its own workers to
  one per 1,536 MiB of guest RAM, so a host-core count on a command line is not
  the number of processes in one guest.


## A file that was never rewritten can still be the current result

The inverse failure, met three times on 2026-11-14 while watching job `825`'s
AOT rebuild. `tools/aot/lower_stage.py` publishes each unit's `result.json`
through `write_if_changed`, so a unit whose result is identical to the last
run's keeps the **old** file: zero `result.json` files were touched after 07:23
while 17,456 units had in fact completed the `codegen` stage. The same held for
`units/*/result.json` in general - 31,886 existed, the newest content was
correct, and the newest mtime was yesterday's.

Two wrong conclusions came from reading that as evidence: "the rebuild is
stalled", and its twin from an earlier turn, "progress is 50 units/s" from
counting per-pass intermediate `.bc` files, of which a unit holds about ten.
Both were retracted to the same workstream.

Signals that actually track a lowering rebuild, in order of directness:

- the worker's own command line, `ps -eo args | grep lower_unit` carries
  `--stage <name>`, which names the stage in flight;
- per-stage `.stamp` counts under `units/*/`, one per completed unit per stage;
- for correctness, the JSON **content** (`stage`, `error`), never its mtime.

General rule: an mtime proves a write happened, not that a result is absent, and
not that work stopped. When a tool skips identical writes, read content or a
stamp the tool touches unconditionally.

A third instance the same hour, in the opposite direction: forty failed-load
directories from earlier cohorts sat in the same `raw/verification-kvm/` tree as
the current run's, and counting them by name produced "54 failures, several
distinct bugs" when the run itself had 16, all one signature. Directory names
embed their own timestamps, which reads like evidence and is not: `find ...
-newermt <run start>` separated them, and only then did the single RIP appear.

Both directions therefore share one check - state the run's own time window and
filter the artifact set by it before counting anything.

The window filter has its own trap, measured 2026-11-16. `find ... -newermt
"-25 minutes"` matches **nothing** on this host and still exits 0, so a
relative-time count reads zero for a stage that is working normally. The
absolute form of the same query, `-newermt "2026-11-16 17:00"`, returned 126
files at the moment the relative one returned 0, and the tree showed a write
one minute old. A zero from a relative `-newermt` is a broken measurement
until an absolute bound confirms it; check one known-recent file first.

## Related

A second instance in the same exchange: the claim row's evidence pin named a
commit that predated the caveat the row stated. Both were the same failure -
citing an artifact for something it did not say - which is why the timestamp is
now checked alongside the content.

The November 15 KOPS symbol-refresh job 732 produced an interpretation error:
KOPS compared component failures at 128,000,001 instructions and 1,048,577 jumps
with the ordinary 32,000,000/65,536 constants and claimed a base mismatch.
The pinned `ec59ec433` source already selects separate component budgets of
128,000,000 and 1,048,576. Its statistics printer still prints the ordinary
instruction constant, explaining a log that says `processed 128000001 insns
(limit 32000000)`. The branch selecting the budget, rather than one constant
or the summary label alone, determines its meaning. The
[focused report](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md#current-missing-symbol-class-refresh-job-732)
and result note are corrected; the original base-mismatch inference is
withdrawn, with raw data and actual verdicts unchanged.

## 2026-11-20T04:19:21Z: persisted task state and completion callbacks

The queue's durable task file supported submission numbering, but reading it
in the completion callback left jobs 1659 and 1660 without receipts even
though their live task status and later durable status were Done/Success.
Running the existing callback again after completion recovered both receipts.
A persistence/callback ordering race is the inference; the callback's original
snapshot was not captured. No test or guest was rerun for those receipts.

Completion now reads the daemon's live metadata for the one completed task
through `pueue log --json --lines 0 <id>`. It captures no task output lines.
Submission still reads the existing durable task file, and daemon availability
uses the group query. Jobs 1661 and 1662 automatically wrote successful
receipts with this path. The queue no longer runs the full status JSON query.
This changes observation, adding no admission or verification rule.
