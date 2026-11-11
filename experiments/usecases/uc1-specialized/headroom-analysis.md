# UC1 headroom: how much of the pread path could a specialization remove?

## Question
Per-file or per-process kernel functions are only worth building if the path they
specialize has work to remove. The earlier test (two stock kernels, one with the
LSM, audit, memcg, seccomp, fsnotify and CPU-mitigation features on) is gone: one
Workspace holds one kernel and one base. This answers it against the one Native base.

## Setup
Tree `edit-loop-native`, 04-isolation configuration; Native image and compiled
(aot) image, 4 vCPUs, 2 GiB, `pti=off`. The shared low-level `file-read` workload (64-byte
`pread` loops on a tmpfs file) runs 300 times in the guest; the host reads every vCPU's
instruction pointer through QMP every 0.1 s (`tools/kvm_guest/rip_sampler.py`,
`experiments/perf/attribution/run.py`, jobs 360 and 361, raw in
`TREE/raw/attribution/pread2-{native,aot}`). Samples are counted by symbol of the guest's own
kallsyms; idle samples are set apart. This configuration has LSM, audit, memcg, seccomp,
fsnotify and mitigations compiled out, so none of their code is on the path.

## Results (Native, 401 busy samples)
| Group | Share of busy samples |
|---|---:|
| System-call entry and exit (`entry_SYSCALL_64`, `do_syscall_64`, sysret, exit-to-user) | 29.5% |
| Data movement (`_copy_to_iter`, `copy_page_to_iter`) | 13.7% |
| Page cache and tmpfs read (`shmem_file_read_iter`, `shmem_get_folio_gfp`, `filemap_get_entry`, xarray, `folio_mark_accessed`) | 28.1% |
| User space of the workload | 12.7% |
| Generic VFS (`vfs_read`, `fdget`, `ksys_pread64`, `__x64_sys_pread64`, `rw_verify_area`) | 9.7% |
| Access-time update (`atime_needs_update`, `touch_atime`, `current_time`) | 4.5% |

A specialization that fixed the file's type could at most remove the generic VFS and
access-time rows: about 14% of busy samples, and in practice less (the descriptor lookup
and the permission check stay). The compiled image's cost on the same path is 1.12 times
Native (189.8 ms against 169.5 ms per 300 loops; JIT code is 24% of its busy samples).

## Limits
401 samples per image: a share is known to about ±2.5 points. One workload on one file system.
The 14% is an upper bound from symbol shares, not a measured gain.

## Conclusion
In this configuration the removable work (at most about 14%, realistically under 10%) is
smaller than the compiled-code overhead (12%) that any compiled replacement pays, so a
specialized pread path cannot beat the Native base here; the earlier 1.048 and 0.95 are
consistent with that. A configuration where specialization could win has the
features it removes switched on: CONFIG_SECURITY with an LSM, CONFIG_AUDIT/AUDITSYSCALL,
CONFIG_MEMCG, CONFIG_SECCOMP, FSNOTIFY, CPU mitigations and HARDENED_USERCOPY. That
needs the one base to change; it is not built here.
