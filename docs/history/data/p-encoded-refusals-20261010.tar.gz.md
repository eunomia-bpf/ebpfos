# Instruction refusals recovered from emitted assembly bytes

Recorded from `results/p-encoded-refusals-20261010.tar.gz`. LLVM 18.1.3 uses frozen WK `110731` pass stages and canonical October 6 `2d3e88d9f` inputs, with MC source base `6ffc41e91`. It checks `delay_halt_tpause` and `sha256_blocks_phe` through the host compiler only. Byte directives emit instructions without recording-parser instruction callbacks; the candidate retains the object decoder's actual refusal.

The [scoped outcomes](p-encoded-refusals-20261010.tar.gz.outcomes.csv) retain both selections. The initial reused prepared-module ID selects `sha256_blocks_ssse3`, although the summary labels it PHE; its compilation is evidence for that SSSE3 input only. Corrected selection from the original input inventory selects PHE. Both intended originals remain stopped at assembly requirements, now naming TPAUSE and XSHA256 rather than a generic parse error. Successful intermediate outputs match baseline; no instruction semantics changed.

The [input scope](p-encoded-refusals-20261010.tar.gz.scope.csv) and producer [report/extract](../../../experiments/p-asm-files/encoded-refusals-20261010.csv) retain the diagnostic-only boundary. Saved controls pass encoded-opcode, truncated-byte and unknown-entry checks. Neither intended original reaches code generation or stock checking. The [emitted-byte lesson](../../lessons/mc-byte-directives-need-decoder-refusal.md) and [function-ID lesson](../../lessons/function-unit-ids-follow-the-input-module.md) explain the two observed traps.

Current assessment: the candidate improves source failure attribution, with no new compiled intended original, full-image result, guest execution or WK admission gain. Missing instruction lowerings remain compiler work.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
