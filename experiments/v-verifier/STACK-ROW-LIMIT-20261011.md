# Stack record bound candidate withdrawn

| Compiler rule tested | Functions newly admitted | Differential test |
|---|---:|---|
| Apply existing integer-row access bounds to static stack arrays; retain only unobservable ABI alignment | **0; candidate withdrawn**. `alps_process_bitmap` reaches the unchanged verifier work limit | Generic configure/read exports: **8,192** separate native/eBPF KVM pairs, zero differences |

WK `002309`, row 19607, rejects the saved corner index. Named extraction
from canonical IR gives row 19590; the source body and real operations remain.
Bounds alone change 347→346 instruction slots but expose pointer `OR`.
Reducing excess alignment of this private array, and its access promises,
to ABI alignment restores addition (349 slots), then reaches **1,000,001**
processed instructions. No Linux admission or whole-image gain is claimed.
The compiler header and its host tests are restored to their prior contents.
The archived candidate retains 48 supported/68 excluded host forms,
idempotence, native preservation and 1,514 matching host pairs. Alignment
observations, escapes and atomic operations retain the original alignment.

LLVM 18.1.3/BPF v3; focused checks use canonical stock Linux KVM. Generic
execution uses image #108, with canonical native Linux booted separately
on the same inputs; identities are in the [key CSV](STACK-ROW-LIMIT-20261011.csv).
The two generic exports independently verify (80 processed instructions).
The driver covers all four rows and first/last observations; its successful
execution does not establish Linux admission. [Paired data](STACK-ROW-LIMIT-20261011-cases.csv).

Raw `results/v-stack-row-bounds-20261011/`, retained as
`results/v-stack-row-bounds-20261011.tar.gz`, contains both failed bounds
attempts, exact candidate sources/plugins, selected units, emitted objects,
host checks and complete differential logs. Canonical IR/BTF/images remain
referenced in place. V ran no whole-image reader, compile batch or load loop.
