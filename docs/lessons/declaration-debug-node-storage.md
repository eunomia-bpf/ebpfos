# Recovering a declaration type used the wrong LLVM metadata storage

LLVM function declarations use uniqued debug subprogram nodes, while definitions use distinct nodes. Updating a recovered prototype cannot mutate a uniqued node or replace it with a distinct declaration without failing LLVM validation.

## What happened

On 2026-10-05, 7be0c44c retained two failed scope constructions: mutation of a uniqued declaration and attachment of a distinct declaration. The final import recovery created a new uniqued declaration preserving source fields, recovered parameter types and scope; real definitions retained their distinct scope. The matching replay recovered 143 additional import occurrences but stayed 747 emitted/20 admitted; the original replay stayed 784/9. Raw failures and final outputs: results/v-btf-field-access-20261005.tar.gz. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Root cause

The report identifies LLVM metadata storage invariants at declaration reconstruction. Inference: the implementation treated declarations like mutable definition scopes. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Options and trade-offs

Constructing the proper uniqued declaration preserves source information with small compiler effort. Removing all declaration debug information avoids the assertion but loses actual callable types. Reusing another function's adapter scope misdescribes the source. Correct metadata does not grant pointer authority or native-call permission; today's compiled exports still require accurate descriptions and stock admission. No runtime cost improvement was measured. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Decision and rule location

The C++ pass constructed a new uniqued declaration and kept matching parameter nodes. [Design Compilation](../design.md) owns ordinary LLVM metadata and actual typed exports; [AGENTS.md](../../AGENTS.md) owns honest compiler failures. The construction defect was fixed, while complete type/call admission remains **open**. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).

## Notice it early

Verify recovered LLVM modules before codegen; exercise declarations with an existing scope separately from definitions and generated adapter scopes. [Whole registered-import report](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md), [source repair](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c).
