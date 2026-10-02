# Cross-surface class consistency

A mnemonic should get one layer-4 class on both the `.S` and inline
surfaces.  `per_mnemonic` compares the two corpora directly;
`bare_token` calls both rule tables on a bare mnemonic so `.S` rule
members never written in a `.S` file are still compared.  Legitimate
differences are tagged `foreign` (non-x86 asm), `s_gap` (the frozen
`.S` regex omits a size suffix the inline `_base_form` adds) and
`inline_refine` (inline is deliberately finer).  `mismatch` is
unclassified and fails the check.

- differences: 15 (foreign=5, inline_refine=6, s_gap=4)
- unclassified: 0

| tag | check | mnemonic | .S | inline |
|---|---|---|---|---|
| s_gap | bare_token | `bswapl` | misc | data_mov |
| s_gap | bare_token | `cmovzl` | misc | data_mov |
| foreign | bare_token | `depd` | fpu_simd | misc |
| inline_refine | bare_token | `invlpg` | interrupt | page_table |
| inline_refine | bare_token | `invpcid` | interrupt | page_table |
| foreign | bare_token | `jbeq` | misc | branch |
| foreign | bare_token | `jeq` | misc | branch |
| foreign | bare_token | `ldq` | fpu_simd | misc |
| s_gap | bare_token | `movs` | misc | string_ops |
| foreign | bare_token | `msr` | misc | msr |
| inline_refine | bare_token | `rdpmc` | msr | time |
| inline_refine | bare_token | `rdtsc` | msr | time |
| s_gap | bare_token | `xchgb` | misc | atomics |
| inline_refine | bare_token | `xgetbv` | misc | fpu_simd |
| inline_refine | bare_token | `xsetbv` | misc | fpu_simd |
