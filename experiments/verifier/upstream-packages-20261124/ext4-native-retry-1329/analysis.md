# Native ext4 unknown-only normal-verifier replay (RQ2/RQ5)

Job1329/trial1795521923910752908 completes orchestration at14:56:42 UTC.
It replays exactly667 first-pass unknown entries in34 guests of at most20.
The original842 Native2470 programs, c642 image,6144MiB/4vCPU/four load
workers/60CPU-second/log15/16MiB settings remain unchanged. No publication,
producer, component frontend or image build runs; image CC/LD/AR0/0/0.

| Population | Verified | Diagnostic refusal | Incomplete | Infrastructure |
|---|---:|---:|---:|---:|
|Original1312, retained|45|130|661|6|
|Unknown-only1329|61|275|310|21|
|Joined original842 entries|106|405|310|21|

The joined result preserves all175 prior fully known verdicts and supplements
only exact object/program/function keys in the original unknown set.
106/842=12.59% is the confirmed verified share, with331 open. The667 replay
is not a new whole-package denominator. full-package-results.csv retains
all842 rows and their result source; diagnostics.json.gz retains the complete
667 replay diagnostics and original first-pass logs stay in their directory.

The405 ordinary refusal classes are pointer_provenance230, memory_bounds57,
offset_bounds45, register_initialization25, global_linkage21,
call_structure16, other4, stack3, pointer_member_access2 and
memory_alignment2. A refusal is recorded only with its terminating normal
verifier diagnostic; a stopped proof remains open.

## Every open row and its missing record

open-records.csv names all331 entries and the exact missing record:

- 293 lack an observed direct normal BPF_PROG_LOAD attempt/result. Twelve
  guests end with600-second console inactivity and no final export, covering
 240 of these entries. The remaining53 absent attempts occur in exported
  partial batches. A serial AOT-load progress rc belongs to the original
  exporter/control stage and supplies neither the later direct replay
  receipt nor its full normal diagnostic.
- 17 execute the normal syscall but lack a terminating verifier diagnostic:
 10 return-28 (ENOSPC),5 return-22 and2 return-13. Their available prefixes
  and errno stay intact; no refusal family is invented from an errno.
- 21 have child_status9/SIGKILL and no normal syscall verdict. The exact
  child-PID/termination-source join is absent. Twelve retained guest kernel
  logs contain40 global OOM kills; this is evidence of guest memory failure,
  not an attribution of each stopped child to a particular kill.

batch-results.csv separates the12 console timeouts from12 exported guests
with OOM evidence. Raw completion archives, failed serials, export receipts,
load attempts and memory records are copied in raw/ with their original
paths. No raw file is deleted and no original verdict is overwritten.
The outer return0 means the orchestration collected its planned rows,
not that all667 normal loads completed.

## Verified-tier publication

Data-only preparation1385/trial1795532720206304275 returns0, requesting
106 verified and736 trusted entries from the existing whole842 package.
The trusted request set includes405 refusals and331 unresolved proofs.
The actual loader will perform normal verification again for the106
requests and report any trusted fallback explicitly.

The exact runtime command in ../ext4-native-tiered-run.json passes CLI and
generated-shell dry-runs0 and is queued as1386/trial1795532769083103207.
It retains the original2GiB/4vCPU/11x30s/10-update ext4 workload and holds
all version program references through shutdown, with callback diagnostics.
Actual kernel execution_tier, publication/restoration and workload outcomes
remain pending. Concurrent census work excludes an isolated performance
comparison. No standalone checker enters the publication pipeline.
