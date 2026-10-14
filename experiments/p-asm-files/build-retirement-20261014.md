# P build retirement

| Step | Build trees | Newly admitted | Check |
|---|---:|---:|---|
| Retire published builds | 19→2 | 0 | All queued image inputs unchanged |

[Actions](build-retirement-20261014.csv), [counts](build-retirement-20261014-summary.csv).
Ten queued image bundles retain only four input files and existing canonical
links under WK storage; old paths are atomic filesystem aliases. No image,
IR or BTF bytes copied, raw deleted, compiler/KVM run or verifier change.
Remaining P trees: `p-native-binding-bulk-20261014`, `p-native-record-abi-20261014`.
Compressed audit: `results/p-build-retirement-20261014/`.
