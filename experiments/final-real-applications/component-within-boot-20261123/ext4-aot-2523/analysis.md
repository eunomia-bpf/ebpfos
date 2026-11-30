# AOT private release workers, job 2523

RQ2/RQ4/RQ5. The real-application run completes successfully and records three
complete stock queue/start/end sequences for the existing corrected private
retained_entry_release_work body. This is the AOT observation corresponding
to Native 2520; Native's build OOM remains its own recorded failure.

The frozen AOT image uses its original 2394 filesystem package, syscall
map_create prerequisite and release2294 component rebound in job 2514.
No component or frozen binary is compiled in this run. The original
two-GiB/four-vCPU/CPUs0–3, eleven 30-second segments, ten updates and continuous
HTTP/Redis-AOF/PostgreSQL c16j4/libbpf workloads remain unchanged. The only
additional population is the private-worker observer. Intentional application
builds are distinct from the zero frozen-build CC/LD/AR worker-log counts.

| Observation | Result |
|---|---:|
| Queue worker return / complete segments / updates | 0 / 11 / 10 |
| Candidate trusted / verified | 842 / 0 |
| Repair trusted / verified | 1 / 0 |
| Entries published / restored | 800 / 800 |
| Operation tables published / restored | 36 / 36 |
| Publication / restoration errors | 0 / 0 |
| Checked Redis keys / mismatches / client errors | 8,000 / 0 / 0 |
| Build attempts / valid ELF and validation | 42 / 42 |
| Loader / build-loop / pgbench / pg_amcheck status | all 0 |
| Private release-worker complete queue/start/end sequences | 3 |
| Private retire-worker sequences observed | 0 |
| Post-loader ext4 callback triples / kept inode-device joins | 101 / 100 |
| Same-file unique containing write-interval joins | 49 |
| Queue-call object joins / unreturned boundaries | 1,723 / 0 |
| Published candidate programs retained / unpublished absent | 800 / 42 |

## Same-boot body identity

Program 6's retained_entry_release_work is at 0xffffffffa0000278, length
2,108 bytes, with captured kernel symbol
bpf_prog_a7bd553727dc4f81_retained_entry_release_work. The JIT/BTF export,
address-to-kallsyms lookup and all nine stock events agree on this identity.
The three executions end at 645.265861, 723.955857 and 1028.480874 guest
seconds. Exact queue/start/end lines and times remain in
[aot-private-worker-callbacks.csv](aot-private-worker-callbacks.csv).
The separate retained_entry_retire_work is exported at 0xffffffffa0001124,
length 14 bytes, with no observed execution during this capture.

Before/live/rollback snapshots retain trusted entry_alloc program 6 and
global entry link 1, member program 6, cgroup 0, detached=false, owned by
image-link PID 64. The bootstrap receipt's publication_attempted=false and
linked_entries=0 are unfinished owner fields; installed linkage comes from
these snapshots. The finite observations demonstrate dispatch and return of
the corrected release body. They do not reveal the entry_set/code journal
argument of each invocation or assign these three calls to all retained graphs.

The 101 post-loader ext4 sequences include 100 exact joins to the ten kept
inode/device pairs; the remaining sequence is unassigned. All 100 source
writes complete. Forty-nine callbacks also lie in one unique same-file write
interval, and two have the separately retained legacy PID/time correlation.
All observed stock events pair with zero unmatched/pending/running entries.
The two unsupported callback probes still report EINVAL and remain visible.

## Serial transport correction

Initial host reader 2524 fails on physical serial line 22987. One complete
rollback JIT JSON record is followed directly by a queue_return event on
that same line. Both records survive in the original compressed serial.
The shared reader now decodes the first JSON value and preserves its suffix;
the trace parser reads that suffix with physical line number 22987. The
recovered event retains work pointer, callback address, inode 26 and device
266338304. [aot-serial-metadata-suffixes.csv](aot-serial-metadata-suffixes.csv)
and the compressed original combined record document the correction.
Host reader 2525 succeeds with no requested attachment missing. This is a
reread of the same data, with no guest replay or discarded event.

## Accounting and limits

All 800 published candidate IDs remain after rollback, all 42 unpublished
IDs are absent, and candidate userspace owner records are empty at that
snapshot. Candidate reported JIT 24,205,387 bytes and memlock 14,647,296 bytes
are separate accounting values. Repair reported JIT 3,881 bytes and memlock
8,192 bytes are separate again. These are not physical RAM sums or reclaimed
byte measurements. MemAvailable is 1,496,772 KiB before apps and 343,896 KiB
after; Slab is 10,780 and 789,356 KiB. No isolated memory-cost attribution is
made from these aggregate snapshots.

The existing conservative repair retains published graphs for the guest
lifetime. Complete escaped-address/alias coverage, callback composition
inheritance, physical reclamation and the historical 2472 last-free journal
remain open. Absence of retire-worker events is not a universal no-execution
claim. The successful AOT run does not erase Native 2520's OOM or establish
an isolated performance gain. This Native/AOT observation collection is now
reported; no replacement cohort is queued.

Complete guest archive, serial, clients, transactions, host context, all
segments and build outcomes accompany this report. Queue paths and worker
logs retain the failed initial reader and successful corrected reader.
