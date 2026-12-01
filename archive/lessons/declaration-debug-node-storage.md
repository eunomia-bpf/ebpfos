# Recovering a declaration type used the wrong LLVM metadata storage

LLVM function declarations use uniqued debug subprogram nodes, while definitions use distinct nodes. Updating a recovered prototype cannot mutate a uniqued node or replace it with a distinct declaration without failing LLVM validation.

EXTRACT's W2 preparation repeats this when retaining native-import parameter
contracts. DIBuilder does not automatically retain a declaration's parameter
variables. Adding their tuple to an already uniqued scope can make a later
zero-argument import distinct when the context is reused. Build the scope and
its parameter cycle as temporary metadata, finish it with
`MDNode::replaceWithUniqued`, and resolve its cycles before attaching it. Keep
the source function annotations and parameter tags. The source-component
batch control now includes tagged imports, a zero-argument import and private
members across a context refresh. The failed preparation remains in
`results/extract/compile-declaration-failure.log` and the retained
`/workspaces/extract-inputs/declaration-cut/extract.log`. The failure classes
are recorded in [the extraction work](../../experiments/wk-whole-kernel/extract/class-order.csv).

## What happened

On 2026-10-05, 7be0c44c retained two failed scope constructions: mutation of a uniqued declaration and attachment of a distinct declaration. The final import recovery created a new uniqued declaration preserving source fields, recovered parameter types and scope; real definitions retained their distinct scope. The matching replay recovered 143 additional import occurrences but stayed 747 emitted/20 admitted; the original replay stayed 784/9. Raw failures and final outputs: results/v-btf-field-access-20261005.tar.gz. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

The separate [assembly-return run](../history/data/i-module-asm-20261005.tar.gz.md) retained the reverse transition: materializing a real body from a Clang `-g` declaration kept declaration-only metadata. LLVM refused it with `function definition may only have a distinct !dbg attachment`. The [attempt extract](../history/data/i-module-asm-20261005.tar.gz.attempts.csv) separates that failure from the repaired host module. The C++ pass constructs a distinct definition with the actual `void(void)` IR prototype and a return debug location; its successful standalone guest validation belongs to the later validation archive, rather than this paired cohort. Removing debug information would avoid the malformed attachment while losing the callable description needed by later stages. This repair supplied no paired compilation/admission/running gain. [I Steps 41–42](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-42--completed-paired-composition-and-real-assembly-debug-definitions).

## Root cause

The report identifies LLVM metadata storage invariants at declaration reconstruction. Inference: the implementation treated declarations like mutable definition scopes. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Options and trade-offs

Constructing the proper uniqued declaration preserves source information with small compiler effort. Removing all declaration debug information avoids the assertion but loses actual callable types. Reusing another function's adapter scope misdescribes the source. Correct metadata does not grant pointer authority or native-call permission; today's compiled exports still require accurate descriptions and stock admission. No runtime cost improvement was measured. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Decision and rule location

The C++ pass constructed a new uniqued declaration and kept matching parameter nodes. [Design Compilation](../../docs/design.md) owns ordinary LLVM metadata and actual typed exports; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest compiler failures. The construction defect was fixed, while complete type/call admission remains **open**. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Notice it early

Verify recovered LLVM modules before codegen; exercise declarations with an existing scope separately from definitions and generated adapter scopes. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

The [October 12 original-inline check/CSV](../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md)
repeats the declaration-storage failure on a second native import: replacing
an already resolved zero-argument scope's empty retained-node list makes it
distinct. LLVM rejects the declaration's `!dbg`. Preserve that empty list;
metadata saved around body deletion is restored only after deleting a body.
The retained before/after control and final idempotence checks pass without
removing prototype debug information. Raw:
`results/sc-native-inline-cr4-20261012/idempotence-before-after.log.gz`.

The [October 14 period-counter prototype/CSV](../experiments/proto/archive/loops/perf-period-verified-steps/analysis.md)
repeats the declaration-to-definition failure before KVM: defining the private
adapter for an already emitted operation retained Clang's declaration scope.
LLVM refuses `function definition may only have a distinct !dbg attachment`.
Clear the obsolete declaration scope before materializing and immediately
inlining that adapter; the surviving checked functions keep their own actual
definitions. Raw `results/proto-perf-period-20261014-01/` retains the refusal;
`-04/` contains the repaired separate KVM pair,1332 originals/2664 compiled
comparisons with zero errors. No operation or verifier rule is added.

The [October 14 literal-name control/CSV](../archive/experiments/u-imports/literal-native-imports-20261014/analysis.md)
repeats the distinct-declaration refusal while renaming native imports. Create
a uniqued declaration scope and preserve its empty retained-node list when
there are no parameters; remap populated parameter scopes without changing
their types or annotations. Eleven host controls include zero-argument
emission and idempotence. The initial LLVM refusal stays compressed under
`results/u-literal-native-imports-20261014/`; no rejected object executes.
