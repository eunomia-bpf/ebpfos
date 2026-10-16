# An unmodified machine-file round trip can lose an inline branch label

An instruction-selection prototype must first reproduce normal executable
sections when restarted from LLVM machine IR. A failure in that control does
not establish a defect in the proposed transformation.

## What happened

The [scheduler word-extraction prototype](../../experiments/proto/sched-word-extraction-width/analysis.md)
reads RT's independently prepared `dl_clear_root_domain` bitcode. Normal LLVM18
BPFv4 emission succeeds. Stopping after instruction selection and restarting
the unmodified machine file fails before the new pass's output is used:
`expected relocatable expression` in `(LBB0_22 - 1b - 24) / 8`.

The source has a callbr for its existing may_goto branch. The machine file
retains INLINEASM_BR and an address-taken exhausted successor; nevertheless
the restarted assembler cannot resolve its emitted label expression. The
compressed original command, diagnostics and machine files remain cited by
`results/proto-sched-word-extraction-width-20261016-01/`. No verifier or source
execution occurred for this failed candidate.

## Cause and tradeoff

The observed boundary is machine-file restart and inline branch emission.
Exact label-context loss is an inference, not a separately proved LLVM cause.
Rewriting the label spelling, dropping the branch or removing its exhausted
successor would change the experiment and could change termination behavior.
The prototype instead excludes this candidate and retains four other admitted
objects whose unmodified round trips reproduce all executable sections.

## Decision and early check

Put a future backend change in the normal LLVM pipeline; the machine-file
restart is a diagnostic transport, not a required product stage. Before
crediting an instruction delta, compare normal emission with an unmodified
restart. Preserve the actual failure and the original branch. This records
the compiler transport limit and changes no verifier rule, budget or source
completion policy.
