# Recent lesson entries

- [Signed counts reached a host allocation warning](signed-allocation-counts.md) — The existing checked-array allocator repairs the GCC exporter build while preserving native-symbol index semantics.

- [Kernel LLVM passes in the vDSO](kernel-plugins-in-vdso.md) — Filter kernel pass plugins from userspace vDSO compilation; inherited entry instrumentation caused dynamic relocations.

- [Kernel BTF resolution caches](kernel-btf-resolution-caches.md) — Qualified native members need modifier and size resolution that does not require user-BTF caches.

- [Lean indexed state projections](lean-indexed-state-projections.md) and [natural aliases](lean-natural-aliases.md) — Formal: lift indexed steps over plain states and prove address arithmetic over plain Nat helpers.
- [Split BTF shared a borrowed string](btf-shared-base-string-copy.md) — A cold libbpf copy must retain a base name before building its destination string index.
- [Extern DATASEC preparation lacked an integer](ksym-datasec-bookkeeping-int.md) — Direct entries need not have a source 32-bit type; libbpf must supply its bookkeeping type while preserving extern roles.

- [Private map ownership and userspace mappings](component-map-mmap-ownership.md) — libbpf's implicit writable mapping blocked the first component program from owning its workspace.

- [Lazy mm borrowers during kernel-half publication](lazy-mm-kernel-half-publication.md) — A single mm user can still have kernel threads borrowing its kernel mappings.
