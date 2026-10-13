# Identity-only operation tables

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retained private constant tables used only for address equality permit the existing unused-pointer ABI | Pending WK; `xattr_resolve_name` linked codegen changes failure→success | 2,048 separate-native KVM pairs; zero differences across six words, including five argument-producing effects |

The scoped replay uses WK `212637`'s prepared source and recorded stages,
changing only the argument-packet plugin. The old plugin fails on
`bad_inode_rename2`'s six arguments. The candidate retains the table and all
21 callback dependencies, preserves logical prototypes, and gives ignored
inputs their existing zero-word ABI. Loads, publication, mutable tables,
unknown calls and live pointer conversions refuse this exception. Ten
focused controls and the existing ABI/linker checks pass.

Raw: `results/v-identity-table-20261013/`; [key CSV](IDENTITY-TABLE-ABI-20261013.csv).
LLVM 18.1.3; L1 image `57f7ab4a0c85`, separate canonical native Linux image
`b068d04e3e74`. The generic control's two globals independently admit at
61 processed instructions, unchanged limit 1,000,000. It never reads table
contents; libbpf skips their code-address relocation. This establishes no
callback-address initialization or original xattr execution. Initial wrong
plugin and emitted-name selections remain recorded. No whole-image run or
original load loop was launched; original admission and closure remain WK's
measurement.
