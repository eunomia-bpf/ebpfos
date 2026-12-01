# m3-ramfs-pagecache-trace-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-ramfs-pagecache-trace-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 11,501,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/fs/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/fs/STATUS.md):

> - **KVM native baseline:** `results/m3-fs-native-20261001T102647Z/guest.log` (4 vCPU). A live mounted ramfs file kept its inode and passed three 16 KiB write/read checksum rounds before, during and after a `file_operations` route; the routed round made two native entries. This is a workload oracle, not component takeover.
> - Unchanged `fs/ramfs/inode.c` and `file-nommu.c` emit diagnostic BPF objects (`results/m3-20261001/fs-{inode,file}-object/`). Unchanged `mm/filemap.c` emits LLVM IR in the no-MMU scaffold (`results/m3-20261001/fs-filemap-source/`). Arena compat provides isolation, not verification; none of these objects was admitted or run.
> - The live x86 MMU version of `fs/ramfs/file-mmu.c` fails compilation in the arch port at `asm/pgtable.h` (`results/m3-20261001/fs-file/compile.log`). The ramfs file ops table assigns `generic_file_read_iter` and `generic_file_write_iter` from `mm/filemap.c`; ramfs has no local read/write method. The no-MMU IR diagnostic found 185 defined functions and 37 external imports in the generic read closure, and 81 functions and 26 imports in write (`results/m3-20261001/fs-filemap-source/closure-diagnostic.txt`). The existing generic route also has no `inode_operations` path.
> - **MMU x86-IR probe:** exact Clang Kbuild emits unchanged ramfs and filemap IR. Read/write closures have 12/9 same-unit functions and 71/33 unresolved symbols; BPF codegen stops at x86 asm / 32-bit cmpxchg. Raw: `results/m3-ramfs-mmu-20261002/`; see `x86-mmu-boundary.md`. No verifier load or KVM takeover.
> - **Incremental fs cost so far:** 0 new effects, 0 new arch headers, 0 new route methods. The page-cache ownership boundary, MMU arch port and inode route remain open; wrapping complete native generic-file callbacks as effects would leave read/write ownership in Linux and would not satisfy the takeover oracle.
> - **Next:** establish a component boundary for generic page-cache state and terminal effects, complete the MMU arch port, then generate file/inode routes and repeat the mounted checksum workload with a source-derived admitted provider, fault fallback and return to native.
> - **Live page-cache KVM trace:** the mounted checksum workload entered generic read/write paths three times, inserted four folios on the first write and made twelve iterator-to-folio copies. Traced and native-control runs passed on clean kernel `da9178954`; raw: `results/m3-ramfs-pagecache-trace-20261002/`; summary: `pagecache-trace-summary.md`. This is a native-path measurement, not takeover. Cost: 0 effects, 0 arch headers, 0 route methods, 0 source edits. Next: define shared folio/mapping ownership before compiling these callbacks as components.
> - **Mapping identity KVM trace:** all three writes and reads used one `address_space` mapping; first write inserted distinct folios at indices 0–3, later writes reused those indices (12 lookups, 4 inserts, 3 read batches). Raw: `results/m3-ramfs-mapping-20261002/`; summary: `mapping-identity-summary.md`. Native diagnostic only; 0 effects, arch headers, route methods or source edits. Next: represent mapping/folio state behind a generic handle with lifetime and locking semantics.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/fs/pagecache-trace-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/fs/pagecache-trace-summary.md):

> Raw guest logs and counts:
> `results/m3-ramfs-pagecache-trace-20261002/{kvm/,native-control/,counts.tsv}`.
> Incremental cost: zero effects, zero arch headers, zero route methods, zero
> ramfs source edits; only the optional generic trace harness was added. No
> arena or BPF provider ran in this experiment.

Recorded command/input/tool observations:

- `m3-ramfs-pagecache-trace-20261002/native-control/guest.log`: [    0.000000] Linux version 7.1.8-00226-gda9178954994 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #73 SMP PREEMPT_DYNAMIC Fri Oct  2 05:30:30 UTC 2026
- `m3-ramfs-pagecache-trace-20261002/native-control/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-ramfs-pagecache-trace-20261002/native-control/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `m3-ramfs-pagecache-trace-20261002/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00226-gda9178954994 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #73 SMP PREEMPT_DYNAMIC Fri Oct  2 05:30:30 UTC 2026
- `m3-ramfs-pagecache-trace-20261002/kvm/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-ramfs-pagecache-trace-20261002/kvm/command.txt`: build=/workspaces/repository/.build/kernel-x86_64

Observed results (source statements, including failed attempts):

- `m3-ramfs-pagecache-trace-20261002/native-control/qemu-exit-code.txt`: 1
- `m3-ramfs-pagecache-trace-20261002/native-control/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-ramfs-pagecache-trace-20261002/native-control/guest.log`: [    0.618918] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-ramfs-pagecache-trace-20261002/native-control/guest.log`: M3_RAMFS_NATIVE_PASS inode=1375 linux_entries=2
- `m3-ramfs-pagecache-trace-20261002/kvm/qemu-exit-code.txt`: 1
- `m3-ramfs-pagecache-trace-20261002/kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-ramfs-pagecache-trace-20261002/kvm/guest.log`: [    0.559911] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-ramfs-pagecache-trace-20261002/kvm/guest.log`: M3_RAMFS_NATIVE_PASS inode=1120 linux_entries=2
- `m3-ramfs-pagecache-trace-20261002/counts.tsv`: numeric.calls.count=6

The extract contains 41 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,114 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-ramfs-pagecache-trace-20261002.tar.gz.key-001.csv](m3-ramfs-pagecache-trace-20261002.tar.gz.key-001.csv).
