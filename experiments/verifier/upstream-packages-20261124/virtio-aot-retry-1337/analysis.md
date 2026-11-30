# AOT virtio unknown-only replay (RQ2/RQ5)

Job1337/trial1795524287177050684 completes with parent/guest return0.
The two unknown programs use the same retained bytes and normal verify-only
runner, isolated in one guest with unchanged6144MiB/4vCPU/4workers/
60CPU-second/log15/16MiB settings. Image CC/LD/AR0/0/0, producer0.

| Entry | Replay result | Missing record |
|---|---|---|
|object-18.o / virtnet_destroy_page_pools|child_status9, syscall_executed:null|Normal syscall verdict and exact per-child SIGKILL source|
|object-73.o / virtnet_get_strings|child_status9, syscall_executed:null|Normal syscall verdict and exact per-child SIGKILL source|

The exact attempts again prepare929 instructions/21 func-info records and
282 instructions/one func-info record. The retained guest kernel log has
no OOM kill, kernel panic or soft lockup. Neither a hard CPU-limit cause
nor another particular SIGKILL source is established by these records.
Both stay load-infrastructure/open, separately from ordinary refusals.

The full101-entry AOT package remains21 verified,78 rejected,2 open;
the Native package has the same final observed counts after1333.
Virtio-final-counts.csv joins each first pass to its unknown-only replay
without adding the two replay rows to the101-entry denominator. No more
identical proof replay is queued. Full diagnostics, attempt/control JSONs,
kernel log and job receipts are retained beside this analysis.

Native actual publication1338 independently loaded21 verified/80 trusted
programs and restored96 entries/6 tables with zero errors. This AOT replay
does not establish an AOT publication result. The item24 virtio normal-load
comparison and required one real replacement are now reported; ext4
unknown-only censuses and verified-tier publication remain open.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
