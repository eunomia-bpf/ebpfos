# Native worker-entry journal diagnostic, job 2542

This is a new untimed observation population using the Native 2470 package
and existing release repair 2294. The frozen image, 2 GiB/four vCPUs,
host CPUs 0–3, real nginx/Redis/PostgreSQL/libbpf workloads, eleven
30-second segments and ten updates are unchanged. The hardware observer's
pause is included in these outputs; they do not replace the existing
performance cohorts or earlier OOM/partial-export outcomes.

Job 2542 returned 0 in 1413.394364904 seconds. Host collection 2543 returned
0 in 6.761135784 seconds; both ended worker logs have CC/LD/AR 0/0/0.
Eleven segments completed. All 842 programs loaded in the trusted tier;
800 entries and 36 tables published and restored, with zero publication,
restoration or pipeline errors. The 42 application builds each returned 0,
produced a valid ELF and passed validation. The build loop and PostgreSQL
check returned 0. Redis checked 8,000 keys with zero mismatches; recorded
client/integrity errors and HTTP continuity failures are zero.

The rollback inventory retains 800 published programs and omits the 42
unpublished programs. The exposed candidate PID lists normalize to empty;
this does not identify every possible kernel reference. Reported candidate
JIT bytes are 24,217,537 and memlock bytes 14,647,296, distinct fields with
different accounting. Neither is the exact physical-memory increment.
The archive, serial stream, per-client samples, segments, adjacent pairs,
publication/retention data and all 42 build metric records are preserved.
There were no missing configured export attachments.

The hardware snapshot contains 1,228 program pointer slots representing
614 distinct text programs, each appearing twice with observed refcnt 5.
All IDs match the actual text-program list and live/rollback inventories.
The remaining 186 published table-only programs are outside this array;
the header reports table_count 36 and a tables pointer, but its internal
references were not read. [Detailed journal evidence](../../../obligations/loader-side/callback-release-20261124/journal-body-20261201/results-2542/analysis.md)
separates these populations and records the single worker's context.

The captured reference array does not implement per-request composition
handoff or prove complete object ownership or physical retirement. No
additional Native/AOT timing group is inferred from this diagnostic run.
