# Callback object observations, job2509

Question: which kept files own the private callbacks executed after the original loader exits?

Setup: frozen c6426300d8 Native image, immutable Native2470 package, 2GiB/four vCPUs on CPUs0–3; eleven30-second segments/ten policy updates, continuous HTTP/Redis-AOF, PostgreSQL c16/j4 and libbpf compilation. Existing ten-file witness performs100 writes after loader/controller exit. It retains file descriptors, not BPF program references. Queue and queue-return probes read inode/device fields using frozen BTF offsets: work-relative inode728B, inode number−680B, superblock pointer−704B and superblock device16B. This is an untimed diagnostic; no image/component/kernel/toolchain build.

| Observation | Result |
|---|---:|
| Functional protocol / segments / updates | pass / 11 / 10 |
| Trusted / normal verified | 842 / 0 |
| Entries published / restored | 800 / 800 |
| Operation maps published / restored | 36 / 36 |
| Redis checked / mismatches / client errors | 8000 / 0 / 0 |
| Builds / build,ELF,validation errors | 44 / 0 |
| Complete queue-call boundary joins | 1819 |
| Captured stock queue/start/end triples | 1819 |
| Completed post-loader triples | 100 |
| Post-loader triples joined to kept inode/device | 100 |
| Object matches with one containing write interval | 58 |
| PID matches with one containing write interval | 0 |
| Unmatched/pending/running/unreturned events | 0 |
| Release probe errors / callback probe errors | 0 / 2 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

The queue/return boundary contains exactly one stock queue event on the same CPU/PID, and both boundary observations agree on raw work pointer, callback address, inode number and device. No nearest-timestamp association is used. The common decoder converts Linux kernel dev_t into major/minor rather than comparing its integer representation with userspace stat.st_dev. All100 post-loader triples identify the ten kept inodes15,17,20–27 on device254:0,ten triples per inode. The direct object observations and original source lines are in native-post-loader-callbacks.csv. Fifty-eight queues additionally lie inside one write interval for that same inode/device;42 do not and are not assigned a unique source write. No queue PID equals the witness PID21458 in a containing interval. Queue context can be another task or interrupt context, so PID correlation is not a substitute for object identity.

Same-boot BPF_PROG_INFO/BTF metadata identifies private ext4_end_io_rsv_work at0xffffffffa056a000 as part of program158. The conservative post-loader marker bound is840.430000s. Last callback completion is841.054573s; bpf_jit_free enters with the same address at911.030919s,69.976346s later. There is no observed callback execution after cleanup and no panic in this run. Function entry is not a physical-page reclamation witness. The unsupported constructor JIT return probe and process_one_work entry probe still returnEINVAL; queue,queue_return and the three address-filtered stock workqueue events all enabled. Full setup/errors and raw serial remain retained.

Hostreader2510 completed0 with no requested attachment missing. Every CSV is below1MB. The complete guest archive, serial, application workers, transactions, host contention and all original segments are retained beside this report; original queue receipts remain at the paths in raw-queue-records.csv. This adds no new gate or runtime admission condition. Old2507 PID/time observations remain unchanged; its unsupported attribution of99 other-PID queues to other applications has been corrected to unknown provenance.

Conclusion: this boot provides a direct kept-file/work-pointer/callback execution observation after loader exit. It does not prove complete escape coverage, physical reclamation, or repair of historical2472. The corrected release component2294 and its earlier2295 conservative-retention regression already exist in the repository; the next functional validation can reuse those compiled bytes with the now-working observer rather than rebuilding or creating another retention implementation.
