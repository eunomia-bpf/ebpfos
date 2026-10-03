# Bounded array slots in diagnostic pointer graphs

The entry-root graph now enumerates a small fixed array's possible 8-byte
slots when a source GEP uses one nonconstant index. It accepts exact finite
select/PHI values or a bounded ScalarEvolution range, checks every index
against the array type, and binds child pointers at those slots. Unknown,
out-of-range, oversized, or more complex expressions keep the prior shallow
input. The source function's GEP, branches, loads, and stores remain intact;
the stock verifier checks them. This builds a diagnostic synthetic input, not
a proof of native pointer ownership or live component execution.

The full paired matching-image run selected 993 BusyBox-executed functions.
Control emitted **220 BPF objects and admitted 68**; candidate emitted **220
and admitted 69: +0 compiled / +1 verified**, with no losses. The new admission
is `rcu_segcblist_advance`, which had failed on a scalar pointer loaded from
its segmented-list field. `rcu_segcblist_accelerate` still fails. The earlier
saved complete-roots table counted 222 compiled; two of those objects
(`uprobe_munmap`, `get_fs_type`) fail backend selection in both arms of this
fresh paired run and were not admissions in the saved table. The paired
220-based result is the measured delta; 222 is not claimed for this candidate.

Raw coverage, delta, and compressed guest logs:
`results/r-bounded-array-20261003/`. All six real four-vCPU KVM guests reached
`F_GUEST_END`, exited 0, and used the same bzImage SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The verifier is stock Linux 7.1.8; compilation used Clang/LLVM 18.1.3.
The admitted case reports `PROGRAM f_probe_entry PASS` and `LOAD_RESULT 0`.
Host graph tests verify the source body remains intact and an out-of-bounds
array index falls back. Arena compat isolation is not verification.
