# BusyBox set: faulting scalar loads

The generic `EX_TYPE_DEFAULT` scalar-load rule lowers the four x86 `movb`,
`movw`, `movl`, and `movq` exception-table `callbr` forms to the stock
`bpf_probe_read_kernel` helper. The helper copies the same-width scalar into
caller stack storage; its nonzero result takes the original fault label. The
success path receives the copied value. The rule matches the complete asm,
constraints, signature, side-effect bit, and `callbr` kind. Other exception
table forms remain unmapped. The stock verifier sees the emitted helper call
and both branches.

The latest complete matching-image set before this rule is
`results/s-busybox-pointer-graph-20261003/candidate-shared/coverage.tsv`:
**221/993 compiled, 63/993 admitted**, counted directly from its candidate
`coverage.tsv`. Its prose report says 64 admissions, but the raw candidate
table has one gain and one loss relative to its control. On that set's same
LLVM IR, image, maps, plugins, and source-derived pointer graph, the rule
releases exactly five selected roots from x86 preflight. The paired replay
compiled all five:

| Root | Control BPF | Rule BPF | Rule stock verifier |
| --- | --- | --- | --- |
| `copy_from_kernel_nofault` | fail | pass | pass |
| `prepend_name`, `prepend`, `d_path`, `prepend_path` | fail | fail | not run |

The other four stop at existing BPF backend or `memcpy` lowering failures.
No previously emitted root contains one of the four unmapped forms. Thus the
exhaustive affected-root replay moves the matching set **221→222 compiled**
and **63→64 stock admissions**, with no lost root from this rule. This is a
derived set count from the complete baseline plus the paired five-root
replay, rather than a second 993-root build. The pipe-write slice remains open.

Raw evidence is under `results/p-nofault-20261003/pilot/`:
`affected-roots.tsv`, both `coverage.tsv` files, `candidate-table.tsv`,
`merged-counts.json` (from `merge_pilot_coverage.py`), compiler logs, ELF
objects, and the candidate guest's `guest.log`, `kernel-image.sha256`, and
`qemu-exit-code.txt`. The guest used KVM, four
CPUs, and Linux 7.1.8 with its stock verifier; it recorded `PROGRAM
f_probe_entry PASS`, `F_GUEST_END`, and QEMU exit 0. Image SHA-256 is
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Compilation used Clang/LLVM 18.1.3. The BPF program was loaded through a
synthetic syscall entry; BusyBox did not execute this compiled replacement.
Arena compatibility provides isolation, not verification; admission here is
the stock verifier's result.
