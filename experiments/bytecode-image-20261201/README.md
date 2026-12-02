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

## Job 3309: what the receipts and logs show for the unfavourable numbers

Read with `python3 summarize.py OUT PLAN` (this folder) from the raw output.

pipeline_bugs 17,918 = 29,725 definitions - 11,807 loaded programs. Every one of these definitions has `program_id` 0, `load_error` 0 and no rejection text in its receipt.
- Loader progress (`loading` / `loaded` lines of the shard logs): 11,821 objects started, 11,807 finished. 14 objects were in `BPF_PROG_LOAD` when their loader ended (shards 000, 001, 003, 004, 005, 006, 008, 009, 010, 011, 012, 013, 014, 016); the other 17,904 definitions belong to objects the loader never started.
- The guest kernel log holds 16 `Out of memory: Killed process N (image-link)` lines: 15 raised by image-link inside `bpf_check` (`copy_array` 6, `__kmalloc_cache_noprof` 7, `bpf_push_jmp_history` 1, one report with a mixed trace), 1 raised by `grep` (page fault in the progress loop of the guest script; victim pid 2586). 14 victims are the loaders of the shards above.
- Shards 002 and 007 published (linked 1,858 and 1,794 entries) and have restored 0: they are the other 2 victims. linked 4,605 - restored 953 = 3,652 = 1,858 + 1,794. Shards 015, 017, 018 linked 683, 69, 201 and restored the same numbers.
- First-attempt (verified tier) rejections of the loaded part: errno -13 232, -22 67, -28 115. The 115 `-28` rejections are the 115 `BPF program is too large. Processed 128000001 insn` lines (BPF_COMPONENT_LIMIT_INSNS is 128,000,000), all in `__traceiter_*` definitions, and each such definition then loaded at the trusted tier. The plan names 338 `__traceiter_*` definitions: 189 verified, 149 trusted. The verifier time printed in the logs of the logged attempts adds up to 9,860.9 s of the 14,728.6 s.
- Guest memory at the first kill (pid 78): slab_unreclaimable 1,535,657 pages, unevictable 214,984 pages, of 1,834,878 RAM pages.

## Loader change (commit dc19d9cd1d)

`runtime/link/image_link.c`: with `--load-verified-tiers`, an object that has a verified-tier entry is loaded by a child process whose `oom_score_adj` is 1000; the loader sets its own to -1000.
The child's result, the index of the entry in load and the verifier log (a shared mapping) return to the loader. A child that returns no result (signal) counts as a failed first attempt, which the existing tier policy retries at the trusted tier;
the loader prints `load child <object> ended by signal N`. When the child returns success the loader loads the object itself. The receipt is rewritten at most every 30 s instead of after every object.
Test: `runtime/tests/test_publish_image_kvm.py`.

### Job 3391: small plan, 3,072 MiB guest

`mini-plan.py` cut 78 definitions out of the 3309 plan: the 74 definitions of shard 017 and 4 `__traceiter_*` definitions (`__traceiter_ma_write`, `__traceiter_iomap_dio_complete`, `__traceiter_global_dirty_state`, `__traceiter_dma_alloc_sgt_err`, the last the object that ended shard 000's loader in 3309). `run-mini.sh`, bundle whose rootfs holds the loader of commit dc19d9cd1d (`swap-loader.py`), `--memory 3072`.
Result: loaded 50 verified and 28 trusted, linked 73, restored 73, pipeline_bugs 0, refused 0, command rc 0; first-attempt errnos -13 1 and -10 4; the guest kernel log holds 4 OOM kills of image-link (pids 132, 275, 322, 363) and the shard log 4 `load child ... ended by signal 9` lines; 306.9 s from boot mark to shard mark; MemAvailable 2,591,948 kB at boot, 2,566,228 kB published, 2,567,116 kB restored.
Raw output: edit-loop-native/raw/bytecode-image-3391-20261201.

## Job 3398: whole-image run after the loader change

Submitted 2026-12-01 21:06:55 UTC as `publish-image.sh BUNDLE PLAN WORK` (this folder; the command of job 3309: `ebpfos vm --image native --memory 7168 --idle-timeout 3600 --publish-image PLAN --command 'sh image-check.sh'`), repository commit 7edd9db32f, bundle rootfs with the loader of commit dc19d9cd1d, same plan as 3309.

## Job 3398: whole image with the verifier load in a disposable child (loader dc19d9cd1d, repository 7edd9db32f)

Same command and plan as 3309; guest 7,168 MiB configured (8,192 MiB reserved on the host, peak host RSS 7,808,092 KiB). Start 2026-12-01 21:07:31 UTC.

| Shard | Seconds since boot at shard end | MemAvailable kB | Slab kB |
|---|---:|---:|---:|
| 000 | 2,817.80 | 5,664,088 | 138,656 |
| 001 | 5,849.70 | 5,198,552 | 204,268 |
| 002 | 8,304.70 | 5,068,840 | 271,372 |
| 003 | 11,522.27 | 4,619,888 | 338,220 |
| 004 | 14,573.66 | 4,125,368 | 404,272 |
| 005 | 17,584.21 | 3,930,196 | 474,732 |
| 006 | 20,933.97 | 3,527,864 | 545,316 |
| 007 | 24,127.86 | 3,229,244 | 619,760 |
| 008 | 27,110.10 | 2,920,548 | 691,248 |
| 009 | 29,729.36 | 2,487,188 | 759,296 |
| 010 | 32,184.16 | 2,068,360 | 824,172 |
| 011 | 34,980.18 | 1,464,176 | 933,288 |
| 012 | 37,379.15 | 903,452 | 1,043,940 |
| 013 | 39,149.47 | 275,976 | 1,157,064 |
| 014 | 39,821.66 | 63,960 | 1,209,736 |
| 015 | 40,193.36 | 61,624 | 1,230,352 |

After shard 015 the guest serial log records "Kernel panic - not syncing: System is deadlocked on memory"; the command reports "vm guest incomplete" and returns 1 (queue entry result 0). Shards 016-018, the restore step, hello and Redis did not run in this job. Raw: /workspaces/.agent-state/ebpfos-lanes/bytecode/pub.log and pub-out/.
