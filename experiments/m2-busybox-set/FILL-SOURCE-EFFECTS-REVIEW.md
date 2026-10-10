# Original fill closure and callback dependency join — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**87/21,462 configured-image source functions have a recorded closure admission
in checked private caller contexts (0.4054%).** The new source root is
`memset_orig`; callback graph corrections add no admission. Forty-eight
selections contain77,888 separate native/BPF paired cases with zero
differences. Complete subsystem admission, concurrent migration-and-back and
two-view KVM tests remain **0/0/0**.

Producer commits0e7eaec0 and2f2fca54 record the original matching configured
assembly, not a replacement function. The saved source census attributes the
172-byte,48-instruction `memset_orig` to
`kernel/arch/x86/lib/memset_64.S`; matching object bytes and the complete
original instruction body are retained. The function has no external native
implementation in the measured closure. Its pointer signature comes from
the private C caller, not an established arbitrary kernel entry context.

The replay freezes committed C++ LLVM MC, pointer-state and optimization
passes, plus the committed C driver. A Clang virtual-file overlay supplies
that driver at its original path without overwriting another lane's edits.
Lifted and final bitcode are byte-identical. Initial object replay differed
because LLVM BTF line emission reads the source file again, observing the
edited shared driver. Running the same standard `llc-18` executable with the
frozen source in an isolated file tree reproduces the **entire original ELF
object byte-for-byte**, including BTF. This changes only the files visible
to the compiler; no compiler/verifier semantics or bytecode is altered.
The initial discrepancy and the unsuccessful cross-filesystem hard-link
setup are recorded. The shared checkout is untouched by the replay.

| Artifact | SHA-256 |
| --- | --- |
| Lifted bitcode | `5fdc358932f014dd868a5db2ac7729bea4258d8f0e40818964ffba9e44d86858` |
| Final bitcode | `5fd05b88428814cf08d7d6957c86b4ebecb47823f854b909bb183e00c91ae0a2` |
| Exact BPF object | `c8b2170930be226100f4187f74008f11112e936dad6d0c35892eeebfdbf88b3a` |

A fresh KVM run on the saved canonical image uses four vCPUs. The stock
verifier records `write_closure_driver` and `memset_orig` in the same admitted
program:4,184 analyzed instructions, unchanged1,000,000 instruction limit,
maximum states per instruction4, total/peak states118/51.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-fill-source-effects-round-20261007.tar.gz](../../results/m2-fill-source-effects-round-20261007.tar.gz).

[Full technical record and rounds](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#fill-source-effects-review).
