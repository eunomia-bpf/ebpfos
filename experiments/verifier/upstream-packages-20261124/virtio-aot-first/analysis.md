# virtio-net AOT normal verifier, first pass (RQ2/RQ5)

Job1315/trial1795519917656660618 completes with parent and guest return0.
The retained101-program package yields21 verified,78 rejected,0 incomplete
and2 load-infrastructure results. The confirmed share is21/101=20.79%, with
two ordinary proof outcomes still open. These are verify-only loads, not
actual replacement or verified-tier execution. The frozen image and
6144MiB/4vCPU/4workers/60CPU-second/log15/16MiB settings are unchanged;
image CC/LD/AR0/0/0, producer0.

| Ordinary refusal class | Count |
|---|---:|
|pointer_provenance|49|
|offset_bounds|7|
|memory_bounds|7|
|call_structure|7|
|other|5|
|register_initialization|3|

The two open entries are object-18.o/virtnet_destroy_page_pools and
object-73.o/virtnet_get_strings. Retained attempt000083 and000028 have
child_status9 (SIGKILL), no syscall result and no terminating verifier
diagnostic. They prepared929 instructions/21 func-info records and282
instructions/one func-info record respectively. The retained kernel log
has no OOM kill, kernel panic or soft lockup. A per-child cause for the
SIGKILL is absent, so no particular kill source is asserted.

All101 rows, full compressed diagnostics, exact stopped-attempt records,
kernel log and job receipts are retained here. An unknown-only replay
selects these two entries using the existing20-entry failure-isolation
partition, unchanged per-load settings and separate output. The original
results stay intact. Native1314 has the same first-pass counts; this alone
does not establish performance or a whole-package safety property.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
