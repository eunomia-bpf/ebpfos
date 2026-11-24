# Update-stream production and retained intermediates (RQ2)

## Question and setup

Prepare the14 new-runtime updates against the frozen c6426300d8 image using
the existing Source/component producer and the exact Native2470 holder
catalog,unused-formal facts and pointer-field facts. Each producer uses two
workers. Native/image/kernel/loader are unchanged; image CC/LD/AR0/0/0.
No normal-verifier or guest-publication run is included in these results.

## Producer results

All14 requests return0 at the orchestration level. Across824 intended
component/version rows,43 entry rows were emitted and781 components
retain producer failures. These are per-version rows,not43 distinct
functions or verifier admissions. Every version still has failed components;
none is a complete intended live update.

|Stage|Job|Source roots compiled/missing|Emitted entry rows|Producer failures|
|---|---|---|---:|---:|
|1|1433|105/0|0|45|
|4|1434|324/2|0|47|
|8|1435|456/2|1|52|
|9|1436|455/3|1|52|
|10|1437|455/3|1|54|
|11|1438|455/3|1|54|
|12|1439|455/3|4|56|
|13|1440|455/3|4|56|
|14|1441|455/3|5|57|
|16|1442|458/3|6|57|
|17|1443|333/0|5|62|
|18|1444|333/0|5|62|
|19|1445|333/0|5|63|
|20|1446|333/0|5|64|

Actual emitted function names are ext4_fast_commit_init,
ext4_fc_destroy_dentry_cache,ext4_fc_init_dentry_cache,ext4_fc_init_inode,
ext4_fc_update_stats and ext4fs_dirhash. Each stage directory retains the
full Source selection,unit TSV,entry map and producer failures in gzip,
per-component cause CSV and exact request/receipt. Raw artifacts remain at
TREE/raw/update-stream-c642-20261124. Missing original providers are producer
inputs,not verifier rejections.

## Disk footprint and compression

Completed stage09 first measured890,355,712 allocated bytes(849.1MiB).
The later six-stage before snapshot is footprint-before.csv; the final
14-stage allocations are in footprint-after.csv. Stage09 after retention
occupies741,011,456B(706.7MiB),including its already-zstd data and metadata.

All14 results were published before their xz retention jobs. Jobs1467–1480
all return0. The existing retention helper used actual xz -1,selecting
only finished producer bitcode and unused objects of at least65,536B.
Flat source/header overlays,final bound runtime packages and already
compressed files were left accessible. The selected5,740 files retain
2,959,943,864 original bytes in1,198,328,048 xz bytes,a logical saving of
1,761,615,816B. Per-file mappings and job receipts remain beside each stage.
No raw bytes were discarded. The existing focused node1466 passes1 in2.86s,
covering xz decoding,hard-link preservation and explicit restoration.

The final volume observation is44,357,746,688B free. The coordinator was
also compressing frozen inputs,so the whole-volume increase is not attributed
entirely to these stages. Retention-summary.json records this observation.

## Pause boundary and resumption

The coordinator paused1439–1446 during disk pressure. tools.jobs starts
commands with start_new_session=True; uncatchable SIGSTOP on the wrapper
does not forward to that session. The eight producer result files were
written20:44:24–20:49:21; queue-wrapper completions came after resumption.
This reproduces the existing November15 pause lesson. No Source job was
rerun to finalize these wrappers. producer-result-times.csv retains both
times. Resumptions were in pairs,with at least25,000,000,000B free at every
start; disk-resume-20261124.json records each observation. All14 producer
commands and wrappers are now completed. Retirement and USECASE guests
were neither paused nor modified by this work.

## Limits and next execution

Stage18 has an exact patch-context gap and its own/subsequent cumulative
prefix remains incomplete. Changed functions outside the retained holder
catalog remain named in each result. Emissions do not establish full-image
closure,shared-state compatibility or a verified verdict.

The input read set has615 original unit directories and7,316 stage/member
reads. At21:01,373 directories have both lowered.bc and their completed
restore marker; remaining-units-20261124.txt lists the other242. This later
restoration does not revise the recorded failures of the original attempts.
After those inputs are complete,the existing composition-only route can
reuse retained candidate units. Restore their xz bytes first with xz -d or
restore_retained(...,codec="xz"); no new Source frontend,ABI adaptation or
image rebuild is required. Any such producer runs retain the same maximum
of two active jobs and the25GB free-space condition. This is an explicit
experiment scheduling decision,no pipeline gate or admission change.
