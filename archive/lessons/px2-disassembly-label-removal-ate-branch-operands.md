# Removing a disassembly label also removed branch operands

A trailing-symbol parser mistook a BPF less-than operator for the beginning
of a label. It silently shortened the reported guard, while the original
compiler output and encoded instructions stayed intact.

## What happened

On 2026-10-10 [e5c544d1](https://github.com/eunomia-bpf/ebpfos/commit/e5c544d1365b7ec1495024fbaa3033f54d057598), during the [overflow-flags prototype](../experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/README.md),
the inherited read-only report parser used ` <[^>]+>$` to remove a trailing
`<LBB...>` label. A line such as `if r2 < -0x1f goto +0x3b <LBB0_58>` matched
from the comparison operator through the label's closing bracket. All six
reported guards became `if r2`. [The adjacent CSV](../experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/parser-regression.csv)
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

Using the actual instruction dump before normalization preserves the comparison with little reporting effort; a full structured decoder would cost more and is unnecessary for this observed annotation bug. Rewriting instruction bytes to agree with shortened text would change the measured subject and violate [Design P4](../../docs/design.md). This repair changes neither Linux behavior, stock acceptance nor runtime performance; saved encoded bytes and relocations are the independent comparison here.

## Decision and rule location

The correction stays in this prototype's [extractor](../../experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/inspect-loops.py).
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution reporting; no verifier,
compiler or product transformation was changed.

## Notice it early

Check complete branch expressions, including operands and displacement,
against the saved original dump when normalizing symbol annotations.

## Related lessons

[Encoded branch forms](px2-exported-loop-branch-encoding.md), [overflow-flag measurements](px2-kernel-overflow-flag-reverses-ordinal-promotion.md), [regex IR census](regex-ir-census.md).
