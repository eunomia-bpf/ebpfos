# Fatal `ud2` lowering on the matching BusyBox set

The runner now maps the exact side-effecting `ud2` form to the pinned P
pass's fatal L1 effect. P replaces it only when the call is immediately
followed by LLVM `unreachable`. The existing L1 service calls `BUG()`;
no verifier or kernel code changed. The declarative rule reproduces the
measured candidate table byte for byte, with only this form row changed.

The full 1,021-function comparison used the same matching Clang/LLVM 18.1.3
LTO IR, Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
and frozen pass revision `04fe5fdc` as the prior atomic8 round. Both arms
used the stock verifier in real four-vCPU KVM. F, P, U, machine, ABI,
splitter, and driver sources are byte-identical. All candidate guest batches
reached `F_GUEST_END` with QEMU exit zero; one torn serial case marker was
retried under the same inputs and resolved to its verifier rejection.

| Arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Atomic8 baseline | 137 | 20 |
| Fatal `ud2` rule | 138 | 20 |
| Change | +1 | 0 |

`__enqueue_entity` is the new BPF object. It reaches the stock verifier
and fails an invalid scalar access; no previously admitted function is lost.
The fatal effect symbol is absent from this saved image, so paths that
retain a call to it cannot load from this image. Synthetic-entry admission
is not live component execution; arena isolation is not verification.

Raw baseline: `results/m2-busybox-atomic8-20261003/candidate/`.
Raw candidate: `results/m2-busybox-fatal-bug-20261003/candidate/`.
