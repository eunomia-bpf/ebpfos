# Function-unit IDs belong to their input module

WK prepares the image before assigning extraction IDs. An ID from that
prepared module need not select the same function in the original canonical IR.

The [October 10 scoped check/CSV](../../experiments/p-asm-files/encoded-refusals-20261010.csv),
raw `results/p-encoded-refusals-20261010.tar.gz` (expanded
`results/p-encoded-refusals-20261010/`), reused WK `110731` ID 15487 for
`sha256_blocks_phe`. The original-module extractor's manifest instead names
`sha256_blocks_ssse3`; that body compiled, supplying no result for the requested
PHE body. Selecting names from the original module's own inventory finds PHE
at 15484. Its corrected old/new checks both fail before codegen; the candidate
diagnostic names XSHA256. The initial selection and outputs remain in raw,
and the CSV separates them from the corrected checks. All are host diagnostics.

Use the extractor's named inventory for the module actually being extracted.
This catches an observed wrong-body check; it adds no product identity gate or
admission claim. [AGENTS.md](../../AGENTS.md) owns honest execution evidence;
[design measurement](../design.md#measurement-and-testing) requires actual
compiler and stock-verifier outcomes.
