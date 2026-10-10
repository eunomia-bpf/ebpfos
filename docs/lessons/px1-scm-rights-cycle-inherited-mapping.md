# Parent prefault and unmap do not retire an inherited mapping's methods

The [native KVM prototype](../../experiments/proto/scm-rights-cycle-inherited-mapping/README.md)
forks after closing every source reader and Unix socket descriptor. Its
child closes inherited control and writer descriptors, retaining the reader
only through the inherited mapping. Socket-cycle collection releases the
unmapped peer. Parent unmap removes one of two VMA holders, but leaves the
reader present and the child able to invoke its original fault and close
methods. All 32 cases pass; final child unmap permits reader release with
zero mapping holders and all 64 allocations are eventually freed.

The trap is treating a prefaulted parent mapping as eliminating future code
entry. Every child first access still adds one original fault, including all
16 cases where the parent had already accessed the page. Linux's
[`dup_mmap`](../../kernel/mm/mmap.c) duplicates VMA operations and a file
reference. [`vma_needs_copy`](../../kernel/mm/memory.c) can skip page-table
copies for this shared read-only file mapping because it has neither an
`anon_vma` nor `VM_COPY_ON_FORK`. Mapping ownership is inherited while a
later fault reconstructs the child's translation. These are distinct facts.

An effect ledger must follow inherited mappings and their retained files
across tasks. Removing a creating task's mapping or collecting queued
references does not remove a child's future method entries. Parent unmap
takes 11.230–20.780 µs here; the untouched child keeps the original reader
for another 30.137–33.982 ms before access. Child first access and layout
validation take 9.410–17.700 µs. After a shared-page update all 1,024 payload
bytes match; child unmap takes 26.690–141.360 µs.

The [analysis](../../experiments/proto/scm-rights-cycle-inherited-mapping/analysis.md)
and [32-row CSV](../../experiments/proto/scm-rights-cycle-inherited-mapping/measurements.csv)
cite retained compressed raw under
`results/px1-scm-rights-cycle-inherited-mapping-20261010a/`. These instrumented
elapsed times are observations, not guaranteed bounds. Parent control and
writers independently pin native module code. This is a native file/VMA
lifetime diagnostic, with no eBPF replacement or frame-quiescence proof;
it tests neither general fork mapping behavior nor migration safety.
