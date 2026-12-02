# AOT cost, step 1: nginx RIP-sample profile (job 3363)

Script profile-nginx.sh at commit 962e471eb0, run as job 3363 (receipt under the queue store), driver
tools/eval/workloads/applications.py with --sample --interval 0.1, 2 alternating Native/AOT pairs, 4 vCPUs pinned to host CPUs 0-3,
warmup 5 s, 30 s per arm. Raw output: edit-loop-native/raw/attribution/20261201-aotcost-nginx-sample.

| pair | order | nginx.requests Native | AOT | cost ratio | nginx.p99 ms Native | AOT | cost ratio |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | native-aot | 37484.77 | 30171.94 | 1.2424 | 4.81 | 5.24 | 1.0894 |
| 1 | aot-native | 38030.60 | 30836.00 | 1.2333 | 4.86 | 4.97 | 1.0226 |

symbolize.py counts the rips.txt samples of both cycles by function of each image's own symbol table (compiled body names
`.__bpf_native_F_i_j` and `F__batch_N_entry_M` count for F); nginx-sample-by-function.csv holds every function
(Native 2,752 samples, AOT 2,720 samples; rows sorted by AOT percent minus Native percent; `?` = RIPs below the first symbol or outside text).
Largest by AOT samples (Native samples, percent / AOT samples, percent):
queued_spin_lock_slowpath 970, 35.25 / 799, 29.38; ? 229, 8.32 / 260, 9.56; __default_send_IPI_dest_field 248, 9.01 / 235, 8.64;
native_apic_mem_eoi 96, 3.49 / 103, 3.79; ___slab_alloc 124, 4.51 / 94, 3.46; default_idle 91, 3.31 / 42, 1.54.
Largest AOT minus Native sample counts: mas_wr_store_entry 5 / 23, skb_defer_free_flush 5 / 16, mas_prev_slot 0 / 9,
asm_exc_page_fault 9 / 17, kernel_init_pages 14 / 21, tcp_recvmsg_locked 5 / 11.

# AOT cost, step 2: component version of task_rule_resolve on the AOT image

Version: task_rule_resolve.c (kernel/ebpfos/rule_tasks.c, entry task_rule_resolve, called through the 472 resolve_N stubs; one live entry in the Native
and AOT images). A task whose decision supplies no system-call table of its own dispatches through sys_call_table itself: no per-task table is
allocated or copied. Built by prepare.sh (source.py --image aot), package under edit-loop-native/raw/aot-cost-20261201/version/package, tier `auto`.
Publication (image-link, global, `--jit-metadata --load-verified-tiers`) is in each aot arm's publication.json: loaded_programs verified 1 trusted 0,
445 instructions, verifier processed 34,071 instructions, linked 1, restored 1, returncode 0. Wiring: --package of applications.py, syscalls.py, ltp.py,
kselftest.py (aot arm only); the aot arm runs its whole launch as the child of the image-link.

Runs (code commit named; every run stays):
- 3378 (code 7a91c72734): nginx, 1 pair, Native vs AOT+version: requests cost ratio 1.2295, p99 ratio 0.9109.
- 3382 (code b5459a0efe): LTP 158 binaries of the fork, exec, stat, socket, wait, pipe, exit families (checkout b603b3a875, build by ltp-subset.py),
  Native vs AOT+version: 158 compared, 158 identical, 0 differing, 0 unpaired. kselftest.py carries the same --package; no kselftest run was made.
- 3384 (code f2db840ce5): nginx, 10 pairs requested, 8 pairs completed: requests cost ratios 1.3658 1.2140 1.1937 1.2365 1.2180 1.3208 1.3274 1.1956,
  median 1.2272 (min 1.1937, max 1.3658); p99 median 1.1045 (min 0.7951, max 1.2682). The job returned 1 at pair 8: the toolchain image-link file
  changed at 20:43:52Z while the cohort ran (applications.py input check). Fixed in 474316bc92 (the arm stages a copy of image-link).
- 3355, 3358, 3359: profile-nginx.sh stopped at the kernel checkout of --wait-for (fixed in 962e471eb0). 3385, 3397: not run (dependency 3384/3396).
  3396: stopped, inputs/workloads/syscall-bench absent (fixed: run-syscalls.sh without --prepared-tools). 3400: stopped, inputs/workloads/e4/fio absent
  (fixed in 6c6c9b801f: fio files only when USE_FIO).
- 3401 (code 6c6c9b801f): syscall-bench, 1 cycle, Native vs AOT+version, ns per operation, ratio: exec 1,539,256 / 1,370,240 = 0.890; file-stat 592.1 / 789.0 = 1.333;
  socket 854.9 / 1,323.9 = 1.549; file-write 1.349; pipe 1.364; read 1.221; write 1.169; getpid 1.127; mmap 1.241; file-fault 2.275; kv 1.040.
- 3402 (code 6c6c9b801f, run 20261201-aotcost-syscalls-10cycles-r3): syscall-bench, 10 alternating cycles, Native vs AOT+version, median of paired ratios (min-max):
  exec 1.1096 (0.8308-1.3423); file-stat 1.3023 (0.9448-1.4624); socket 1.4288 (1.3336-1.5380); file-write 1.2839; file-fault 1.8082; mmap 1.2753; pipe 1.1329;
  read 1.1266; write 1.1448; getpid 1.1496; kv 1.0222. Native median ns / AOT median ns: exec 1,335,250 / 1,432,215; file-stat 597.8 / 783.9; socket 874.9 / 1,239.5.
  The driver has no fork mode in this run. Recorded values before the version: exec 1.17, file stat 1.22, socket 1.17 (job 1460 family).
- 3403 (code 6c6c9b801f, run 20261201-aotcost-nginx-10pairs-r3): nginx 10 pairs, queued after 3402; raw output edit-loop-native/raw/attribution/20261201-aotcost-nginx-10pairs-r3; its table follows in this file when it ends.
Earlier nginx without the version: 1.1424 (job 1950, 10 pairs), 1.2378 (job 3363, 2 pairs, 1.2424 and 1.2333).

## Job 3403: nginx, 10 alternating pairs, AOT with the task_rule_resolve version

Code 6c6c9b801f; run 20261201-aotcost-nginx-10pairs-r3; raw edit-loop-native/raw/attribution/20261201-aotcost-nginx-10pairs-r3 (pairs.csv, summary.json); queue result 0.

| Metric | Pairs | Median AOT/Native cost ratio | Min | Max | Pairs with request errors |
|---|---:|---:|---:|---:|---:|
| nginx requests/s | 10 | 1.2037 | 1.0369 | 1.3089 | 0 |
| nginx p99 ms | 10 | 0.9761 | 0.3678 | 1.3118 | 0 |
