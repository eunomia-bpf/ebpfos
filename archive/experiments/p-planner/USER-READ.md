# MC user-read call lifting (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The pinned cut-mode residue has three selected roots with an x86
`CALL64pcrel32` to the `__get_user_nocheck_{1,4,8}` thunk. The thunk takes a
user address in AX and returns a scalar in DX, an error in AX, and the original
SP. Its exception path returns `-EFAULT` and a zero scalar. P now binds that
fixed-register constraint, expands the immediate size modifier, and asks the
LLVM X86 MC parser for the opcode and target symbol before lifting it to
`bpf_probe_read_user`. The result tuple retains the thunk's error, zero-on-fault
value, and SP output. Other `CALL64pcrel32` targets remain inline assembly.

The MC form probe recognizes 8, 16, 32 and 64 bit results as
`CALL64pcrel32`; `koperation_generate.py` marks only inventory forms 711, 811,
and 874 newly ready relative to its prior MC probe. The pinned inventory has
8, 32 and 64 bit instances. The regression test compiles the original x86
call and lifted IR natively and compares 100,000 seeded values per width.
A local thunk shim exercises the valid read and
simulated `-EFAULT` path. The lifted fixture emits BPF ELF; an unrelated call
target remains unlifted. The earlier scalar MC suite also passes.

On the matching-image targeted cut, `fpu__restore_sig` now compiles; the real
KVM stock verifier then rejects its native `fpu__clear_user_states` import.
`__x64_sys_rt_sigreturn` reaches an earlier LLVM IR error, and
`copy_fpstate_to_sigframe` reaches a separate backend selection error. Raw
targeted build and guest output: `results/p-asm-lifter-20261004/user-read/`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-asm-lifter-20261004/user-read/`, `results/p-asm-lifter-20261004/user-read/preflight-trial.tsv`.

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#user-read).
