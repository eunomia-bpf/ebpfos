# Byte atomic bitwise lowering on the matching BusyBox set

The runner now selects the pinned P pass's typed byte atomic OR and AND
effect calls for two exact `lock orb` / `lock andb` inline-assembly forms.
The rule key includes assembly, constraints, signature, side-effect bit, and
call kind. The generated table is byte-identical to the measured candidate
table; only those two rows differ from the prior I/O table.

The full 1,021-function comparison reused the same Clang/LLVM 18.1.3 LTO
IR, Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
pass revision `04fe5fdc`, and stock verifier as the prior round. F, P, U,
machine, ABI, splitter, and driver sources are frozen across arms. Both
candidate batches ran in real four-vCPU KVM, reached `F_GUEST_END`, and had
QEMU exit zero.

| Arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Byte port I/O baseline | 132 | 20 |
| Atomic8 OR/AND rules | 137 | 20 |
| Change | +5 | 0 |

The five newly compiled executed functions are `set_personality_64bit`,
`recalc_sigpending`, `recalc_sigpending_tsk`, `uprobe_deny_signal`, and
`inode_init_always_gfp`. Four stop at missing native `init_stack` or
`no_open` BTF; `recalc_sigpending_tsk` stops at the absent
`bpf_ebpfos_effect_atomic_or8` BTF symbol. All 20 previously admitted
functions remain admitted. These are compilation gains, not evidence of
function execution in a component.

Raw baseline: `results/m2-busybox-io-port-20261003/frozen/`.
Raw candidate: `results/m2-busybox-atomic8-20261003/candidate/`.
Arena compat isolation is not verification.
