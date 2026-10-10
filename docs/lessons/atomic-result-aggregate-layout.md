# Atomic flags and old values needed the source result layout

An atomic lowering must preserve the actual aggregate carrying its flags and old value, including packed or nonstandard alignment. Correct final memory alone can hide a wrong returned result.

## What happened

The September 8 [source atomic review](https://github.com/eunomia-bpf/ebpfos/blob/213ca7ee/results/llvm-source-atomic-execution-20260908-v72/review.md) records independent review finding packed/nonstandard-layout result alignment bugs. Repairs and rejection tests preceded the recorded execution. Exact authenticated add64, subzero64, xadd32 and sret cmpxchg64 then used LLVM system-scope seq_cst atomics; compare/exchange retained both zero flag and old value in the source layout. The real four-vCPU fixture checked successful and failed comparisons, old values and final words 9/7, with 197 JIT bytes. Raw results/llvm-source-atomic-execution-20260908-v72/. The review does not provide a separately named failed guest artifact for the earlier layout defects.

## Root cause

The lowering’s aggregate accesses did not initially account for all source result layouts/alignment. This is a reviewed compiler defect; the exact erroneous generated instruction is not specified in the retained review.

## Options and trade-offs

Using the actual LLVM result type and layout preserves both return effects at compiler effort. Refusing unproved layouts retains honest unsupported cases. Assuming one natural struct layout or checking only the final atomic word is cheaper but can miscompile callers consuming flags/old values. Stock verification may accept a memory-safe but semantically wrong result, so differential execution remains necessary. No atomic throughput or whole-Linux equivalence follows from these finite cases.

## Decision and rule location

The supported result layouts were repaired and unproved cases refused. [Design P2/P4](../design.md) owns all source results and effects; [AGENTS.md Safety invariant](../../AGENTS.md) forbids substitutions to move admission frontiers.

## Notice it early

Check returned flags and old values independently of final memory, with successful/failed comparison and packed/sret result cases. Derive offsets and access alignment from the actual source type.
