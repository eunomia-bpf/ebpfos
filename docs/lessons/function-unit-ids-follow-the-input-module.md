# Function-unit IDs belong to their input module

WK prepares the image before assigning extraction IDs. An ID from that
prepared module need not select the same function in the original canonical IR.

## What happened

On 2026-10-10, [3be84b8d](https://github.com/eunomia-bpf/ebpfos/commit/3be84b8d64a43934cc53468e88473fd61025fbe4)
published the [scoped check/CSV](../../experiments/p-asm-files/encoded-refusals-20261010.csv), which,
raw `results/p-encoded-refusals-20261010.tar.gz` (expanded
`results/p-encoded-refusals-20261010/`), reused WK `110731` ID 15487 for
`sha256_blocks_phe`. The original-module extractor's manifest instead names
`sha256_blocks_ssse3`; that body compiled, supplying no result for the requested
PHE body. Selecting names from the original module's own inventory finds PHE
at 15484. Its corrected old/new checks both fail before codegen; the candidate
diagnostic names XSHA256. The initial selection and outputs remain in raw,
and the CSV separates them from the corrected checks. All are host diagnostics.

## Root cause

The selected ordinal belonged to prepared WK IR, while the extractor consumed
the original module. The actual manifest demonstrates the mismatch; a requested
name in a report cannot change the body extracted. Inference: preparation can
change the function ordering/population, so ordinal correspondence is not a
property of these two inputs.

## Options and trade-offs

Reusing prepared ordinals is quick but gives wrong-body evidence here. Selecting
from the consumed module's own named inventory costs a small lookup and preserves
the exact Linux subject. Rebuilding the entire prepared module for a two-body
check adds work and storage without fixing wrong-module assumptions by itself.
A new identity-gate system is unnecessary: checking the existing extraction
manifest catches this observed bug. P2/P4/P9 and
[design measurement](../design.md#measurement-and-testing) require actual source
bodies and honest scoped outcomes, with no stock or runtime performance claim.

## Decision and rule location

Use the extractor's named inventory for the module actually being extracted.
This catches an observed wrong-body check; it adds no product identity gate or
admission claim. [AGENTS.md](../../AGENTS.md) owns honest execution evidence;
[design measurement](../design.md#measurement-and-testing) requires actual
compiler and stock-verifier outcomes.

## Notice it early

Read the extractor's actual selected function before running passes or labeling
results. Keep requested and observed names beside module-local IDs in the
scoped table; preserve wrong selections rather than crediting the requested
body with another body's compilation.

## Related lessons

[Scoped unit selection](scoped-unit-selection.md),
[function ordering](ir-function-order-reporting.md),
[decoded refusals](mc-byte-directives-need-decoder-refusal.md).

## Saved MOV-family recurrence, 2026-10-09

The [MOV CFG recovery](../history/data/p-mov-cfg-20261009.tar.gz.md) preserves an initial numeric selection that actually named `strncpy_from_kernel_nofault` while reporting `copy_from_kernel_nofault`. Its corrected inventory names the requested body at module-local ID 11053; the final old/new checks both remain uncompiled on typed CPU/context and exception-result/recovery obligations. The [saved diagnostics and original narrative](../history/data/p-mov-cfg-20261009.tar.gz.inspection.001.csv) retain the mislabeled attempt, corrected inventory and missing extraction-path failure. Another body's diagnostic supplies no result for the requested name, and successful selection is not admission. No new compiler or KVM run was made during recovery.
