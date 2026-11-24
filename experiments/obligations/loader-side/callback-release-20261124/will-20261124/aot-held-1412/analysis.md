# AOT held-version retirement, third boot (RQ2/RQ4/RQ5)

Job1412 runs19:36:42–20:09:32 UTC, returns0 and passes the whole workload.
Reader1451 reports100 paired post-loader callbacks,0 write-PID/time
correlations and0 observed dispatches into released text in that population.
The owner of callback program158 remains held. This is a bounded callback
observation; the system-wide release/dispatch count and physical reclamation
remain open. The failed constructor probe still prevents an inode/work
pointer join. Zero correlations is retained, not changed to successful
trigger coverage.

|Observation|Result|
|---|---:|
|Programs trusted/verified|842/0|
|Entries/tables published and restored|800/36,errors0/0|
|Segments/updates|11/10|
|Current held programs/fresh FD matches|842/842|
|Known stored-address reference sub-obligations covered/open|284/0|
|Paired callbacks/write-PID-time correlations|100/0|
|Observed released-text dispatches in the paired population|0|
|Successful builds with ELF validation|24|
|Build loop/pgbench/pg-check return codes|0/0/0|
|Redis keys/mismatches|8000/0|

Holder1690 retains all842 programs. JIT24,413,052B,program memlock14,872,576B,
referenced-map memlock6,415,880B and startup RSS14,970,880B are separate
observations; they are not summed as an incremental physical cost. The
complete escape census remains unavailable. Full guest archive/serial and
all captures are retained. Original2GiB/4vCPU/11x30s settings are unchanged;
functional overlap with host producers precludes timing conclusions.
Image CC/LD/AR0/0/0; no image/kernel/Native rebuild.

The three AOT retirement boots have312 paired callbacks and6 correlations;
all three workloads pass. Native OOM failures remain in their own denominator.
The next AOT repetition1413 uses its unchanged queued command.
