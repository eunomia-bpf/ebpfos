# `brd_submit_bio` boundary (pinned Linux 7.1.8)

The native `brd` module registers `brd_fops.submit_bio`. Its init, gendisk,
major registration, and debugfs work stay native. The component entry must
preserve the `submit_bio` read/write result and the original disk contents.
The generic `block_device_operations` route can quiesce and dispatch by
handle; only a native-to-native switch has passed the KVM workload so far.

`llvm-extract-19 --func=brd_submit_bio --recursive` on unchanged, arch-port
compiled `brd.c` yields two explicit definitions (`brd_submit_bio`,
`brd_do_discard`) plus the inlined page-release helper `put_page`. The
read/write segment body, page lookup, and page insertion were inlined into
`brd_submit_bio` by `-O2`. Raw IR and undefined symbols are in
`results/m1-20261001/brd-clang19-ir/`.

| Boundary | Current IR | Required lowering |
|---|---|---|
| Bio metadata and segments | direct `bio`, `bio_vec`, `page` loads | scoped bio peek/read/write effects, already implemented and verifier loaded |
| Backing bytes | direct `xas_load`, `__xa_cmpxchg`, page allocation/refcount/kmap | kernel-owned sparse pages behind a typed per-disk handle, with state migration at cutover and rollback |
| Private state | native `disk->private_data` points to `brd_device` | proven native anchor to arena offset; do not cast a native pointer into arena |
| Discard | `brd_do_discard` and `__xa_erase` | retain native dispatch for this operation or add a typed effect with preserved discard semantics |
| Completion | direct `bio_endio` | route completes exactly once after successful provider return |

The extracted closure still imports `__alloc_pages_noprof`, `__bpf_trap`,
`__folio_put`, `__xa_cmpxchg`, `__xa_erase`, `_raw_spin_lock`, `bio_endio`,
`bpf_ebpfos_effect_unlock`, `ebpfos_arch_cpu_id`, `ebpfos_page_to_pfn`,
`ebpfos_phys_to_virt`, `rd_size`, and `xas_load`. These are measured compiler
outputs, not an L1 interface. The componentizer must replace foreign pointer
uses and imports before this can be an admitted provider. Replacing the
whole body with a handwritten RAM disk would not test automatic
componentization. Arena compat would provide isolation, not verification.

The 4-vCPU KVM arena-root probe found an integration limit in the concurrent
L1 worktree. An arena-only program loads with the component flag, while an
arena plus ordinary `.data` map fails the one-state-map rule
(`results/m1-effect-20261001T100543Z/`). A `.addr_space.1` root needs the
pinned libbpf, which maps and initializes the arena before load; L1 rejects
its exclusive lease with `-EBUSY` (`results/m1-effect-20261001T100856Z/`).
Unmapping before load still yielded `-EBUSY`
(`results/m1-effect-20261001T101224Z/`); the source shows the arena VMA
close path does not drop the writable-map count. A fixed-address root avoids
libbpf's global initializer and executes twice in an ordinary BPF program
(`results/m1-effect-20261001T101725Z/`), but does not supply source-derived
`brd_device` migration or a component-dispatched workload.
