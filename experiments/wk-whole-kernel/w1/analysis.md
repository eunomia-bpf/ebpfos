# W1: privileged trusted loading

The upstream kernel loader now accepts `BPF_F_TRUSTED_KERNEL` only with
`CAP_SYS_ADMIN` and component mode. Delegated BPF tokens and offload are
refused. Compiler-supplied stack depths prepare the ordinary JIT; they are
trusted inputs, not proved bounds. The verifier retains instruction, BTF,
call, relocation and backend preparation. It skips register, pointer,
lifetime and termination proofs and proof-dependent optimizations.

`bpf_prog_info.tier` and bpftool distinguish verified, trusted and native
programs. Trusted subprograms retain their tier; `verified_insns` stays zero.
The libbpf load options carry the frame-size vector.

The final KVM test loads one verified program, four trusted programs and one
source-built native module program. It executes constant, loop, subprogram
and map/helper cases, observes an ordinary-verifier refusal, and checks
privilege and frame-metadata refusals. Both program info and static bpftool
report all three tiers. The fixture does not establish whole-kernel
execution, in-place replacement or safety of trusted code.

`make test` passes: 1,553 host tests passed, five skipped, 43 guest tests
deselected; compiler lit passed 345 cases with 201 unsupported. Earlier guest
failures remain in [runs.csv](runs.csv): static vmlinux BTF linkage, a missing
guest shell link, and optional program names in the inspection output. The
final run passes. Raw output: `results/wk-w1-20261028/`; commands and build
inputs are in [config.json](config.json).
