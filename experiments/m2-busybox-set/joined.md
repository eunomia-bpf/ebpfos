# BusyBox executed-function set

The original four-vCPU KVM BusyBox trace observed 1,239 ftrace-visible function addresses; 1,077 joined exactly to the original LTO IR. The preserved 1,077-name frontier table is the fixed selection for this round. **1,071** names join uniquely to the current IR; **6** do not.

Pinned kernel gitlink: `29dd1b55b9299f6f3fe3331f30119dee5fac432f`; compiler-pass revision: `1d64a6a61d20eb43e27a9576856bfbdc47266555`; Clang/LLVM: `Ubuntu clang version 18.1.3 (1ubuntu1)` / `Ubuntu LLVM version 18.1.3`. Guest image SHA-256: `bbd04633a1337d65a6346350678e85c765b6eedbe6146c02bd50a96278403fa3`. 2 real four-vCPU KVM batches completed.
The 1,077 names come from the earlier BusyBox function trace; that trace image differs from this LTO/verifier image. Exact-name joins are comparative. A synthetic-entry verifier pass is load admission, not live execution. Arena compat isolation is not verification.

| Subsystem | Joined to current IR | BPF compiled | Guest verified |
| --- | ---: | ---: | ---: |
| irq | 25 | 3 | 1 |
| locking/rcu/workqueue | 59 | 13 | 1 |
| mm | 247 | 34 | 4 |
| other | 137 | 14 | 6 |
| pipe | 16 | 3 | 0 |
| process/exec | 98 | 10 | 2 |
| sched/time | 148 | 28 | 4 |
| syscall entry | 4 | 1 | 0 |
| tty/serial | 33 | 1 | 0 |
| vfs + ramfs/tmpfs | 304 | 33 | 5 |
| **Total** | **1,071** | **140** | **23** |

Raw current compiler and verifier rows: `results/m2-busybox-cycle-20261002/round-8e9a6f0c`. The original trace summary is retained in git history; its raw `/tmp` trace was lost in the workspace restart.
