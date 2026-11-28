# Corrected release regression2295

RQ2/RQ4/RQ5:does the live corrected release closure preserve published callback
code through rollback while applications and retained callbacks complete?

Producer2294 compiled only the corrected entry_alloc/private-worker closure
from8916a0f05c through the existing producer. The frozen image/kernel/Native
and compiler/verifier/JIT remain unchanged.2295/trial1795878148418092868 ran
15:02:29--15:33:04UTC and completed0. This is the requested unique retained
callback regression:unchanged2470 package,11 segments/10 policy transitions/
30s commands,will service/build disks,no candidate userspace FD holder.
The ten transitions share one loaded graph;they are not ten independent
retirement cohorts. No guest rerun occurred.

|observation|actual result|
|---|---|
|repair publication before/live/rollback|trusted entry_alloc program6,global link1,detached=false,owner image-link68 in all3 snapshots|
|repair reported JIT/memlock|3881B/8192B,separate from candidate totals|
|candidate load|842 trusted/0 verified|
|entry publication/restoration|800/800|
|operations publication/restoration|36/36|
|publication/restoration/detach error|0/0/0|
|loader/build loop/pgbench/pg_check return codes|0/0/0/0|
|application builds / ELF and validation|25;all return codes0|
|clients/key checks|16 client streams,error arrays empty;8000 keys match;HTTP continuity failures0|
|largest whole-run response gap|4776.904390ms,not an isolated kernel pause|
|published candidate programs retained|800/800;0 absent after rollback|
|unpublished candidate programs absent|42/42;0 remain after rollback|
|published candidate reported JIT/memlock held|24217537B/14647296B|
|absent unpublished programs' prior reported JIT/memlock|207665B/225280B|
|post-loader BPF callback triplets|114 complete,on11 work addresses|
|all captured BPF callback triplets|1025 complete/3075 events;0 unmatched/pending/running or unparsed lines|
|retained witness writes|100 completed,10 file descriptors held|
|failed observations|10 release probes and3 constructor/queue/execute probes,all EINVAL|

The actual bootstrap receipt is a pre-completion snapshot while its global link
owner remains alive. Its publication_attempted=false is not the final link
state. Live kernel link/program inventories establish the trusted publication
above. The production IR defines both private workers and entry_alloc stores
their direct addresses;there are no Native-address relocations for those two
helpers. This establishes the published closure;the private release worker's
execution was not directly traced after the separate release probes failed.

retention.csv joins every842 candidate ID to its actual publication flag and
both inventories. Inventory totals also include the two prerequisite/repair
programs and rollback scope_query1805;these are not candidate programs. No
candidate userspace FD holder was configured. Published candidate inventories
report no userspace PID owners;the corrected kernel journal retains the graph.
The42 absent programs had no published binding. Their absence is program
inventory reclamation,not proof of returned physical pages or execution of
the newly restored unpublished-journal free branch. JIT and memlock quantities
are separate kernel program-info fields and must not be added as physical RAM.

The enabled stock workqueue tracepoints filter the actual exported BPF
ext4_end_io_rsv_work in program164/BTF147,private function16677,length4096.
All114 post-loader queue/start/end triplets occur after the conservative
CS2_CALLBACK_POST_LOADER uptime-bin endpoint1357.43s. Only7 have the witness
writer PID and a unique containing write interval. The remaining events are
retained as asynchronous/background observations;the114 events are not
assigned one-to-one to the100 writes or10 kept files. Constructor probe
failure leaves the inode/work pointer identity join unavailable.

Aggregate meminfo before/after the applications reports MemAvailable
1542884→363732KiB,Slab10204→787908KiB,VmallocUsed5260→129880KiB. These snapshots
include workloads,captures,caches and retained kernel objects,not an isolated
release interval. The physical reclaimed-byte total remains unknown.

Run status:completed. The result supports conservative retention with actual
post-loader callback execution. It does not establish safe early physical
reclamation,complete escaped-address coverage,or zero dispatch into physically
invalidated text. No panic/invalid-opcode marker was observed. All raw outputs,
selected request,actual receipt,resource records and stock trace events are
retained beside this report;no new check or admission gate was added. The
worker's labelled CC/LD/AR rows are0/0/0;no image was rebuilt.
