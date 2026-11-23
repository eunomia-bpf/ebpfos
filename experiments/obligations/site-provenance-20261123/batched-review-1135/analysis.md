# Batched real-fix records and the Linux-bug question

Question: what do the147 replayed direct loads add to the103 requested
before/after note comparisons, and what do those observations say about
detecting Linux bugs?

Setup: retained delivery126e53438e, jobs2261–2275, frozen c6426300d8 image.
All thirteen real-fix guests retain6144MiB/4vCPU/4 requested load workers/
60CPU-second/log15/16MiB settings and load existing programs verify-only.
This VERIFY turn runs host data readers and controls. No producer, compiler,
image change or pipeline integration occurs. Operator11:24 suspended all
draft and numbers.tex edits; all new counts are experiment data here.

## Populations and source correspondence

| Population | Verified | Rejected | Infrastructure | Incomplete | Total |
|---|---:|---:|---:|---:|---:|
|Replayed originally incomplete direct entries|16|61|46|24|147|
|Original21 observed entries plus147 replay observations|20|62|62|24|168|
|Post-fix observations within the168|10|26|37|11|84|

The147 observations replace only original incomplete rows. Stable variant,
function and source-object references join guests; their local object names
and entry numbers differ. Every replaced observation retains its old
record. No completed original direct verdict is overwritten. The new batch
captures include six OOM kills in batch03 and three in batch05; their
exporters return137 while launch receipts are zero. Of24 incomplete direct
rows,17 have ordinary-22 infrastructure controls and seven have no ordinary
control verdict. Forty of the46 new infrastructure rows have missing-symbol
diagnostics; six lack a direct-load diagnostic. These are distinct from
ordinary verifier rejection.

The main reader now handles locked non-fetch atomic listings as well as
fetch/CAS forms; this recovers seven previously unreadable normalized
bodies. Source reads use local Git objects with lazy fetching disabled.
Missing historical commit/parent and changed-file blob objects were fetched
into the existing kernel Git object store from torvalds/linux. There is no
source checkout, second kernel tree or compilation. All103 fix revisions,
parents and changed-file sources are locally readable for this report.

Identical operations/path/guards at shifted empty debug coordinates now
keep a source-correspondence gap, including coordinates nested in a call
result. They grant no inherited relaxation and are not called a changed
premise. Unknown old write addresses likewise keep authority open; a known
same-object nonoverlapping byte span can exclude an old write. This removes
the apparent new flags write in lock_task_sighand, whose old output address
was unresolved, while retaining the actual added rel_deadline write.

| Standalone site-policy population | Accepted | Rejected | Open | Total |
|---|---:|---:|---:|---:|
|Merged real-fix TU variants|10|95|63|168|
|Post-fix TU variants|0|48|36|84|
|Legitimate original/replacement comparisons|12|11|5|28|
|Case2 originals/changes across both images|2|10|0|12|

Of95 real-fix report rejections,62 retain direct ordinary refusals,31 retain
ordinary control refusals, and two have new premise findings. For post-fix
variants those counts are26 direct,20 control and two premise findings.
Ordinary import errors are retained as loader/verifier facts, not called
source memory errors or Linux bugs. The three earlier shifted-site findings
on enable_trigger_private_data_free, serial8250_handle_irq and dma_map_resource
now remain open for source correspondence. lock_task_sighand is also open,
including its unresolved old flags-write address and nested call origins.

The two remaining premise findings are:

- Pair87 ring_buffer_iter_dropped: the new field read emits A atPC0,
  ring_buffer.c6112. Old code also reads missed_events atPC0,6111, then clears
  it at4,6113. Its verifier entry is mem(sz=96), while the new entry is
  untrusted_ptr_ring_buffer_iter. The newly recorded reliance has an explicit
  entry-domain/relaxation contract requirement; it does not identify the
  original missed-event reporting defect.
- Pair96 __sched_fork: new PC9 writes sched_entity.rel_deadline. The original
  direct-write set lacks that field; unresolved original field paths have
  known disjoint byte spans. This is an added field-authority requirement,
  separate from the scheduling defect the upstream change repairs.

## Every requested pair, including reached refusal prefixes

real-fixes/fix_pairs.csv has exactly103 rows, one per requested function
pair. real-fixes/fix_note_deltas.csv retains106 TU-variant rows and emitted
notes even when verification ends at refusal. Missing normalized listings
are named by exact version, verdict file and retained producer-map path.
Missing new inputs include the original selection half's status and file
list; an empty list means the retained package was not observed. Historical
source availability is separate from producer-coordinate correspondence.

| Requested-pair category | Pairs |
|---|---:|
|Observed zero emitted-note delta at mapped fix|1|
|Observed emitted-note delta|0|
|Missing a normalized body on at least one half|49|
|Fixed-line source/reach correspondence open|30|
|Source-zero A event in otherwise paired projection prefixes|1|
|New-version retained inputs absent|22|
|Total|103|

The three exact projections retain the earlier assessment in
../followup-review-1115: pair96 has0 added/0 removed notes at the added
assignment; pair98 get_data reaches oldPC53/1306 and newPC65–68/1322, but
both A events arePC0/source0; pair101 bpf_bprintf_prepare reaches the old
changed condition at64/848 before R2 mem_or_null refusal, while its new
.str.9291 import processes0 instructions. The new batch intentionally did
not rerun the original16 infrastructure rows, including pair101 new.

The30 correspondence rows name exact projection/projection.json,
current-admission/result.json and change.patch records needed from each
retained producer root. The existing historical fix sources alone cannot
equate empty compiled BTF source strings and shifted line numbers. These
are absent delivery records or unresolved reach evidence, not zero deltas.
The finite103-row report is complete; closure of those premises remains
explicitly open. ../batched-review-handoff.md requests existing metadata
only, not projection, producer, compilation or another guest replay.

## Controls and interpretation

Host controls123/123 pass in job1239 onb50eca45d0. Final reader1238 succeeds
with168 reports and103 pair summaries. Legitimate job1234 and case2 job1237
onfed75f4852 retain12/11/5 and2/10 respectively. The only later change is the
per-pair data table/selection record, covered by1239. Self2274 independently
reports2098 accepted unchanged-artifact controls with the same self reader.
Provider2275 is verified; host1228 maps its C/D calls at6
(__do_once_sleepable_start),24 (crng_make_state) and30
(__do_once_sleepable_done). Its BTF still lacks inet_sock,
and it lacks the candidate's inlined argument/guard correspondence, so the
two legitimate inet_hash_connect rows remain open. Provider presence is now
resolved; it is no longer listed as the missing record.

All local jobs1227–1239 and the delivered phobos jobs have CC/LD/AR0/0/0.
The unchanged make-n recipe invokes only the host reader/control command.
jobs.csv records each trial, source and raw output, including intermediate
reports before the matching corrections. All raw data remain retained.

The Linux-bug answer supported by this population is bounded: the reporter
identifies new relaxation and write-authority premises and preserves actual
ordinary refusals. The one closed fixed-line comparison has zero emitted
note changes. Neither premise finding identifies an upstream functional
bug, and102 open pairs cannot establish that Linux is bug-free or that the
checker would detect their repaired defects. The missing input, import,
source-coordinate, entry-domain and first-use-emitter reasons are explicit.
Further conclusions require those witnesses, not a count of queue successes.
