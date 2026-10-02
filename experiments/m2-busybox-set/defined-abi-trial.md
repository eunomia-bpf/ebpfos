# Defined-function ABI packing trial (2026-10-02)

The opt-in `ebpfos-pack-defined-abi` LLVM pass preserves a defined function's
body and direct-call graph while replacing a six-or-more-argument direct-call
signature with a pointer to a caller-owned argument frame. It skips functions
whose address escapes and ABI-special parameters. The whole-kernel driver
enables it only with `--pack-defined-abi`, before the existing arena ABI pass.

A host fixture verified the IR, emitted BPF, and found one argument in the
transformed function's BTF `FUNC_PROTO`. The transformed x86 fixture returned
the expected value 21; an address-taken six-argument control retained its
signature. Raw fixtures are under `results/m2-defined-abi-20261002/`.

Five functions with original `bpf_call_abi` failures were selected from the
saved matching-image vmlinux LTO IR. Both arms used the same Clang/LLVM 18.1.3,
image (SHA-256
`e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`),
bound imports, round-7 table, and byte-identical F/P/U/arena pass sources.
Concurrent unrelated commits changed the recorded parent revisions between
arms; `pass-comparison.txt` records the source hashes. The control compiled
0/5 BPF objects. The packed arm produced two objects and loaded both on the
image's stock Linux 7.1.8 verifier in a real four-vCPU KVM guest:

| Function | Control | Packed arm |
| --- | --- | --- |
| `__probestub_vector_update` | ABI codegen failure | BPF emitted; verifier admitted |
| `__probestub_vector_clear` | ABI codegen failure | BPF emitted; verifier admitted |
| `boot_params_data_read` | ABI codegen failure | Reached unsupported `memcpy` codegen error |
| `__traceiter_vector_update` | ABI codegen failure | ABI codegen failure |
| `__traceiter_vector_clear` | ABI codegen failure | ABI codegen failure |

The packed guest reached `F_GUEST_END` after both `PROGRAM f_probe_entry PASS`
records. Raw compiler tables, objects and guest log:
`results/m2-defined-abi-20261002/{control,packed}/`. This is a selected
five-function trial; the published 50,585-function baseline remains
10,334 BPF objects and 3,181 verifier admissions. A full pass delta has not
been measured. Arena compat isolation is not verification, and synthetic
entry load admission is not live component execution.
