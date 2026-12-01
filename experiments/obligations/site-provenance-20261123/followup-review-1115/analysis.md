# Retained projection prefixes and guest completion records

Question: which fixed-line prefixes do the three retained projections reach,
and which ordinary loads completed before the two Native guests terminated?

Setup: read the records delivered by USECASE in83dacbb133, the original
2182/2184 captures and serial archives, and the producer Git revision
5ee00a44562907f39c3c8594e86da13a26bca78f. The loaded image remains frozen
c6426300d83284b1a41d6fc039ca20944912e017. Historical producer source and the
running image are distinct inputs. All source inspection is through Git;
complete new-side patch contexts are matched uniquely in memory, and earlier
reverse hunks account for old-side coordinate shifts. This creates neither
a source checkout nor a projected source file. Successful projection and
current-admission receipts identify the packaged old/new variants. This
turn runs host reporting only: no producer, compiler, guest or image change.

## Reached fixed-line prefixes

| Pair / function | Old prefix | New prefix | Emitted-note observation and remaining premise |
|---|---|---|---|
|96 / __sched_fork /8f4a16200785|Visited unchanged context assignments at PCs5/11/12|New rel_deadline assignment at PC9, compiled core.c4462, historical fix line4401; context PCs5/12/13|One closed emitted-note comparison,0 additions/0 removals at the added assignment. C/D notes at15→16 belong to init_dl_entity outside the changed line. The added field write requires explicit authority; this is separate from detection of the scheduling defect.|
|98 / get_data /9f32cd529c7b|Old sanity condition at PC53, compiled printk_ringbuffer.c1306; visited subtraction context at65/66, compiled1323|Moved sanity condition at65–68, compiled1322, historical fix line1319; visited first-hunk context at43–53|Both source-hunk prefixes correspond. Recorded mapped changed-line events are empty on both sides. The sole A event on each side is at PC0 with source line0. Its exact source-site correspondence and later first-use-suppressed A sites remain open; this pair stays open for the complete note delta.|
|101 / bpf_bprintf_prepare /a9a532d35ebb|Changed first condition at PCs61–64, helpers.c848. PC64 refuses R2 mem_or_null while loading fmt[i]|Ordinary receipt returns-2 at .str.9291 symbol import, processed0 instructions; direct record also reports load infrastructure|C/D events at old PC20, helpers.c829, precede the fix. The old refusal prefix reaches the first changed condition. The new normalized listing and its reached fixed-line prefix are absent; the second format-specifier hunk and test-file hunk also remain unpaired.|

Pair101's function is bpf_bprintf_prepare. The earlier handoff's
prep_new_page label was incorrect; prep_new_page is a different retained
pair. projection_prefixes.csv records every visited changed/context line,
including the exact compiled and historical coordinates. The full report
also retains per-side notes, unknown note source locations and admission
outcomes even when only one half has a normalized body.

The primary103-pair counts stay1 observed zero-delta pair,0 observed delta
pairs and102 open. Reached source prefixes and a closed emitted-note delta
are separate quantities: two pairs now have paired source prefixes, and
pair101 has a mapped old prefix. In particular, get_data's source-line join
is resolved while its source-zero A event retains a specific open reason.
These observations establish neither a new Linux bug nor absence of bugs.
The field-write finding on pair96 names a changed authority premise; the
pair101 refusal names the frozen verifier's entry-pointer model.

## Ordinary completion, direct diagnostics and guest termination

All separately transported kernel.log/export.rc/launch.rc and partial
.loads-*.csv members agree byte for byte with their serial archive members.
The two copies of each guest log are transports of the same execution, not
additional runs or additional OOM kills. Aggregate loads.csv has only its
header in both guests; partial worker CSVs carry the completed receipts.

| Native guest | Planned | Ordinary completed | Begun, uncompleted | Unstarted | OOM kills | launch / exporter rc |
|---|---:|---:|---:|---:|---:|---|
|Real fixes|168|20|3|145|8|0 /137|
|Legitimate|14|12|2|0|3|0 /137|

Real-fix ordinary completions split4 verified/14 rejected/2 infrastructure.
The direct log15 rows split4 verified/1 rejected/16 infrastructure/147
incomplete. Thus148 ordinary completion receipts are missing, while147
direct rows are incomplete.137 is the exporter exit status, not a function
count. The serial load-begin markers and partial worker receipts identify
each phase in termination_versions.csv. The three begun real-fix loads
without normal completion are site-input-000284.o (pair88 new),294.o and
296.o (pair91 old/new); all three have direct infrastructure rows. Of the147
incomplete direct rows,145 are ordinary-unstarted and two eventfs_create_dir
entries have completed ordinary-22 infrastructure receipts.

Of the20 completed real-fix controls, five have a completed direct verifier
verdict (four acceptances and the old bpf_bprintf_prepare refusal),13 have
direct infrastructure diagnostics, and two have incomplete direct data.
Completed control receipts therefore remain usable even when their direct
diagnostic is unavailable. The legitimate Native guest's12 controls split
8 verified/4 rejected; its two uncompleted ordinary entries are original
alloc_pid and case1/sk_alloc. The latter still has a direct rejection.

The real-fix kernel log records seven direct-proof Python-child OOM kills
and the tracer's OOM kill. Unreclaimable slab reaches1,485,919 pages, about
5.67GiB in the6144MiB guest. The legitimate guest independently records
three OOM kills. Launch success and outer queue completion do not imply
completion of the inner loader. No memory, CPU, load-worker, time or log
setting is changed here.

## Results, validation and next input

The168 variant site-policy outcomes remain2 accepted/2 rejected/164 open;
post-fix84 remain0 accepted/1 field-authority finding/83 open. The existing
legitimate12/11/5, case2 two accepted originals/ten rejected changes and
2098 accepted self controls are prior results, not new replays in this turn.

Final host job1226 passes121 controls in the existing pytest item. Job1225
exports all168 reports,103 requested pair categories and both guest phase
tables successfully, on14b7906785. Both workers and make-n have CC/LD/AR
0/0/0. jobs.csv records the earlier report assembly failures too: duplicate
side and boundary keywords were fixed before the successful final export.
Raw results and failed attempts stay retained. build-evidence.json names
the actual source commits and trials.

USECASE's f468fcc76a/ac7ab1f91a handoff splits only147 incomplete direct
entries into13 guests (12 groups of12 and one of3), under the unchanged
6144MiB/4vCPU/4 requested workers/60CPU-second/log15/16MiB settings. Jobs
2261–2273 supply those records when they land. The16 infrastructure rows
are a distinct population and remain explicit; e.g. pair101 new still needs
a normalized body after its retained symbol-import failure. The22 absent
new-version slots also retain their exact missing-input reasons. Batch
delivery will refine all103 pair rows, retaining unresolved halves instead
of treating them as zero deltas. Self reader2274 and inet provider2275 are
separate USECASE follow-ups.

Operator11:24 suspended paper work (b4675a0519). This result updates the
experiment data and todo19(c) progress only. All draft sections and
numbers.tex remain unchanged. This finite assessment is complete; the workstream
stops until a substantive follow-up delivery arrives.
