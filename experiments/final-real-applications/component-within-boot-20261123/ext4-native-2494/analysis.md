# Native ext4 callback address diagnostic, job 2494

Question: which private callback and release path explain the post-rollback JIT exception in Native 2472?

Same frozen c6426300d8 Native image, immutable producer2470 package retained2474, 2-GiB/four-vCPU guest on host CPUs0–3, eleven 30-second segments and ten policy updates, with continuous HTTP/Redis-AOF/PostgreSQL and libbpf compilation. Optional read-only JIT inventories and release tracing were added to the previous experiment tool; no kernel, image, loader, verifier, JIT or application binary was rebuilt.

| Actual observation | Result |
|---|---:|
| Completed segments / policy updates | 11 / 10 |
| Loaded trusted programs / normally verified | 842 / 0 |
| Entries published/restored | 800 / 800 |
| Operations maps published/restored | 36 / 36 |
| Transaction/pipeline errors | 0 |
| Redis keys / mismatches / connection errors | 8,000 / 0 / 0 |
| Compilation attempts / valid ELF / validations passed | 41 / 41 / 41 |
| Loader/build-loop/Pgbench/Pg-check statuses | all0 |
| Kernel Oops/panic/OOM | none recorded |
| Release kprobes registered | 0 / 5 |

The full guest archive, raw serial, receipts, host load/run-queue data and every observed segment are retained beside this report, exported by host reader2497 with no missing requested attachment. This was planned as a diagnostic; segment metrics remain in the raw export and do not establish a repair of the previous failure.

Live and rollback BPF_PROG_INFO records join program158/BTF134/type16677 to private ext4_end_io_rsv_work, address0xffffffffa056a000, length4096. The program root is ext4_alloc_inode; ext4_destroy_inode is program156 and has26 JIT functions, while the constructor graph has56. private-functions.csv retains all164 live/rollback records. The callback and its owning program were still resident at the rollback observation in this guest. No extra BPF FD was kept by the observer beyond each read.

The numerical callback address matches the fault address seen in2472, but these are different boots; this is corroboration rather than a direct historical address/ownership proof. This guest did not reproduce the panic, which does not show that the asynchronous-lifetime defect is fixed.

All five release-probe definitions failed with ENOENT because /sys/kernel/tracing was not mounted; the trace reader could not start either. Thus there is no observed entry-release, program-free or JIT-free event and no last-journal conclusion. release-trace-registration.json retains every error. The next diagnostic reuses the existing tracefs mount helper before registering these probes; benchmark settings and package bytes remain unchanged. No FD pin, delayed retirement, old-image callback substitution or new admission check is introduced.
