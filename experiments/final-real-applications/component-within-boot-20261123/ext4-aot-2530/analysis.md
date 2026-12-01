# AOT job 2530: queue journals and incomplete rollback capture

RQ2/RQ4/RQ5, original todo 1. Job 2530, trial 1796083950284369959, runs from
2026-12-01 00:12:31.005483751Z to 00:30:12.607191917Z, returning 0 after
1061.601708 seconds. The application runner reports `passed=true`: all
eleven segments and ten updates complete, with 842 trusted/zero verified
programs, 800 entries and 36 operations tables published/restored, zero
publication/restoration errors and pipeline findings. All 42 libbpf build
attempts return 0 with ELF and validation statuses 0. Loader, build loop,
pgbench and pg_amcheck return 0. All 8000 keys match, with zero client or
HTTP continuity errors. These statuses are reported alongside the OOM
and capture limits below, not as an error-free-boot claim.

The original AOT 2394 package, existing 2294 repair bound by 2514, and
original 2 GiB/four-vCPU/host CPUs 0–3 settings are used. All segment and
adjacent-pair application/host values remain, including slower candidate
windows. This is a raw-journal observer population rather than an isolated
performance comparison. Host report 2531 returns 0 with zero missing
top-level extra attachments; that attachment count does not describe
completion of inner rollback capture. Both ended worker logs have zero
CC/LD/AR lines. The 42 application builds are separate from the frozen
image build count.

## OOM and original capture state

The kernel log records one global OOM kill of python3.12 PID 29633:
`capture-failure-observations.json` retains its invocation, oom-kill and
Killed-process lines with original kernel-log line numbers. The two
OOM-result text matches in `outcomes.json` describe one kill. WARNING,
BUG and Oops header counts are zero. The victim's argv is not retained,
so its precise command role remains unidentified.

Rollback capture retains 26 files, zero rollback rows in capture-index.csv,
and no links.end.json. Program 164's original rollback functions export
is absent. Its raw program-info, BTF dump and kallsyms files are present,
as are the already-read program inventory and begin-link inventory.
The OOM and incomplete capture remain recorded, with no guest replay.

The host reconstructs 56 alloc function rows from those three retained
inputs. All 56 rows equal the existing live rows, including program/BTF/type
IDs, names, addresses, lengths and kernel symbols; raw-info errors and
missing kernel symbols are zero. The recovery files and input hashes are
separate from the original 126-row serial-derived private-functions.csv.
Recovery does not complete the missing end-link inventory, rollback index,
task/FD reads or trace-stat reads. The original guest archive remains exact.
The first additional host-summary attempt applied len() to the integer
controller.segments; its diagnostic is retained in export-attempt-1.json.
The summary then reads within_boot.observed_complete_segments from the
same original result, without a guest rerun.

## Queue-associated journal observations

All four new private entry/return probes enable with zero errors. The
same-boot JIT/BTF export identifies program 6's release worker at
0xffffffffa000025c with symbol
bpf_prog_a7bd553727dc4f81_retained_entry_release_work. Each of three
raw queue entry/return pairs encloses exactly one stock queue with the
matching callback in the same CPU/PID context. All three stock queues
have complete execute-start/end triples. There are zero decoded boundary
diagnostics and zero private unmatched/pending/running stock events in
the retained capture. No observed printed token maps to multiple raw work
pointers; global collision freedom and complete trace coverage remain open.

| Queue-entry header | count | code_count | active | published |
|---|---:|---:|---:|---:|
| First associated journal | 614 | 0 | 0 | 1 |
| Second associated journal | 0 | 614 | 0 | 1 |
| Third associated journal | 1 | 0 | 0 | 1 |

The three raw work pointers and queue-associated entry_set bases are kept
in the [journal result](../../../obligations/loader-side/callback-release-20261124/object-lifetimes-20261130/journal-2530/summary.json).
Same-boot repair BTF confirms entry_set size 392, release_work offset 64,
retire_work offset 152 and work.func offset 24. The independent host reader's
three stock triples equal the existing report's triples in all original
work/line/time fields. The private retire worker has zero events in this
capture, with its address exported and probes enabled.

These are queue-entry headers and computed container bases, not a direct
private-worker-entry register observation or full pointed-to program array.
The two 614 counts are not added into a unique-program or reclaimed-program
total. The count=1 journal is not assigned a component identity from its
size alone. Physical reclamation, callback leases, full escape closure and
the historical 2472 last-free journal remain separate gaps.

## Other retained observations

The repair entry_alloc program 6 is trusted and attached through global
entry link 1 in before/live/rollback begin inventories. At rollback all
800 published candidate programs remain and all 42 unpublished candidates
are absent; candidate userspace PID lists are empty in that retained
program inventory. Reported JIT 24,205,387 B and memlock 14,647,296 B stay
separate. MemAvailable changes from 1,511,044 to 366,440 KiB, Slab from
10,780 to 789,080 KiB; these aggregate values do not isolate observer cost.

There are 101 complete post-loader RSV triples: 100 directly join inode/dev
to the ten kept files, 74 additionally match a unique same-file write window.
All 100 source writes finish. The raw queue-call observer records 1723
object joins with zero unreturned entries. Constructor/process_one_work
retain their two EINVAL registration errors. Those observations, all
application outcomes, OOM records, partial capture, original archives,
derived recovery and ended worker logs are retained together.

Paper, design, frozen components and measurement settings remain unchanged.
