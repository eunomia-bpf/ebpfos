# Counting GEP instructions missed inbounds constant expressions

A count of assigned GEP instructions was reported as absence of every inbounds
annotation. Fixed-address constant expressions survived, so that broader claim
was wrong. The instruction count itself was correct.

## What happened

During the [kernel-command-pointer prototype](../../experiments/proto/bpf-loop-paired-kernel-command-pointer/README.md),
inspection found `getelementptr inbounds (...)` operands embedded in loads,
stores, PHIs and debug calls, even though the count of `= getelementptr inbounds`
instructions was zero. [The annotation CSV](../../experiments/proto/bpf-loop-paired-kernel-command-pointer/annotation-scope.csv)
separates instructions, runtime constant operands and debug constant operands:
current wide ordinals have 0/5/0 occurrences; explicit pointers have 0/7/2.
The six preceding signed-width entries have 0/5/0. These are textual uses,
not unique expressions or claims that debug operands execute.

The preceding [report](../../experiments/proto/bpf-loop-paired-kernel-ordinal-width/README.md)
and [lesson](px2-wide-ordinal-keeps-kernel-overflow-flags.md) now limit the claim
to variable-address GEP instructions. Their executable sources, original
instruction counts, stock verdicts and KVM checks are unchanged. This correction
reads saved IR; it required no additional guest execution.

Raw: `results/proto-bpf-loop-paired-kernel-command-pointer-20261010/` and
`results/proto-bpf-loop-paired-kernel-ordinal-width-20261010/`. The current report
and adjacent CSV analyze this host correction; compressed IR and initial-counts
report/parser remain. No kernel/product code changed.

## Root cause

The regular expression anchored the match to an assigned instruction and
excluded constant-expression syntax. The report extrapolated that narrow
count into a statement about all IR annotations. Fixed field addresses and
initial command pointers use constant operands; progressing addresses use
plain instructions in this fixture.

## Options and trade-offs

Keeping the instruction count and adding separate operand/debug counts makes
the observed scope explicit without a new compiler analysis. Textual occurrence
counts depend on this saved LLVM output and do not count unique IR expressions.
LLVM can retain annotations on fixed addresses while removing them from variable
progress, so a single total does not explain pointer induction or verification cost.

## Decision and rule location

The correction stays in the prototype's [extractor](../../experiments/proto/bpf-loop-paired-kernel-command-pointer/inspect-loops.py)
and reports. [AGENTS.md](../../AGENTS.md) owns honest evidence scope;
[Design](../design.md) owns faithful arithmetic and pointer semantics.

## Notice it early

Inspect constant operands and debug uses when making an absence claim about
IR. State whether a count describes instructions, operand uses or unique values.
