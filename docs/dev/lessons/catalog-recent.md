- [The export manifest labels every admitted body trusted](export-manifest-labels-every-body-trusted.md) — Measurement: a row built from the exporter's manifest publishes `verified` blank (35,362 of 35,362 entries `trusted`), the census of the same image is its verdict record, and the manifest belongs as `--verdict-fallback` or the census's lost definitions become `native`.

# Recent lesson entries

- [A task marker is not a controller exit record](task-marker-is-not-controller-exit.md) — A controller can exit before writing task metrics; its outer shell records process completion separately, without inventing task data.
- [A missing kernel token starts a 1–1.4 GB download](kernel-object-read-fetches-1gb.md) — Infrastructure: the `kernel` submodule is a `blob:none` partial clone, so `cat-file`/`show`/`log -p` on an object it lacks lazy-fetches and an interrupted fetch leaves a temporary pack; set `GIT_NO_LAZY_FETCH=1` and read upstream content from the retained patch files.

- [Two cgroup sides need two processes](two-cgroup-sides-need-two-processes.md) — `$$` is the parent shell's pid, so two sides written the obvious way land in one cgroup and the change looks inert.

- [Signed counts reached a host allocation warning](../../../archive/lessons/signed-allocation-counts.md) — The existing checked-array allocator repairs the GCC exporter build while preserving native-symbol index semantics.

- [Kernel LLVM passes in the vDSO](../../../archive/lessons/kernel-plugins-in-vdso.md) — Filter kernel pass plugins from userspace vDSO compilation; inherited entry instrumentation caused dynamic relocations.

- [Kernel BTF resolution caches](../../../archive/lessons/kernel-btf-resolution-caches.md) — Qualified native members need modifier and size resolution that does not require user-BTF caches.

- [Lean indexed state projections](../../../archive/lessons/lean-indexed-state-projections.md) and [natural aliases](../../../archive/lessons/lean-natural-aliases.md) — Formal: lift indexed steps over plain states and prove address arithmetic over plain Nat helpers.
- [Split BTF shared a borrowed string](../../../archive/lessons/btf-shared-base-string-copy.md) — A cold libbpf copy must retain a base name before building its destination string index.
- [Extern DATASEC preparation lacked an integer](../../../archive/lessons/ksym-datasec-bookkeeping-int.md) — Direct entries need not have a source 32-bit type; libbpf must supply its bookkeeping type while preserving extern roles.

- [Private map ownership and userspace mappings](../../../archive/lessons/component-map-mmap-ownership.md) — libbpf's implicit writable mapping blocked the first component program from owning its workspace.

- [Lazy mm borrowers during kernel-half publication](../../../archive/lessons/lazy-mm-kernel-half-publication.md) — A single mm user can still have kernel threads borrowing its kernel mappings.
- [Removing the last rule still needs a mapping resolver](../../../archive/lessons/view-removal-needs-cold-entry.md) — Restoring the syscall table alone bypassed L9's mapping rollback.
