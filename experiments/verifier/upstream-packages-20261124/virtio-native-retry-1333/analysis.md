# Native virtio unknown-only replay (RQ2/RQ5)

Job1333/trial1795523463406550793 completes with parent/guest return0.
It replays exactly the two first-pass unknown entry programs in one guest,
using the existing20-entry partition and unchanged6144MiB/4vCPU/4workers/
60CPU-second/log15/16MiB settings. No program or image bytes change; image
CC/LD/AR0/0/0, producer0. The original101-entry census remains intact.

| Entry | Replay outcome | Exact missing evidence |
|---|---|---|
|object-18.o / virtnet_destroy_page_pools|child_status9; load_infrastructure|Normal syscall verdict and per-child SIGKILL source|
|object-73.o / virtnet_get_strings|child_status9; load_infrastructure|Normal syscall verdict and per-child SIGKILL source|

Both attempts again have syscall_executed:null, with no terminating normal
verifier result. No OOM kill, kernel panic or soft lockup appears in this
guest's kernel log. The records do not establish whether the hard CPU
limit or another source killed the child. These are not ordinary refusals,
and another identical replay is not scheduled to replace missing evidence
with an assumption.

The full Native package therefore remains21 verified,78 rejected,2 open.
The replay domain is two programs, not a new101-program sample. Actual
mixed-tier publication1338 independently confirms21 verified/80 trusted
loads and successful publication/restoration. Full replay diagnostics,
exact attempts, kernel log and receipts are retained beside this analysis.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
