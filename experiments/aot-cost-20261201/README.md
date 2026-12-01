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
