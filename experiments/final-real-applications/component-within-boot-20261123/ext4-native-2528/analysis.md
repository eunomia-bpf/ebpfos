# Native job 2528: raw private-worker queue journals

RQ2/RQ4/RQ5, original todo 1. Job 2528, trial 1796082220438557331, ran from
2026-11-30 23:43:41.047059124Z to 2026-12-01 00:05:04.281180391Z and returned
0 (1283.234121 seconds). Host-only report job 2529 also returned 0, with
zero missing attachments. Both ended worker logs have zero CC/LD/AR lines.
The 43 libbpf builds are the existing application workload, separate from
the frozen-image build count. No image, kernel, Native or toolchain build
occurs. The previous job 2520's OOM and overall failure remain reported.

The original Native 2470 package and existing release 2294 repair run with
the original 2 GiB/four-vCPU, eleven 30-second segments and ten updates.
All eleven segments complete. The transaction loads 842 trusted and zero
verified programs, publishes/restores 800 entries and 36 operations tables,
with zero publication/restoration errors or pipeline findings. All 43 build
attempts return 0, with ELF and validation statuses 0. The loader, build loop,
pgbench and PostgreSQL check return 0. All 8000 keys match, with zero client
or HTTP continuity errors. The kernel log has zero WARNING/BUG/Oops/OOM
headers. All segment and adjacent-pair values, including slower candidate
windows and host contention, stay in the exported tables. This observer
population supplies no isolated performance-gain estimate.

Program 6, entry_alloc, remains trusted and attached through global entry
link 1 in before/live/rollback snapshots. At rollback, all 800 published
candidate programs remain and all 42 unpublished candidates are absent;
candidate userspace PID lists are empty. Reported JIT bytes 24,217,537 and
memlock bytes 14,647,296 stay separate, rather than a physical-memory sum.
MemAvailable changes from 1,533,500 to 360,848 KiB, Slab from 10,232 to
789,408 KiB; aggregate workload changes do not isolate the observer's cost.

## Raw work and journal association

The four new private queue entry/return probes enable with zero errors.
Same-boot JIT/BTF exports associate program 6's release callback at
0xffffffffa000025c with the captured kallsyms symbol. There are three
complete private release-worker triples, and zero private retire-worker
observations. Existing constructor/process_one_work probes retain their
two EINVAL registration errors; those are separate from the four new probes.

Each raw queue entry has one enclosed stock queue event in the same CPU/PID
call context; each matching return preserves raw work and callback. The
source-name/offset-based container calculations and original event lines
are retained in the [journal reader result](../../../obligations/loader-side/callback-release-20261124/object-lifetimes-20261130/journal-2528/summary.json).
That reader exits 0 on the retained serial data. Its three stock triples
exactly match the existing report's independently reduced triples. No
unmatched/pending/running private stock events or raw boundary gaps occur
in this capture, and no printed token maps to multiple observed raw work
pointers. This does not establish collision freedom outside the capture.

| Queue-entry header | count | code_count | active | published |
|---|---:|---:|---:|---:|
| First associated journal | 614 | 0 | 0 | 1 |
| Second associated journal | 0 | 614 | 0 | 1 |
| Third associated journal | 1 | 0 | 0 | 1 |

The original work pointers and computed entry_set bases are distinct in
these three records. The same boot's archived repair BTF confirms entry_set
size 392, release_work offset 64, retire_work offset 152 and work.func offset
24. The journal header offsets also match. These are queue-entry header
observations: program arrays are pointers, not their contents. The two
614 counts are not added into a unique-program or reclaimed-program total.
The third journal is not assigned a component identity from count=1 alone.
Computed queue-associated container bases are not a direct private-worker
entry register read, a full graph journal, or the historical 2472 last-free
journal. Physical reclamation and callback leases remain open.

The existing RSV observer records 100 post-loader complete triples, all 100
directly joined by inode/dev to ten kept files, 37 additionally falling in
a unique same-file write interval. There are 1801 raw queue-call object
joins and zero unreturned entries. These inode observations stay separate
from the private release-worker's journal layout.

Full guest archive, serial, clients, transactions, captures, kernel log,
build metrics, memory/host observations, ended worker logs and queue record
paths are retained here. Paper, design and frozen measurement settings stay
unchanged. No guest is replayed to improve a result.
