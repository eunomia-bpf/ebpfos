# MC user-read call lifting (2026-10-04)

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

The paired complete pinned 1,031-root cut runs use the exact names from U's
`canonical-cut/coverage.tsv` and the same original P table,
`b691a797` passes, matching Linux `f696333e3` image, U splitter, and
post-O2 dead-stackframe pass. Their only compiler difference is the new P
plugin. Preflight is disabled in both because it still marks these roots
blocked by other asm sites that later optimization can remove. With preflight
on, the MC probe clears six whole-image functions but none of the selected
roots; see `results/p-asm-lifter-20261004/user-read/preflight-trial.tsv`.
Raw paired runs: `results/p-asm-lifter-20261004/user-read/{control,candidate}-full/`.

| Measure | Prior control | Candidate | Attributable change |
| --- | ---: | ---: | ---: |
| BPF compiled | 868 | 868 | 0 |
| Stock verifier admitted | 146 | 146 | 0 |
| Composed providers | 25 in separate route | not rerun | no new admitted provider |

The paired control completed all nine KVM batches at 868 compiled / 146
admitted. The preceding preflighted 857/140 run skipped selected roots that
can compile after optimization; its 11-object and six-admission difference
from this control is not an effect of the user-read lifter. All 1,031 paired
rows have identical compiled, guest-load, and verifier-admission statuses;
all nine guest logs in each run end with `F_GUEST_END`. Three first-failure
labels differ, without changing any status. Of the 868 BPF objects, one
unrelated `down_read_trylock` object has different instruction layout and
the same pointer-type verifier failure. `fpu__restore_sig` compiles with both
P versions when preflight is disabled. The new lift therefore removes a real
unmapped opcode but adds no compiled or admitted root in this cohort.

The latest separate composed-route measurement remains 25 providers and 21
exercised. Composition was not rerun: this pass admitted no new provider,
and neither `fpu__restore_sig` nor the differing `down_read_trylock` object is
in that selected route.
