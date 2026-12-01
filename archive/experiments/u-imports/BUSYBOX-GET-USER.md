# Exact x86 get-user lowering, 2026-10-03

The machine importer lowers the x86 `call __get_user_${4:c}` form to the
standard `bpf_probe_read_user` helper (ID 112) for constant sizes 1, 2,
4, or 8. It preserves the returned data and error, including zero data on
a failed read, and removes the paired `rsp` register operations only when
their uses match. The matching kernel's helper uses
`copy_from_user_nofault` and zeros the destination on failure. No verifier
rule or limit changed.

The complete 1,021-function matching-image run used Clang/LLVM 18.1.3 and
stock Linux 7.1.8 in two real four-vCPU KVM guests. Image SHA-256:
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
Both guests reached `F_GUEST_END` and QEMU exited 0. Inputs and compiler
source snapshots match the saved control except for the two machine
importer files. The generated form table changes only ID 268.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 148 | 21 |
| Get-user lowering | 149 | 21 |
| Change | +1 | 0 |

`count` is the sole changed row. It emits BPF, but libbpf cannot resolve
`init_top_pgt` from guest BTF; the object also retains three other native
data imports from its copied `init_task` initializer. The new helper path
therefore has not reached verifier admission. No previously compiled or
admitted function was lost. The pipe-write slice remains 3/16 compiled
and 1/16 admitted on this saved pass stack. These are standalone
synthetic-entry loads, not composed BusyBox-path execution. Arena compat
isolation is not verification.

Raw coverage, source snapshots, BPF objects, and guest logs:
`results/u-busybox-getuser-20261003/full/`; saved control:
`results/u-busybox-cmpxchg64-20261003/final/`. A separate newer P-workstream
pass stack reached 158 compiled and 22 admitted; it is not this causal
control.
