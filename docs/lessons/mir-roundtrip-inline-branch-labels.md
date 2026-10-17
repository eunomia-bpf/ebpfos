# An unmodified machine-file round trip can lose an inline branch label

An instruction-selection prototype must first compare normal emission with
an unchanged restart from LLVM machine IR. An assembly failure in that control
does not establish a defect in the proposed transformation. If emitted bytes
differ, account for the difference and load the unchanged restart as the paired
control before attributing a later instruction change.

## What happened

The [scheduler word-extraction prototype](../../experiments/proto/archive/performance/sched-word-extraction-width/analysis.md)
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

## After-allocation restart permuted spill offsets

The October 16 [composed word-arithmetic prototype](../../experiments/proto/archive/performance/sched-composed-word-arithmetic/analysis.md)
also finds a successful, non-identical restart. Stopping after `virtregrewriter`
and resuming changes nine cputime and four scalar-fixture spill offsets while
vruntime remains exact. All other BPF bytes match under a bijective aligned
eight-byte spill-slot permutation. The unchanged allocated scheduler objects
load separately and preserve instruction/stack counts; they supply the paired
baseline for the late selection. No identical-byte claim is made for those two
restarts. Source-IR serialization also reverses printed predecessor comments;
retained diffs show unchanged instructions/metadata after only that comment
normalization. Do not generalize either observed normalization to an arbitrary
frame or opcode difference. Raw: `results/proto-sched-composed-word-arithmetic-20261016-01/`.
