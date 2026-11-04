# Assembly control-transfer dependency census

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Original LLVM18.1.3 linked IR: `20261006-2d3e88d9f`; raw [results/m2-assembly-dependencies-20261007.tar.gz (record)](../../archive/history/data/m2-assembly-dependencies-20261007.tar.gz.md).

**2150 inline sites in 1515 functions expose 11 named control-transfer dependencies.** These are additional static obligations, not admitted calls or exact dynamic closures.

The read-only C++ tool parses assembly with LLVM MC and records instructions whose descriptors identify calls or branches. Named single-symbol expressions are retained, including alternative sections and PLT variants. Register/memory/immediate/arithmetic targets remain unresolved; labels local to the parsed block and temporary symbols do not add function edges. Module assembly is measured separately without assigning it a source caller. Embedded data is recorded, not disassembled; encoded instructions or directive-driven calls may remain hidden.

LLVM operand templates are deliberately unexpanded: no fake register, CPU state, service binding or source substitution is introduced. The unexpanded_template flag conservatively marks any dollar-containing template, including escaped literal dollars; it does not count proven operand substitutions. A syntactically accepted raw template is not complete decoding. Literal targets observed while parsing a partial/unexpanded block are retained as possible dependencies with those flags. All original assembly obligations stay open; MC parsing does not prove source contexts, semantics, native instruction lifting, KOperations or stock admission. The headline and conditional idiom coverage retain their original conservative graph; the milestone supplement expands dependencies without granting coverage.

| Measurement | Sites |
| --- | ---: |
| Original inline assembly | 32837 |
| MC parser did not finish | 16745 |
| Dollar-containing template (potential operands) | 21887 |
| Embedded data emissions | 8331 |
| call instruction | 2170 |
| conditional_branch instruction | 11 |
| unconditional_branch instruction | 573 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-assembly-dependencies-20261007.tar.gz (record)](../../archive/history/data/m2-assembly-dependencies-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#assembly-calls).
