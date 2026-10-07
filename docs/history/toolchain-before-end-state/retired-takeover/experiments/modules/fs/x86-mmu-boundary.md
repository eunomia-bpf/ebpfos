# Ramfs MMU x86-IR boundary (2026-10-02)

This is a compile-stage measurement, not a verifier load or takeover. In a
normal Clang 18.1.3 x86 MMU Kbuild (`/tmp/ebpfos-m3-balloon-x86_64`), the
existing x86 front end emitted IR for unchanged `fs/ramfs/file-mmu.c` and
`mm/filemap.c`. The live ramfs `file_operations` table points to
`generic_file_read_iter` and `generic_file_write_iter` in `mm/filemap.c`;
ramfs has no local read/write implementation. This reaches the MMU source
that the separate `ebpf` arch port stopped before `asm/pgtable.h`.

| Entry | Defined functions in same-unit closure | Unresolved `llvm-nm` symbols | x86 lowering | First BPF codegen failure |
| --- | ---: | ---: | --- | --- |
| `generic_file_read_iter` | 12 | 71 | 37 sites changed, 20 unmapped | x86 inline-asm constraints and operands |
| `generic_file_write_iter` | 9 | 33 | 6 sites changed, 0 unmapped | unsupported 32-bit atomic compare-exchange in `find_get_entry` |

The unresolved-symbol counts include globals, trace/static-call names and
cross-unit C calls; they are not counts of admitted imports. Page-cache
xarray, folio allocation/refcount, writeback and iterator operations remain
across the boundary. Neither closure emitted a BPF ELF, reached the stock
verifier, or ran in KVM. No file/inode route or ownership transfer was made.
Raw source IR, closures, symbol lists and backend failures are under
`results/m3-ramfs-mmu-20261002/`.

The shared `.build/kernel-x86_64` uses GCC. The x86 front end previously
replaced that saved compiler with Clang, which gave misleading unsupported
GCC-flag errors. It now rejects non-Clang Kbuild commands explicitly instead
of changing compiler identity. The GCC rejection and Clang pass are in
`ramfs-{gcc,clang}-guard/`; the repeated Clang IR matches byte for byte.

Incremental cost: zero kernel effects, arch headers, driver-source edits or
verifier changes. The next executable step needs a shared page-cache state
boundary and terminal operations, plus a generated inode route, before the
mounted checksum oracle can count as component takeover.
