# Executed typed PTE field store

Question: can compiled code actually execute an admitted full-width write to
a real Linux page-table field under the approved typed-store rule?

Setup: a C++ BPF function attaches at `ptep_clear_flush`. Its argument 2
supplies the real leaf-PTE type. For one process's private 64-page mapping,
the function reads the volatile 64-bit field, writes the same bits and reads
it again. Linux's copy-on-write path holds the page-table lock at this entry.
Both parent and child retain their pages until their contents are checked.
Four CPUs each run four fork/write cases. A separate native Linux KVM guest
runs the same workload without the BPF attachment. The existing landed-rule
image is read in place; no kernel or product change is made.

Result: **1,024 compiled stores**, with zero observed field changes, unexpected
PTE flags or parent/child content errors. The separate native guest checks
the same 1,024 pages successfully. The program admits at 40 BPF instructions,
255 JIT bytes and 63 processed verifier instructions with the unchanged
1,000,000 limit. Exact loaded instructions and JIT bytes retain the store.

What it teaches: field bounds and source write authority can support an
executed PTE store at this real entry. Preserving existing bits does not
establish valid new mappings, physical-page lifetime, a typed invalidation
address, remote TLB completion or a compiled MM component. Native Linux
performs copy-on-write, replacement and flushing in this diagnostic carrier;
the attached program performs only the measured preserving store.

[Analysis](analysis.md), [cases](cases.csv), [attempts](attempts.csv),
[summary](summary.csv), [guest identities](guests.csv).
Raw: `results/proto-pte-preserve-jit-20261011-{01..09}/`, compressed and retained.
Attempts 01–03 fail to build; 04–08 retain preparation failures. Attempt 09
contains both final KVM guests. This extends the
[earlier load-only PTE question](../page-table-typed-update/README.md).

Reproduce with the existing image and libbpf named in `run.py`:

```sh
python3 experiments/proto/archive/native-abi/pte-preserve-jit/run.py --out results/<fresh-run>
```

The extractor for the published nine attempts is:

```sh
python3 experiments/proto/archive/native-abi/pte-preserve-jit/extract.py --raw results/proto-pte-preserve-jit-20261011-09
```
