# Faulting accesses to an unpopulated component arena page

This isolated four-vCPU KVM probe tests the arena fault semantics that a
generated stateful compat component would inherit. It changes no kernel or
product code and never maps the component arena into userspace.

Run:

```sh
sh archive/experiments/arena-fault-semantics/run-kvm.sh .build/kernel-x86_64 results/arena-fault-<run>
```

The script copies the boot image and extracts its vmlinux/BTF before finding
the `bpf_arena_alloc_pages` ID, so the ID belongs to the kernel actually
booted. The raw run is `results/arena-fault-semantics-final-20261001/` (untracked).
`identity.txt` records image, extracted vmlinux, BPF object and runner hashes;
`console.log` is the full guest output. The guest image identified by `file`
was `7.1.8-00182-g7211977ebc0a-dirty`.

One component program uses one arena map and invokes four methods in order:

| Step | Operation | Guest return |
|---|---|---:|
| 1 | Read the unpopulated page | 0 |
| 2 | Store 37 into that page, then read it | 0 |
| 3 | Allocate that exact page, then read it | 0 |
| 4 | Store 41 after allocation, then read it | 41 |

The BPF object contains a real 64-bit store and load for the second step;
`volatile` prevents the compiler from replacing the read with the written
constant. This run shows that an unpopulated read returns zero and the prior
store did not persist. It is a single-page, serial probe; it does not prove
all fault cases or Linux object correctness. A compat component needs its
required pages populated before use and semantic differential checks for
missing or stale state. Arena compat provides isolation, not verification.

## Free-pointer representation

The same probe now compares two arguments to `bpf_arena_free_pages` on the
same copied KVM image. Run the third argument as `offset` or `casted`:

```sh
sh archive/experiments/arena-fault-semantics/run-kvm.sh .build/kernel-x86_64 results/arena-free-offset-<run> offset
sh archive/experiments/arena-fault-semantics/run-kvm.sh .build/kernel-x86_64 results/arena-free-casted-<run> casted
```

In `results/arena-fault-free-offset-final2-20261001/`, passing the original
arena address to the free kfunc removed the page immediately: the old address
read 0, a store to it did not persist, and allocating that address again
succeeded. In `results/arena-fault-free-casted-final2-20261001/`, passing a
pointer after the address-space cast returned from the kfunc call without
releasing the intended page in the tested run: immediate and one-second-later
reads still saw the old data, and allocation at that address failed. Both
runs used identical `bzImage` and extracted-vmlinux hashes; raw results and
the BPF objects are retained separately.

The kernel's `arena_free_pages` masks the pointer argument to its low 32 bits
before computing the arena page. The observed difference is consistent with
the cast changing the address representation. The experiment does not prove
that every converted pointer fails or establish a universal release-latency
bound. Automatic lowering must preserve the kfunc's expected arena address
representation across allocation, dereference, and free; a successful void
free call alone is not evidence that memory was released.

## Freeing the allocator's raw return

The offset-mode probe also exercises the pointer returned directly by
`bpf_arena_alloc_pages`. After clearing the prior page, it allocates at the
same address, passes that **uncast** return value to
`bpf_arena_free_pages`, and allocates once more. In the four-vCPU KVM run
`results/arena-fault-free-raw-return-final-20261001/`, the guest reported
`ARENA_RAW_RETURN_RESULT value=0`: both allocations succeeded around the
free. Disassembly shows the kfunc's returned `r0` moved directly into the
free argument register, without an address-space cast. This gives a working
single-page lifecycle pattern for the tested carrier. It does not establish
general memory safety or a complete object-lifetime translation.
