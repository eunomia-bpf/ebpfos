# Four ordinary filesystem entries under concurrent file operations

All four selected filesystem functions execute in both compiled copies through
Linux's own callers: `count_mounts`, `deactivate_super`, `get_next_ino` and
`vfs_statx_path`. This adds workload coverage for already-installed functions,
not compiler admissions or new bindings. `count_mounts` was unobserved in the
earlier BusyBox cohort. These four are members of the historical 1,684-function
`fs/*.c` source census; four selected entries do not establish a complete VFS,
ramfs or tmpfs implementation. Other kernel code remains native.
[Scope](inode-module-scope.csv), [every case](inode-cases.csv).

| Fixed-window entry | Native, two commands | First copy | Second copy |
|---|---:|---:|---:|
| count_mounts | 8 | 4 | 4 |
| deactivate_super | 16 | 8 | 8 |
| vfs_statx_path | 204,820 | 102,410 | 102,410 |
| get_next_ino | 20,494 | 10,247 | 10,247 |

Each command mounts ramfs and tmpfs in separate one-worker/four-worker cases.
Each worker creates 2,048 files, checking statx by descriptor and pathname,
hard links, rename, link counts and data. All primary file inodes stay live
until a parent checks uniqueness within that mounted filesystem: the first
file is unlinked but kept open, and the rest remain named. This crosses the
source inode allocator's 1,024-number per-CPU batch size, without testing its
32-bit wraparound. Ramfs's four-worker case reaches the compiled inode
allocator on CPUs 0/1/2/3 in both copies. Tmpfs cases have zero get_next_ino
calls; their source `shmem_reserve_inode` uses different inode allocation.
Both filesystems reach statx on all four worker CPUs. Mount/lifetime entries
are observed on parent CPU 0. [CPU/function counts](inode-cpu-counts.csv),
[actual worker placement](../safety/inode-workers.csv).

Removable fentry programs count only exact case task names, inherited by the
workers. Counts cover the complete case, including mount, directories, timed
creation, validation, cleanup and unmount. They are not just file creations.
The generic optional map holds function/case/phase buckets; no source arguments
or return values are read. Legacy phase totals equal the sum of case buckets,
all 12 attachments succeed and recursion misses are zero. Native fixed counts
equal the sum of both copies in every case/function.
[Phases](inode-hits.csv), [attachments](inode-attachments.csv),
[misses](inode-misses.csv), [job counts](inode-job-calls.csv).

The other fixed job names have zero calls under this task-name filter, which
does not establish their global call coverage. No all-body input differential,
whole-subsystem closure or per-call timing is inferred from these counts.
Raw: `results/ev-eval-20261016-28/`, six real KVM guests.
[Setup](../overhead/inode-analysis.md), [bounded behavior](../safety/inode-analysis.md).
