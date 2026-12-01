# Release arena preparation mappings before component load (2026-10-04)

Libbpf creates and maps every arena writable while preparing a BPF object.
That mapping remains open when it loads the program. The kernel's component
map lease correctly refuses exclusive ownership while a user mapping can
still write the arena, producing `map is exclusively owned by another BPF
program`. The loader now unmaps arenas after their initial data has been
copied and before it loads a component program. It does so only when every
autoloaded main program in the object has `BPF_F_EBPFOS_COMPONENT`; ordinary
programs keep libbpf's existing mapping behavior. Reused maps stay under
the kernel's lease check. No verifier or map ownership rule changed.

The full paired run uses the restored pinned 1,031-function cut at
`results/m2-selected-provider-tail-restored-20261004/`, whose selected
objects differ from the earlier 868-object U cut. Both variants load the
same **869 compiled objects** on the same matching-source four-vCPU KVM
image, with GCC 13.3-built static libbpf archives frozen before the run.
The control archive is built from committed libbpf source; the other adds
the arena-release helper. Both builds use the same tools UAPI header, now
synced with the component flag in the kernel UAPI. The
matching image SHA-256 is
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`.

| Restored pinned cut | BPF compiled | Stock admitted | First map lease barrier | Native permission | KOperation permission |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen control loader | 869 | 190 | 25 | 105 | 0 |
| Arena-release loader | **869** | **205** | **0** | **105** | **0** |

The loader change adds **0 compiled / 15 admitted** functions, with no
lost admissions. The 15 gains include `pcpu_alloc_noprof`, `vm_brk_flags`,
and six allocator functions. The other former lease cases reach later
stock-verifier or import barriers. A preceding 20-object focused KVM run
admitted 12 with the new loader versus zero with the old loader; the full
paired result is the claim above. Raw guest logs, both decision tables,
archive hashes, and build logs are under `results/u-map-lease-20261004/`.

An earlier full control used a shared libbpf archive that another workstream
rebuilt between guest batches; its 869/213 count is diagnostic and excluded
from the paired comparison. The prior U cut's 868/176 result remains a
separate object selection. The latest separate composed route remains 23
substituted / 20 exercised; composed execution and runtime `D_L` were not
rerun on the new admitted set. Synthetic-entry admission is not live
execution, and arena compatibility provides isolation rather than
verification.
