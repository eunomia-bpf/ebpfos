# Native held retirement, second boot (RQ2/RQ4/RQ5)

Native1330/trial1795522090158379455 completes with return0 on the frozen
c642 Native image and retained2470 ext4 package. The original2GiB/4vCPU,
11x30s/10-update workload and held-reference mitigation remain unchanged.
It runs beside normal-verifier guests; these data establish functional
behavior and are not an isolated performance comparison. Image CC/LD/AR
are0/0/0, with no component production in this run.

| Observation | Result |
|---|---:|
|Actual tiers|842 trusted /0 verified|
|Entry publication / restoration|800 /800, errors0/0|
|Operation-table publication / restoration|36 /36, errors0/0|
|Segments / successful updates|11 /10|
|Current held programs / fresh matching program FDs|842 /842|
|Reviewed stored-address sites covered / open|284 /0|
|Complete post-loader callback triples|100|
|Triples correlated by kept-file writer PID and interval|2|
|Completed trigger writes / kept inodes|100 /10|
|Trace overrun / commit overrun / dropped events|0 /0 /0|

Unlike the first boot, the corrected observer enumerates the actual program
owner PIDs without requiring cgroupfs. At rollback the independent holder4618
has fresh per-FD records matching all842 program IDs, with no fdinfo errors.
The existing standalone reader1336 discharges each of the284 reviewed
stored-address held-reference subclauses using those current observations.
This closes the observer's missing-FD evidence for this boot.

Program158/BTF134 owns the numeric-filtered private ext4_end_io_rsv_work
address. Its100 queue/start/end triples are after the conservative upper
edge of the post-loader uptime bin;2 fall within a kept-file writer's
recorded syscall interval. There are no unmatched queues, unfinished
executions, unparsed workqueue lines, lost trace events or observed panic.
The callback owner remains held. The100 trigger writes do not establish
100 callbacks on the specified inodes: constructor/work/release probes
still failEINVAL, so direct inode/work-pointer and last-free joins remain
unavailable. Raw archive, serial and per-event CSVs are retained here.

Retained fields remain separate: JIT24,425,202B; program memlock14,872,576B;
1,241 resident referenced maps with memlock6,415,880B; holder startup
RSS15,048,704B. These are not a summed physical-memory increment.

Two Native boots and one AOT boot now supply actual held-code evidence.
The planned repeated Native boots, full692-IR escape inventory and physical
drain/reclamation remain open. This284-site subclause result does not close
the full retirement obligation. No paper or image was changed.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
