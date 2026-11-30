# Native private release workers, job 2520

RQ2/RQ4/RQ5. Three complete stock workqueue queue/start/end sequences identify
the corrected private retained_entry_release_work body. The real-application
run fails overall: guest OOM kills cc1 during build iteration 39, the fortieth
attempt. Both observations remain in this result; the guest is not replayed.

Setup is the original Native 2470 filesystem package and existing release2294
component on frozen c6426300d8, with the existing map_create prerequisite.
The two-GiB/four-vCPU/CPUs0–3, eleven 30-second segments, ten updates,
HTTP/Redis-AOF/PostgreSQL c16j4/libbpf and ten kept-file witness remain unchanged.
The new observer also exports entry_alloc's private JIT functions and observes
the requested workers through existing stock workqueue events. No kernel,
image, Native, component or tool binary was rebuilt. The intentional application
build workload is retained separately. Each of the three queue worker logs
for jobs 2520, 2521 and 2522 has zero frozen-build CC/LD/AR lines.

| Observation | Result |
|---|---:|
| Queue worker return / complete segments / updates | 1 / 11 / 10 |
| Candidate trusted / verified | 842 / 0 |
| Entries published / restored | 800 / 800 |
| Operation tables published / restored | 36 / 36 |
| Publication / restoration errors | 0 / 0 |
| Checked Redis keys / mismatches / client errors | 8,000 / 0 / 0 |
| Build attempts / valid ELF and validation / failed attempt | 40 / 39 / 1 |
| Loader / pgbench / pg_amcheck status | all 0 |
| Build-loop status / guest cc1 OOM kills | 2 / 1 |
| Private release-worker complete queue/start/end sequences | 3 |
| Private retire-worker sequences observed | 0 |
| Post-loader ext4 callback triples with kept inode/device joins | 100 |
| Same-file unique containing write-interval joins | 29 |
| Queue-call object joins / unreturned boundaries | 1,869 / 0 |
| Published candidate programs retained / unpublished absent | 800 / 42 |

## Private-body observation

The same-boot BTF/JIT export identifies program 6's
retained_entry_release_work at 0xffffffffa0000264, length 2,108 bytes,
with kernel symbol bpf_prog_b8630ed9f75459c0_retained_entry_release_work.
The captured kallsyms address and all nine stock events agree with that
identity. [native-private-worker-callbacks.csv](native-private-worker-callbacks.csv)
retains the three queue/start/end line joins and times; the original selected
lines are preserved separately. The executions end at 842.756881,
904.063874 and 1230.145878 guest seconds.

Program 6 and its installed global entry link remain in before/live/rollback
snapshots. This supplies the previously missing finite observation that the
corrected release body is dispatched and returns. The records do not expose
which entry_set or code journal each invocation releases, so three executions
are not assigned to all 800 retained graphs. The separate private
retained_entry_retire_work function is exported but has no observed execution
in this capture. Its silence is not a universal no-execution claim.

The initial reader 2521 partitioned only `function=NAME`; stock execute-start
and execute-end actually print `function NAME`. It reported three pending
private queues and misplaced their starts/ends in the ext4 population. Those
initial derived outputs remain in reader-2521-initial. The shared parser now
reads both stock formats. Reader 2522 rereads the same guest, finds all three
private sequences, and leaves zero unmatched/pending private or ext4 events.
All 100 ext4 post-loader triples still directly match the ten kept files.
This correction adds no guest replay or new observation denominator.

## Application failure and retained memory

The fortieth build returns 2 with missing ELF/validation results, while all
preceding 39 builds return 0 and validate. The kernel reports one global OOM
kill of cc1 PID 3760. [failure-observations.json](failure-observations.json)
and [build-outcomes.csv](build-outcomes.csv) retain its outcome and raw log
locations. MemAvailable is 1,534,004 KiB before apps and 353,328 KiB after;
Slab is 10,208 and 789,220 KiB, respectively. These snapshots and this failure
do not isolate the source of memory growth or attribute it solely to the
observer. The overall failure remains even though all timed segments and
network/database checks complete. No performance gain is claimed.

All 800 published candidate IDs remain after rollback, all 42 unpublished
IDs are absent, and candidate userspace owners are absent in that snapshot.
Reported candidate JIT 24,217,537 bytes and memlock 14,647,296 bytes remain
separate accounting values, not a physical RAM sum or reclaimed-byte count.
The repair conservatively retains published graphs for the guest lifetime.

Both unsupported callback probes still report EINVAL; their setup and the
positive stock events remain preserved. Complete escaped-address/alias
coverage, callback composition inheritance, physical reclamation and the
historical 2472 last-free journal remain open. This run does not establish
those properties or silently replace the earlier successful 2512 result.

Full guest archive, serial, all clients, transactions, host context and every
segment accompany this report. Reader 2522 returns 0 with no requested
attachment missing. Original queue paths identify each trial independently.
