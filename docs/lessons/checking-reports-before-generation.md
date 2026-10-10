# A report check ran before the reports were regenerated

A reproducibility check can pass vacuously if it compares the previous output before the generator runs. Naming all deliverables in a check is insufficient when the dependency order is wrong.

## What happened

On 2026-10-02 [36df0fce](https://github.com/eunomia-bpf/ebpfos/commit/36df0fce) records the assembly census check comparing reports before `cross-surface-check.py` and `form-coverage.py` regenerated four of them. The repair moved both analyses before comparison and checked all sixteen deliverables; a perturbed generator then failed with `FAIL drift:SUMMARY-form-coverage.md`. On 10-03 [44d8acab](https://github.com/eunomia-bpf/ebpfos/commit/44d8acab) also rejected missing inventories/lowering tables rather than emitting stable `?` coverage, and checked that at least one mnemonic matched. Its recorded `A_ASM_CHECK_PASS` concerns host census output, not source compilation or stock-verifier admission.

## Root cause

The check consumed stale pre-run state. The later repair exposed a second limit of the same reproducibility claim: consistently wrong output can still be byte-identical. Reproduction and meaningful coverage are separate facts.

## Options and trade-offs

Comparing stale files is fast but establishes nothing about the generator. Running each producer first costs its actual analysis time; comparing the produced data against its intended baseline then tests reproducibility. Small negative controls for missing inputs and deliberately changed output catch the observed failure without requiring a product provenance gate. Compiler APIs are required for source semantics; report reproducibility neither proves Linux fidelity nor grants stock memory/call authority or performance credit.

## Decision and rule location

The historical host check changed dependency order and reported absent input. [AGENTS.md](../../AGENTS.md) owns honest executed checks; [Design measurement](../design.md) separates inventories from compiled, admitted and running code. No additional compiler/runtime policy follows.

## Notice it early

Trace every generated file's producer and ensure it completes before comparison. Perturb one generator output and remove one input; both should visibly invalidate the corresponding report claim.
