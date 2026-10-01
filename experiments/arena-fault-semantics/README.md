# Faulting accesses to an unpopulated component arena page

This isolated four-vCPU KVM probe tests the arena fault semantics that a
generated stateful compat component would inherit. It changes no kernel or
product code and never maps the component arena into userspace.

Run:

```sh
sh experiments/arena-fault-semantics/run-kvm.sh .build/kernel-x86_64 results/arena-fault-<run>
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
