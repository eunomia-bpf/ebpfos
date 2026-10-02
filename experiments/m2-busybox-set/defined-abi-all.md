# Defined-function ABI packing: all original ABI failures (2026-10-02)

This paired run selected every one of the original global census's 399
`bpf_call_abi` first-failure rows: 396 vmlinux functions and three efivarfs
module functions. Both arms used pass revision `d126c8ef`, saved matching-image
Clang/LLVM 18.1.3 linked IR, identical bound-import pairs and round-7
operation table, normalized BTF line records, and the same Linux 7.1.8
image (SHA-256
`e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`).
Only `--pack-defined-abi` differed. Each control function reproduced an ABI
codegen failure and emitted no BPF object. The packed objects were loaded on
the image's stock verifier in three real four-vCPU KVM guest batches; every
batch reached `F_GUEST_END`.

| Link unit | Functions | Control BPF | Packed BPF | Packed admitted |
| --- | ---: | ---: | ---: | ---: |
| vmlinux | 396 | 0 | 209 | 136 |
| efivarfs | 3 | 0 | 0 | 0 |
| **Total** | **399** | **0** | **209** | **136** |

The packed arm's first outcomes account for every selected function:

| Outcome | Functions |
| --- | ---: |
| Stock verifier admission | 136 |
| Remaining `bpf_call_abi` codegen stop | 154 |
| Unsupported memory built-in | 26 |
| Other compiler stop (`llvm_error`, `codegen_failed`, `backend_select`) | 10 |
| Verifier scalar invalid access | 39 |
| Missing external BTF | 20 |
| Verifier indirect `callx` opcode | 13 |
| Other verifier rejection | 1 |

Of the 330 vmlinux rows whose first compiler error named the selected
function's stack arguments, 183 emitted BPF and 134 were admitted. The
three efivarfs rows advanced to unsupported memory built-ins. These
results show the ABI pass clears a real compiler barrier while exposing
later independent boundaries. They do not measure how packing affects the
other 50,186 functions, so the published whole-kernel baseline remains
10,334 BPF objects and 3,181 admissions.

The 399-row comparison is
`results/m2-defined-abi-20261002/all-abi-paired.tsv`. Raw compiler logs,
objects and guest logs are in `all-control/`, `all-packed/`,
`module-control/` and `module-packed/` there. Arena compat isolation is not
verification. These synthetic-entry admissions are not live component
execution or takeover.
