# Integer result ABI: scoped core checks

| Rule / check | Functions newly admitted | Differential test |
|---|---|---|
| Existing integer-result storage and complete register-fragment recovery, including extracted callee declarations | Containing WK run pending. Four scoped original bodies now emit: `inode_set_ctime_current`, `inode_set_ctime_to_ts`, `fill_from_stack`, `bpf_get_inode`; all four reproduce their WK aggregate-return compilation failures with the frozen reader/ABI. No new admission measured here. | Previously published [integer-record control/CSV](INTEGER-RECORD-FRAGMENTS-20261010.md): 4,096 separate native/eBPF KVM pairs, zero differences across six words. Not rerun. |

The caller `bpf_get_inode` and separately compiled `inode_set_ctime_current`
now agree on the exact private sixteen-byte result layout and retain their
logical source types. The frozen reader omitted that ordinary callee's
description; changing only the ABI plugin cannot recover it. This checks
the already pushed rules, adds no compiler or memory contract, and executes
none of these Linux bodies.

WK `132432` remains the last completed run: 2,904 own-body admissions,
zero admission losses. Its corrected `155611` replay freezes the earlier
compiler and changes only `loop-counts.so`; it cannot measure these later V
rules. Pointer-provenance stays held after U's NULL-store/reload counterexample.

[Key CSV](INTEGER-ABI-CORE-20261010.csv). Raw:
`results/v-core-integer-abi-20261010.tar.gz`: eight scoped compiler command/log
sets, source units, emitted objects, paired-prototype checks and actual tool
binaries. Every archived file was checked against its manifest; archive size
and SHA-256 are in the CSV. Frozen tools are referenced from
`results/v-offset-next-20261010.tar.gz`; canonical IR/BTF/images remain in
place. LLVM 18.1.3 targets BPF v3. No full-image run or verifier change.
