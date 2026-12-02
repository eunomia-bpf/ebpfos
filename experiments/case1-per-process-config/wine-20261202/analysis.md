# Wine userland input, 2026-12-02

Question: run a Windows program that accesses memory below the machine's mmap_min_addr in a selected Wine process tree, with a peer retaining the machine setting in the same Native guest.

Setup: kernel c6426300d8; retained Native at /workspaces/store/trees/edit-loop-native/inputs/native.bzImage. Wine is a distribution userland dependency in a workload data volume produced by tools.kvm_guest.data_disk. No boot image or kernel is built. The comparison is Native and Native plus the existing cap_mmap_addr component. The planned cohort is seven boots per arm, once, after a real application preflight.

| Observed item | Value |
|---|---:|
| Ubuntu wine64 archive candidate | 9.0~repack-4build3 |
| Wine files in retained compilation root /usr/lib/wine | 0 |
| Host dry-run exit status | 0 |
| Host MemAvailable, GiB reported by free -g | 22 |
| Application preflight boots | 0 |
| Cohort boots | 0 |

The existing 2026-11-23 Wine registry records contain 16 workers, 16,384 matched registry values and zero import/query errors across both machine settings and scoped settings. The page-zero probe in that workload is a separate Linux ctypes mmap call. Those records remain unchanged.

Source observations: Wine 9.0's Wine64 preloader reserves its first DOS range at 0x10000. Its DOS allocator attempts page zero but can return a range starting at 4096 after that mapping fails. Wine 9.0 dispatches DOS executables to DOSBox. A custom PE64 allocator test is not an unchanged Wine test or a legacy application; no such test is used as the application's cohort input here. The application field remains null.

Sources:

- https://github.com/wine-mirror/wine/blob/wine-9.0/loader/preloader.c
- https://github.com/wine-mirror/wine/blob/wine-9.0/dlls/ntdll/unix/virtual.c
- https://github.com/wine-mirror/wine/blob/wine-9.0/dlls/krnl386.exe16/dosmem.c
- https://github.com/wine-mirror/wine/blob/wine-9.0/programs/winevdm/winevdm.c

Preparation command is in config.json; host-dry-run.json retains the producer's preparation preview. Next: read the queued preparation's worker.log and receipt.json, record the installed Wine package versions, select a Windows application with its published source/version, and run machine/scoped preflight before the single seven-boot-per-arm cohort. The program's exit/output check, peer mmap result during publication, publication/restoration entry counts and load tiers are recorded per boot.
