# AOT held-version retirement, first boot (RQ2/RQ4/RQ5)

Job1306/trial1795519077530387774 returns0 and the existing application
checker passes. Frozen c642 AOT, the actual AOT2395 package and the approved
map_create syscall-holder package run with the unchanged2GiB/4vCPU,
11x30s/10-update setup. No image compilation: CC/LD/AR0/0/0.

| Observation | Result |
|---|---:|
|Actual execution tiers|842 trusted,0 verified|
|Entries / tables published and restored|800 /36; errors0/0|
|Segments / updates|11 /10 complete|
|Programs held at startup / by same holder at rollback|842 /842|
|Reviewed stored-address held-reference sub-obligations|284 discharged,0 open|
|Paired post-loader private callbacks|112|
|Callbacks correlated to witness PID/write interval|1|
|Kept inodes / trigger writes|10 /100|
|Unmatched, unparsed or unfinished work records|0|
|Trace overrun / commit overrun / dropped events|0 /0 /0|
|Redis keys checked / mismatches|8000 /0|
|Loader / build loop / pgbench / pg_amcheck return|0 /0 /0 /0|

Independent holder25367 remains the current kernel-reported owner of all
842 programs. Program158/BTF134 exports private ext4_end_io_rsv_work at
0xffffffffa0177000; stock tracepoint filters select that numeric address.
After the original loader exits,112 queue/start/end triples pair by the
same work identifier. One queue's task/time falls inside a recorded write
by the kept-file witness26534. The other callbacks belong to continuing
application/I/O tasks;100 writes are not100 observed callbacks on the ten
specified inodes. No panic appears before the upgrade completion marker.

The first host reading1316 missed the barrier because a concurrently
printed holder JSON record prefixed its serial line. This was a reader
limit, not evidence of zero callbacks.7c7b2186ea reads the literal surviving
protocol frame within that line and records unparsed workqueue lines.
1319 reads the same retained AOT run:112 triples,1 write-correlated.
1320 replays the actual Native1303 regression control and retains its
100 triples/8 write-correlated result. Neither guest was rerun or changed.

The10 diagnostic release probes and constructor/work kprobes still fail
EINVAL; all three stock workqueue tracepoint filters succeed. A direct
inode/work pointer join and last-free event remain missing. The first AOT
boot packed its observer before the global-owner fdinfo capture fix, so
fresh per-FD records are absent here too; current typed program/PID
ownership supplies the actual held-reference witness. The284 reviewed
sites are covered individually, while full692-IR escape coverage, physical
reclamation and the repeated-boot retirement task remain open. This adds
no new whole-obligation denominator and asserts no complete unobserved
callback/release history.

Separate retained memory fields are JIT24,413,052B, program memlock
14,872,576B,1,241 unique referenced maps with memlock6,415,880B, and
holder startup RSS15,110,144B. All referenced maps are resident at rollback.
These fields are not summed into a physical-memory increment; shared BTF,
runtime and allocator overhead remain separate. Raw guest archive/serial,
exact job command/receipt and compact event/site CSVs are retained here.
The ordinary verifier census1312 now runs independently of unit restoration.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
