# BusyBox target inlining with ready KOperations, 2026-10-03

The M2 set runner now enables the committed generic diagnostic target-inlining
rule and the pointer-root options used in the prior M2 full run. LLVM inlines
the selected source body into its checked diagnostic entry after ABI lowering;
the body and its memory operations remain visible to the stock verifier.

The paired 993-function comparison uses the matching image with SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
Clang/LLVM 18.1.3, Linux 7.1.8, compiler and root revision `90eb351a`, and
the same machine table and F/P/U/ABI/machine/root/prune source snapshots.
The runner input manifests differ only in `entry_inline_target` and an unused
`optimize_entry` default recorded by the current run driver. The earlier
run's raw coverage is `results/m2-bit64-carry-20261003/full/`; the new raw
coverage, objects, failure logs, and three four-vCPU KVM guest logs are in
`results/m2-inline-ready-20261003/full/`. All 249 load cases completed, all
three guests printed `F_GUEST_END`, and the driver exited successfully.

| Matching set | BPF objects | Stock-verifier admissions |
| --- | ---: | ---: |
| Ready KOperations, no target inlining | 237/993 | 75/993 |
| Ready KOperations, target inlining | 249/993 | 76/993 |
| Paired change | **+12** | **+1** |

There were no lost compiled objects or admissions. Inlining clears 12
`unmapped_inline_asm` codegen failures; eight then reach an unsupported
indirect-call opcode and four reach unresolved external BTF, so none of those
12 is admitted. `rcu_segcblist_extract_done_cbs` is the one new admission:
inlining removes its cross-frame pointer-type rejection. The 714 unchanged
unmapped x86 preflight stops remain the largest overall class.

These are synthetic-entry load admissions for BusyBox-executed source
functions, not composed BusyBox execution or live takeover. `D_L` is
unchanged. Arena compat provides isolation, not verification. Generated
assembly, guest initramfs copies, and guest filesystem copies were removed
after retaining raw logs and objects to conserve shared disk.
