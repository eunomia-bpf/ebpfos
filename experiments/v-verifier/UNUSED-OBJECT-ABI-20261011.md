# Unused object arguments: compilation regression repair

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Do not add typed-object declaration tags to inputs with only debug uses; preserve their existing argument lowering | Focused `bad_inode_rename2` restored to five slots and independent admission. WK full-round recovery pending; previously admitted, so no additional whole-image gain claimed | 8,192 separate native/eBPF KVM pairs, zero differences; four generic exports independently verified |

WK `020934` lost compilation of this unchanged source unit: five unused
record pointers acquired compiler-added `arg:untrusted` tags, blocking the
existing zero-word and scalar-packet ABI. Baseline still reports `stack
arguments are not supported`; the repair leaves unused inputs untagged.
Observed inputs and explicit source contracts remain covered by the existing
type rules. No new pointer contract or verifier rule is introduced.

The real Linux body independently verifies in the same L1 image used by WK
(`2c01257669ea`), 16 processed instructions including its test entry. The
generic driver configures five cells through a compiled export, evaluates
two effectful ignored-argument producers, passes varying scalar flags, and
observes all cells and producer effects. All six request/output words match;
8,192 distinct results. Generic stock verification processes 85 instructions.
LLVM 18.1.3/BPF v3, four vCPUs, limits unchanged. Stock execution image
`7ed994436eae`; separate canonical native image `b068d04e3e74`; complete
identities are in the CSV. The Linux body was loaded, not executed.

Thirty host commands retain used-input contracts, explicit annotations,
layout exclusions and repeat stability, and check type recovery followed by
packet lowering on a six-input body. The first diagnostic lowered the driver
before the constant-return body, allowing its call to disappear; that load
does not establish independent admission. The corrected diagnostic compiles
the body first, then adds the driver without optimization. An initial BPF
object build for control BTF also failed before argument lowering; native
debug/BTF compilation supplies that diagnostic type input instead.

WK's [49-root selected tail](../../archive/history/wk-runs/wk-early-losses-20261011T0716.md)
now confirms named admission and selected-source-graph closure for
`bad_inode_rename2` in its actual whole-source object. The changed compiler,
guest and metadata prevent isolated rule attribution or full-image credit.

Raw `results/v-unused-object-20261011/`, compressed as
`results/v-unused-object-20261011.tar.gz`, retains compiler snapshots, the
selected Linux unit, failed/final diagnostics, objects and complete KVM logs.
Canonical IR/BTF/images are referenced in place.
[Key data](UNUSED-OBJECT-ABI-20261011.csv),
[paired observations](UNUSED-OBJECT-ABI-20261011-cases.csv).
