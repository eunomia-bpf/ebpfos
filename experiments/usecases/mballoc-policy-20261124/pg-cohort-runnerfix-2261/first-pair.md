This is the preserved first-pair snapshot. The complete five-pair result is in interpretation.md.

# Repaired cohort2261, first pair only

The new cohort is1/5 pairs complete. No five-pair keep/withdraw decision or median is reported. The two earlier historical pairs remain separate and the original failed rows are unchanged. Pair00 original/r4 runner and original read-only extent measure both returned0; pair01 is continuing in the same queued job.

| Pair00 metric | Image allocator | r4 trusted | Benefit |
|---|---:|---:|---:|
| pgbench TPS |263.880210|750.722271|+486.842061|
| Aggregate scan ms |2052.695|1883.595|169.100ms shorter|
| PG p99 ms |1029.778|59.879|descriptive only|
| Host client-window max load |25.53|18.69|context|
| Host vCPU runqueue wait ms |76330.014735|3134.408540|context|

The scan precedes the host client-window marker; these context values are not direct scan-window measurements. They are retained, not exclusion gates or proof that the allocator alone caused the pair difference. No workload, placement, SQL, cache or median rule is changed.

All actually recorded phase-integrity codes are0 (three image phases/five r4 phases), as are pg_amcheck, client/worker/launch and data-disk unmount codes. The new service hold keeps HTTP probes available. Actual r4 loaded_programs is trusted1/verified0, final publication/restoration1/1 with both errors0; startup database-cgroup and nested global client-window publications are not separately reconstructed by that final single receipt. Existing ordinary rejection remains explicit.

## Existing per-file extent measurements after clean unmount

| Relation file under /policy-rel/data/base/5 | Image bytes | Image extents | r4 bytes | r4 extents |
|---|---:|---:|---:|---:|
|16396|1073741824|58|1073741824|57|
|16396.1|1073741824|21|1073741824|19|
|16396.2|540827648|6|544415744|7|
|16408|449249280|6|449249280|5|

The first two equal-size1GiB files show the observed extent reduction. The tail and other files grow differently because transactions completed in the same60s differ; do not interpret aggregate extent totals as equal-work causal effects. Full per-file CSV is retained, including larger counts. Relation-over64KiB totals are59files/3151151016B/159extents versus59files/3156885416B/155extents; WAL is64files/1073741824B in each arm with67/65extents. WAL uses the separate EXT4_UNRM_FL16MiB segment-window rule; its observations are not attributed to the relation-file rule alone.

Both directories now expose the full large data population after normal sync/unmount, without modifying any original historical disk. No e2fsck, pre-timing cache operation, added check, image/component rebuild or new cohort. Original raw for the two closed arms is preserved in00-original.raw.tar.gz (178files/1389974B) and00-r4.raw.tar.gz (212files/2218900B), alongside progress-first-pair.json. No active arm was archived as complete;8GiB per-arm disk files remain in Workspace. The end-of-cohort reader2262 will supply all five pairs and the final decision.

Coordinator storage note11:40UTC: closed arm images with completed extent outputs and no holders are compressed losslessly in place by /workspaces/.agent-state/coordinator/compress-measured-arms.sh. Actual files can be pair-*.ext4.gz; COMPRESSED.txt records source sizes and compression intent. Both raw/gzip files can coexist while gzip runs. Metrics and extents do not require decompression; gunzip first if a later operation needs the image itself. The result archives exclude both image forms.
