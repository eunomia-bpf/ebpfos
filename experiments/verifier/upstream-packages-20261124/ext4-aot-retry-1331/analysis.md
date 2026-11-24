# AOT ext4 unknown-only normal-verifier replay (RQ2/RQ5)

Job1331/trial1795522446130100722 completes at16:26:32 UTC with orchestration
return0. It replays exactly665 previously unknown entries in34 guests of
at most20, using the retained AOT ext4 package and final c642 image.
6144MiB/4vCPU/four load workers/60CPU-second/log15/16MiB settings remain
unchanged. Image CC/LD/AR0/0/0, producer0, publication0.

|Population|Verified|Diagnostic refusal|Incomplete|Infrastructure|
|---|---:|---:|---:|---:|
|Original1313 retained|46|131|660|5|
|Unknown-only1331|53|244|353|15|
|Joined original842 entries|99|375|353|15|

The join preserves all177 first-pass known verdicts and fills only exact
object/program/function keys from its665 unknown entries. The confirmed
verified share is99/842=11.76%, with368 open. Full-package-results.csv keeps
every row and result source. The unknown-only denominator is not842.
Full replay diagnostics are retained as diagnostics.json.gz.

The375 diagnostic refusals are pointer_provenance211, memory_bounds49,
offset_bounds47, register_initialization22, global_linkage22,
call_structure14, stack4, pointer_member_access2, memory_alignment2 and
other2. A syscall errno or stopped proof alone is not a diagnostic refusal.

## Exact missing records

Open-records.csv names every one of the368 unresolved entries:

- 337 lack the direct normal BPF_PROG_LOAD result/attempt record.
- 16 have a syscall errno without a terminating normal verifier diagnostic:
 8 ENOSPC(-28),5 EINVAL(-22),3 EACCES(-13). Prefixes and errno are preserved.
- 15 have child_status9/SIGKILL without a normal syscall verdict and without
 the exact child-PID/termination-source join.

Batch-results.csv separates15 console-inactivity timeouts from8 exported
batches whose retained kernel logs contain28 OOM kills. These are guest
observations, not an attribution of each unresolved load to a particular
kill. Full raw completion archives, failed serials, memory records, maps,
commands and receipts remain in raw/. Return0 reports collection of the
planned rows; it does not claim all665 normal loads completed.

## Scope and next step

The Native join remains106 verified/405 refused/331 open, with its actual
mixed-tier replacement1386 reported separately. Native and AOT retained
packages have distinct ABI projections; the99 versus106 counts do not
isolate an execution-mode effect. This AOT census publishes no version and
supplies no callback-drain premise. No further identical replay is scheduled.
The requested real verified-tier replacement is supplied by Native1386;
no AOT publication is inferred from normal-load counts. Paper and frozen
settings stay unchanged. Case3 timing follows local component preparation.
