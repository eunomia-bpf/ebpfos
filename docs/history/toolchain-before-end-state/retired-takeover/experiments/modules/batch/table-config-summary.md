# Enabled ops-table guards in package builds (2026-10-02)

The generated package builder now passes enabled table-reference Kconfig
guards to its BPF arch frontend. The batch derives these from unchanged C
preprocessor guards and the shared build's `.config`. In this 19-row input,
only `mem_fops` (`CONFIG_DEVMEM`) and `port_fops` (`CONFIG_DEVPORT`) are
affected.

`mem_fops` now contains the unchanged `memory_lseek`, `read_mem` and
`write_mem` definitions, rather than reporting them as external or absent.
Its three method probes stop on real unresolved imports, including inode
locking and user/kernel copy operations. `port_fops` reaches the expected
arch frontend errors at `__put_user`, `inb`, `__get_user` and `outb`.
Raw compiler and per-method output: `results/m3-table-config-20261002/`.

These are host compiler diagnostics. No package was admitted or run, and the
package-only count stays 8/19. Live counts remain 6/19 source-derived and
5/19 generated-only. Incremental cost: zero effects, zero arch headers,
zero driver implementation lines.
