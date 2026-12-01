# A fixed-record argument did not establish initialized input bytes

The October 12 [IDTR family report/CSV](../../experiments/p-asm-files/idtr-20261012.md)
retains a load-only LIDT control admitted with an uninitialized ten-byte stack
operand. It was never executed. Raw:
`results/p-idtr-20261012/before-initialization-proof/uninitialized-control/`.
The tested `check_mem_reg` converts a fixed stack extent to a negative size;
the opaque struct-pointer contract therefore does not establish initialized
input fields. `const` and an exact packed BTF layout are insufficient.

The generic record-read recipe now expands ordinary BPF reads of every byte
before its typed call. Their temporary R0 values are discarded by the
call; the JIT still emits the single architectural transfer. These are normal
read checks, not a stronger initialization contract. The privileged control
still admits uninitialized input after eleven proof instructions
(`family/admission-idtr-uninitialized-verifier.log`):
`bpf_allow_uninit_stack` permits it with CAP_PERFMON. No such input was executed.
Do not claim initialization from an ordinary privileged load. The same
family includes fully initialized stack round-trips and uninitialized/partial
load-only controls. This contract concerns operand storage; it does not close
Linux's IDT construction or exception-entry obligations.

An uninitialized SIDT stack output followed by LIDT also rejects, at a poisoned
stack slot (`fixed-struct-output-not-initialized/bpf-verifier.log`). On this
kernel the general memory-argument path does not consume `__uninit`; its
liveness write declaration does not initialize the abstract stack contents.
Keep that source case conservative. The accepted stack differential explicitly
initializes its local storage before the architectural store; no verifier rule
is changed to admit the uninitialized-output case.

The first three-instruction expansion still registered a one-instruction
allocation bound and rejected before verification; retained evidence is
`undersized-proof-registration/bpf-verifier.log`. Registration now consumes
the generated proof length, preserving one for existing recipes. The bound
must describe the memory allocated before instantiation, not merely the
length checked afterward. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns verifier safety and
execution reporting; this lesson adds no separate gate.

Reading the packed base field with a BPF eight-byte load rejected initialized
stack storage as `misaligned stack access off -16+2 size 8`
(`packed-scalar-proof-alignment/bpf-verifier.log`). Byte reads cover the full
operand without imposing scalar alignment on the architectural ten-byte
record. The generated record expands to eleven proof instructions; existing
recipes remain one and the verifier's budgets/analyses stay unchanged.
