# Discarded-pointer screen, October 14

| Rule / group | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| Discarded-pointer read proposal, withheld | 119 roots; all 74 preceding losses included | 0; compilation65→65, no losses | Not run; two real KVM control loads retain one admitted body |

The three suspected discarded reads actually feed nested data loads before
bound calls. The complete LLVM-use query changes zero interfaces; no product
change lands. [CSV](DISCARDED-READ-SCREEN-20261014.csv). Frozen compiler
`3b10f4307` over WK `140dbc3c1`, LLVM18.1.3/image`51a53f1c3344`;
4 CPUs/4096 MiB, unchanged limits. Raw: `results/sc-discarded-pointer-reads-20261014/`;
compressed recipes, failed proposal and controls in `evidence.tar.gz`.
Inputs reuse the119 selected WK units retained in
`results/sc-native-descriptor-reads-20261014/evidence.tar.gz`.
