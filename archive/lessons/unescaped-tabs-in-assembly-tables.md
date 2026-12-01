# Assembly examples added tabs to an unquoted table

Free-text assembly can contain the same delimiter as its table. A fixed-width
reader cannot safely drop surplus cells without losing the instruction example.

## What happened

On 2026-10-10, [6f0d9d9c](https://github.com/eunomia-bpf/ebpfos/commit/6f0d9d9ccc8de67a27f39f9bbadedc0e54dd8202)
published source-defined recovery of the 2026-10-03 archive.
The retained [October 3 assembly-lifter archive](../history/data/p-asm-lifter-20261003.tar.gz.md) contains opcode-residue tables whose declared final field is an assembly example. Its saved `residue.py` emits opcode, sites, affected roots and the example using a formatted string. It replaces newlines inside the example but leaves assembly indentation tabs unchanged. A fixed-width TSV reader consequently reports extra cells and holds the raw as malformed.

## Root cause

The writer escaped newlines but not the delimiter in its trailing text.
Its source establishes three leading fields and one complete example, not
an arbitrary extra-column schema.

## Options and trade-offs

Dropping cells is simple and loses source context. Rejecting every row is
conservative but misses recoverable diagnostics. Splitting only the first
three tabs follows this writer's contract at modest reader effort; quoted CSV
preserves exact trailing text. A generic permissive reader would hide other
schema errors. These choices change no Linux semantics, stock acceptance or
runtime performance, fitting [design Measurement](../../docs/design.md).

## Decision and rule location

The source-defined record is recovered by splitting only the first three tabs. The remaining text stays one example; the adjacent quoted CSV preserves its tabs and the numeric fields. Empty and unparsed opcode diagnostics remain distinct. The source writer and C++ form-probe output are retained as selected diagnostic facts, and original positional extracts remain intact. This targeted correction does not change the generic reader or rerun a compiler or guest.

Use the writer's field contract when the trailing field is free text. Quoted CSV makes that contract explicit without discarding source characters; merely dropping extra cells would lose instruction context. These tables report overlapping source reachability, not mutually exclusive first failures, safety proof or admissions. Evidence/publication rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md); compiler meaning remains in [the design](../../docs/design.md). LS owns the lesson index.

## Notice it early

Compare the header and actual writer before classifying a row as malformed.
Retain delimiter-bearing examples, empty/unparsed diagnostics and the original
positional extract. Keep overlapping reachability separate from first failures.

## Related lessons

[Headerless tables](headerless-result-tables.md),
[result outcome columns](result-outcome-column-selection.md),
[duplicate output labels](case-input-snapshot-name-collision.md#duplicate-case-output-label).

The [October 4 assembly-lifter archive](../history/data/p-asm-lifter-20261004.tar.gz.md) repeats this writer contract across GS-unary, GS-OR, dead-LEA and GS-XADD residue captures. Saved `residue-mc.py`/`residue.py` print the same three leading fields and leave tabs inside the final example. Its named supplement preserves all trailing text and keeps the different source graphs separate; it resolves the reader hold without changing overlapping reach into exclusive failures or admissions.
