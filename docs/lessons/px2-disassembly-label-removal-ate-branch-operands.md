# Removing a disassembly label also removed branch operands

A trailing-symbol parser mistook a BPF less-than operator for the beginning
of a label. It silently shortened the reported guard, while the original
compiler output and encoded instructions stayed intact.

## What happened

During the [overflow-flags prototype](../../experiments/proto/bpf-loop-paired-overflow-flags/README.md),
the inherited read-only report parser used ` <[^>]+>$` to remove a trailing
`<LBB...>` label. A line such as `if r2 < -0x1f goto +0x3b <LBB0_58>` matched
from the comparison operator through the label's closing bracket. All six
reported guards became `if r2`. [The adjacent CSV](../../experiments/proto/bpf-loop-paired-overflow-flags/parser-regression.csv)
records malformed and corrected guard text per entry. The pattern now permits
only a single nonwhitespace symbol with no nested angle bracket. Re-extraction
preserves the full comparison and target displacement.

The same original dumps parsed by both versions have identical encoded text
and relocation records. The one KVM run and its six admission results were
unaffected; no new guest execution was needed to repair this host report.
Raw: `results/proto-bpf-loop-paired-overflow-flags-20261010/`, including
`loop-code.json-truncated-guard.gz`, `inspect-loops.py-truncated-guard.gz` and
original disassembly. The linked README and CSV analyze this correction.

## Root cause

The regular expression excluded only the closing bracket, so it accepted
spaces and another opening bracket inside the supposed label. BPF comparison
syntax and symbol-label syntax both contain an opening angle bracket.

## Options and trade-offs

Restricting the existing symbol matcher repairs this actual output format
without introducing an instruction decoder. It does not validate arbitrary
disassembly formats. Earlier inherited reports may have shortened guard
text; their original dumps remain the authority, and this commit does not
claim to have repaired historical extracts.

## Decision and rule location

The correction stays in this prototype's [extractor](../../experiments/proto/bpf-loop-paired-overflow-flags/inspect-loops.py).
[AGENTS.md](../../AGENTS.md) owns honest execution reporting; no verifier,
compiler or product transformation was changed.

## Notice it early

Check complete branch expressions, including operands and displacement,
against the saved original dump when normalizing symbol annotations.
