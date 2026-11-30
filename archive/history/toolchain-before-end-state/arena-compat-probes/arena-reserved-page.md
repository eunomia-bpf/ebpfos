# A reserved arena page is not a trapping guard page

This isolated four-vCPU KVM experiment distinguishes arena address
reservation from memory fault detection. It changes no kernel or product
code. One component program owns a two-page arena: the second page is
reserved with `bpf_arena_reserve_pages`, while the first remains allocatable.

Run:

```sh
sh archive/experiments/arena-reserved-page/run-kvm.sh .build/kernel-x86_64 results/arena-reserve-<run>
```

The raw run is `results/arena-reserved-page-20261001/` (untracked), with the
full guest console, BPF object, tool identity, and hashes of the exact boot
image and its extracted vmlinux/BTF. The guest image was
`7.1.8-00187-g793fe1a8db79-dirty`; Clang was Ubuntu 18.1.3.

The guest reported `reserve=0 guard_read=0 guard_write_then_read=0
alloc_guard=0 alloc_first=41`. In order, reservation succeeded, a read from
the reserved page returned zero, a store of 77 followed by a volatile read
returned zero, explicit allocation of the reserved page failed, and the
neighboring first page allocated and returned its stored value 41. The BPF
object contains the guard-page store and load.

This demonstrates the tested reservation's allocation exclusion, while
showing that it does not produce a trapping guard page for memory accesses.
It is one two-page case, not a proof of every fault path. Generated compat
components cannot rely on reservation alone to catch out-of-bounds accesses;
arena compat provides isolation, not verification.
