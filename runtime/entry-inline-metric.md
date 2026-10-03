# Entry target inlining, 2026-10-03

`--entry-inline-target` marks the selected source function for LLVM's ordinary
`always-inline` pass after ABI lowering. Its instructions remain visible to the
stock BPF verifier. Keeping the diagnostic caller's pointer graph and the
callee's memory operations in one BPF stack frame removes the cross-frame
pointer-spill rejection; it does not change the native function or verifier.

Paired full set: 993 BusyBox-executed functions, same IR and matching kernel
image, root source `bee87a2b`, context pass `0c03b248`, LLVM 18.1.3, Linux
7.1.8. Control compiled **221** and admitted **75**; inline candidate compiled
**231** and admitted **76**. The deltas are **+10 compiled, +1 admitted**, with
no losses in either set. The new admission is
`rcu_segcblist_extract_done_cbs`; the other ten new BPF objects still fail
admission. The matching image SHA-256 is
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.

Six real KVM guest batches used four vCPUs and 3 GiB each. Every guest log has
`F_GUEST_END`; the compiler and verifier failures remain in the raw logs at
`results/r-entry-inline-20261003/merged/` (coverage, compressed guest output,
and exact source/plugin hashes in `manifest.json`). This result measures
standalone admission of the exact set, not composed BusyBox execution.
