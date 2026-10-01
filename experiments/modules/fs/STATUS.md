# M3 ramfs (2026-10-01)

- Unchanged `fs/ramfs/inode.c` and `fs/ramfs/file-nommu.c` emit BPF objects through the arch scaffold. Raw: `results/m3-20261001/fs-{inode,file}-object/`. The no-MMU configuration differs from the live x86 KVM kernel; MMU source compilation currently stops at the incomplete generic `asm/pgtable.h` port (`results/m3-20261001/fs-file/compile.log`). These objects are diagnostics, not admitted components. Arena compat provides isolation, not verification.
- Real 4-vCPU KVM native-route baseline: `results/m3-fs-native-20261001T101723Z/guest.log`. One mounted ramfs file kept its inode and passed three 16 KiB write/read checksum rounds before, during and after a live `file_operations` route. The route counted two native entries in its routed round.
- New ramfs effects: 0. New ramfs arch headers: 0.
- Next: finish the generic MMU arch surface, compile `file-mmu.c`, then route a mounted ramfs file's read/write and compare checksum traces in KVM.
