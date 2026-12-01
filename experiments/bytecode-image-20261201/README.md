# eBPF bytecode image, whole-image publication (job 3309)

Job 3309 (queue group kvm, 8 GiB, started 2026-12-01 13:56:45 UTC, ended 18:06:13 UTC, rc 0). Command, run from the shared checkout
(runtime/cli.py last changed in commit 5caa9e1d1b before the job):

    ebpfos --bundle BUNDLE vm --image native --memory 7168 --idle-timeout 3600 --out OUT --publish-image PLAN --command 'sh image-check.sh'

Guest: Native image (`native.bzImage`, kernel c6426300d83284b1a41d6fc039ca20944912e017), 4 vCPUs, 7,125,268 kB MemTotal. Plan: 29,725 objects in 19 shards
(`python3 -m tools.release.bytecode`), loader `image-link --load-verified-tiers --keep-native`, one process per shard, shards started one after the other.
Raw output: edit-loop-native/raw/bytecode-image-3309-20261201 (pub-out/vm: per-shard `.json.gz` receipts and `.out.gz` logs, kernel.log.gz, progress.txt.gz).
Per-shard table produced by summarize.py (this folder) into summary-3309.tsv.

## Numbers

| quantity | value |
|---|---:|
| shards published (progress marks) | 19 in 14,728.6 s |
| loaded, verified tier | 7,612 |
| loaded, trusted tier | 4,195 |
| linked entries (sum of receipts) | 4,605 |
| restored entries (sum of receipts) | 953 |
| refused | 0 |
| pipeline_bugs (sum of receipts) | 17,918 |
| hello inside / outside | 63,001 / 0 (1 publication, 1 rollback) |
| Redis commands in 30 s | 1,953,569 |
| MemAvailable at boot / published / restored | 6,201,128 / 5,104,824 / 5,161,624 kB |
| out-of-memory kills of image-link in the guest kernel log | 16 |
| `BPF program is too large` lines in the shard logs | 115 |

## Per shard

| shard | definitions | objects started | objects finished | loaded verified | loaded trusted | pipeline_bugs | linked | restored | seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 000 | 1,846 | 736 | 735 | 480 | 255 | 1,111 | 0 | 0 | 831.5 |
| 001 | 1,878 | 230 | 229 | 153 | 76 | 1,649 | 0 | 0 | 283.1 |
| 002 | 1,889 | 1,889 | 1,889 | 1,271 | 618 | 0 | 1,858 | 0 | 2,708.5 |
| 003 | 1,842 | 500 | 499 | 341 | 158 | 1,343 | 0 | 0 | 776.6 |
| 004 | 1,848 | 440 | 439 | 295 | 144 | 1,409 | 0 | 0 | 468.7 |
| 005 | 1,867 | 158 | 157 | 104 | 53 | 1,710 | 0 | 0 | 176.3 |
| 006 | 1,883 | 1,220 | 1,219 | 810 | 409 | 664 | 0 | 0 | 722.5 |
| 007 | 1,841 | 1,841 | 1,841 | 1,212 | 629 | 0 | 1,794 | 0 | 2,866.2 |
| 008 | 1,850 | 167 | 166 | 97 | 69 | 1,684 | 0 | 0 | 234.2 |
| 009 | 1,845 | 309 | 308 | 211 | 97 | 1,537 | 0 | 0 | 573.5 |
| 010 | 1,557 | 454 | 453 | 261 | 192 | 1,104 | 0 | 0 | 683.7 |
| 011 | 1,946 | 122 | 121 | 68 | 53 | 1,825 | 0 | 0 | 389.1 |
| 012 | 1,930 | 75 | 74 | 48 | 26 | 1,856 | 0 | 0 | 237.6 |
| 013 | 1,948 | 734 | 733 | 433 | 300 | 1,215 | 0 | 0 | 1,930.6 |
| 014 | 1,134 | 736 | 735 | 489 | 246 | 399 | 0 | 0 | 893.2 |
| 015 | 693 | 693 | 693 | 465 | 228 | 0 | 683 | 683 | 601.9 |
| 016 | 1,615 | 1,204 | 1,203 | 779 | 424 | 412 | 0 | 0 | 157.0 |
| 017 | 74 | 74 | 74 | 50 | 24 | 0 | 69 | 69 | 41.1 |
| 018 | 239 | 239 | 239 | 45 | 194 | 0 | 201 | 201 | 119.7 |
| total | 29,725 | 11,821 | 11,807 | 7,612 | 4,195 | 17,918 | 4,605 | 953 | 14,728.6 |

`seconds` is the difference between consecutive progress marks. The guest kernel log holds 16 `Out of memory: Killed process ... (image-link)` lines
(pids 78 to 11032); the first report (pid 78) lists slab_unreclaimable 1,535,657 pages and unevictable 214,984 pages of 1,834,878 RAM pages,
with `bpf_check`, `bpf_is_state_visited` and `bpf_copy_verifier_state` in the call trace.
