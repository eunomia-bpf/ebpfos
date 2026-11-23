# Two simultaneous ext4 compositions with a same-guest body witness

Question: can selected and peer processes use different ext4 compositions
on the frozen AOT image while preserving application bytes?

Job2400 uses c6426300d8 AOT,2048MiB/four vCPUs on0–3,the retained upstream
ext4 package and approved AOT map_create holder. Two nginx cgroups serve
the same checked file from the existing ext4 data disk;HTTP connections
and Redis replication remain active across publication and rollback.
Hardware observation and inventory capture make this an untimed functional
window. No image,Native,compiler,backend,JIT,verifier,loader or application
build occurs. Worker CC/LD/AR counts are0/0/0;make is not invoked.

| Observation | Actual result |
|---|---|
| Actual load tier |842 trusted,0 normal-verified|
| Entry publication/restoration |800/800|
| Operations-map publication/restoration |36/36|
| Transaction/publication/restoration/pipeline errors |0/0/0/0|
| Redis keys compared/mismatched |4000/0|
| HTTP identity/byte continuity failures |0|
| Host client/replication errors |0|
| Actual selected body witness |nginx PID/TGID101,program236|
| Witness at armed JIT entry/inside body/completed guest |true/true/true|

The receipt maps program236 to ext4_file_read_iter. The retained RSP
registers show a hardware hit at its armed entry. This time the capture
also joins that same PID to its same-guest scope: before/live/rollback
/proc/101/cgroup all read0::/nginx-selected,and every corresponding selected
cgroup.procs includes101. The selected/peer cgroup inodes are13/28.
The peer cgroup remains populated by106,107,109,110,111 during the live
window. These are sibling cgroups,not a join across different boots.

Live link inventories show entry holder1 plus kernel_rule link6,policy
program1743,epoch2,one version. Its full translated policy has four
instructions: load selector0xd into r2,call bpf_kernel_rule_cgroup_under,
multiply the result by1,and exit. Thus the observed selector is selected
cgroup13. The actual publisher argv names /sys/fs/cgroup/nginx-selected.
The peer on sibling cgroup28 retains the image composition. Before/live/
rollback memberships,policy and link records are exported as small direct
evidence as well as inside the full guest archive.

Server-process snapshots by themselves still list masters98/106 and omit
workers. The membership join above comes from the independent captured
/proc and cgroup files,not from those snapshots. No peer instruction-body
hit is claimed;this is not an exhaustive zero-peer-execution or no-mixed-
operation proof. The previously reported42 loaded entries without a
resident target binding remain in unpublished.csv. Inventory reads are
asynchronous and include explicit errors;the capture is not a coherent
snapshot or complete reference/journal proof. VERIFY owns those conclusions.

Host reader2418 exports the final receipts,full guest archive,serial,
witness,input records and contexts;missing_extra_files is empty. Functional
simultaneous compositions and selected-body execution are established for
this window. Its debugger/capture timings stay out of paired performance
and switching-pause conclusions.
