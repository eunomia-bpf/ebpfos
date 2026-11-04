# Generic bit-scan lowering (2026-10-02)

Historical result: its frozen-loader guest recipe was removed in the
[end-state cleanup](../../../archive/history/2026-10-06-transitional-removal.md).
The current C++ LLVM MC lifter and source fixtures remain; the results below
are not current closure-complete admissions.

The x86 Kbuild inventory contains two exact, non-side-effecting BSR forms:
one `bsrl` site in `brd` and four `bsrq` sites across two source units and
three candidates. Both use a tied output register. The planner's LLVM pass
now halves the search width with shifts and selects to find the highest set
bit, then selects the tied register value for zero. This preserves the Linux
`fls` convention used by these forms. Other BSR/BSF forms remain unmapped.
The KOperation generator preserves these
generic IR rules without counting them as descriptor-backed KOperations.

In the fixed 139-candidate round with the round-16 descriptor IDs and LLVM
18.1.3, **35/139** emitted BPF ELF with either the `ctlz` or the width-halving
rule. All 139 lowered; neither rerun attempted verifier admission or
takeover. The extra `null_blk` module in the old 140-row table lacks saved
x86 IR and is excluded. No common candidate changed codegen status. Raw
coverage and logs: `results/p-bsr-portable-20261002/whole-tree-18/`.

For the separate, source-derived `__kfifo_init` closure, the original BSR
form fails LLVM 19.1.1 BPF codegen with an invalid inline asm operand. P's
pass changes exactly one BSR site (`changed=1 unmapped=0`); both LLVM 18.1.3
and 19.1.1 emit BPF ELF with the width-halving rule. LLVM 18.1.3 had stopped
at `unimplemented opcode: 192` for the prior `ctlz` form. Raw IR and compiler
logs: `results/p-bsr-portable-20261002/kfifo-*`; prior `ctlz` diagnostics:
`results/p-bsr-20261002/kfifo-*`.

`run-kvm.sh` linked P's LLVM 18 lowered source method to the existing small
kfifo probe and booted the pinned image in a real four-vCPU KVM guest. The
stock verifier admitted the generated BPF, and `BPF_PROG_TEST_RUN` passed 12
positive sizes (1 through 64): `KFIFO_BSR_EXEC_PASS cases=12`. Raw guest
console and ELF: `results/p-bsr-portable-20261002/kvm-18/`; image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
The probe uses a synthetic entry and stack-local FIFO; it does not establish
persistent pointer storage, complete component takeover, or equivalence for
zero element count. Arena compat isolation is not verification.

On the saved 50,585-function LTO inventory, the new BSR table releases 136
direct functions and 57 propagated direct-call closures from the round-16
preflight (39,393 to 39,336 blocked). This is a front-end prediction only;
the fixed 139-candidate codegen result above did not rise. Raw totals:
`results/p-bsr-portable-20261002/preflight/`.
The subsequent targeted compiler and KVM round is in `global-release.md`.
