# Generic bit-scan lowering (2026-10-02)

The x86 Kbuild inventory contains two exact, non-side-effecting BSR forms:
one `bsrl` site in `brd` and four `bsrq` sites across two source units and
three candidates. Both use a tied output register. The planner's LLVM pass
now emits `width - 1 - ctlz(input)` for nonzero input and the tied register
value for zero. This preserves the Linux `fls` convention used by these forms;
other BSR/BSF forms remain unmapped. The KOperation generator preserves these
generic IR rules without counting them as descriptor-backed KOperations.

In the fixed 139-candidate round with the round-16 descriptor IDs and LLVM
18.1.3, **35/139** emitted BPF ELF both before and after this rule. All 139
lowered; the new round did not attempt verifier admission or takeover. The
extra `null_blk` module in the old 140-row table lacks saved x86 IR and is
excluded. No common candidate changed codegen status. Raw coverage and logs:
`results/p-bsr-20261002/whole-tree-18-with-btf/`.

For the separate, source-derived `__kfifo_init` closure, the original BSR
form fails LLVM 19.1.1 BPF codegen with an invalid inline asm operand. P's
pass changes exactly one BSR site (`changed=1 unmapped=0`); LLVM 19.1.1
emits BPF ELF. LLVM 18.1.3 instead stops at `unimplemented opcode: 192` for
the `ctlz` form. Raw IR and compiler logs: `results/p-bsr-20261002/kfifo-*`.

`run-kvm.sh` linked P's lowered source method to the existing small kfifo
probe and booted the pinned image in a real four-vCPU KVM guest. The stock
verifier admitted the generated BPF, and `BPF_PROG_TEST_RUN` passed 12
positive sizes (1 through 64): `KFIFO_BSR_EXEC_PASS cases=12`. Raw guest
console and ELF: `results/p-bsr-20261002/kvm/`; image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
The probe uses a synthetic entry and stack-local FIFO; it does not establish
persistent pointer storage, complete component takeover, or equivalence for
zero element count. Arena compat isolation is not verification.
