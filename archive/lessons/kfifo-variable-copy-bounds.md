# A valid FIFO occupancy check did not establish the copy index bound

Linux's variable-length ring copies relate capacity, element size, modular counters and two copy segments. A source occupancy check can be valid without giving the stock verifier enough bounds for the generated stack or map accesses.

## What happened

The [copy record](../history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md) reports 2026-10-01 separate `__kfifo_in` verification losing `esize` bounds; inlining a fixed 16-byte case admitted and executed eight lengths. Persistent map state still rejected a stack index of 18 for a 16-byte buffer; O3 emitted the identical object, and a decrementing loop also rejected. The [lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md) reports 2026-10-02 dynamic-size and full-operation failures, while one-byte operations preserved state and unsigned wraparound. Manual finite-capacity dispatch worked through 128 stack bytes; 256 hit backend stack limits. Map carriers moved that boundary to recreated memmove and then one-million-instruction proof work. Raw: `results/kfifo-memcpy-persistent-20261001/`, `results/kfifo-memcpy-persistent-decrement-20261002/`, `results/kfifo-lifecycle-{dynamic,persistent16,persistent16full,dispatch128mapmove}-20261002/`.

## Root cause

Inference from the saved verifier ranges: source arithmetic correlations were not retained in the verifier's access facts. A larger buffer, optimization level or numerically equivalent loop shape did not reconstruct those facts.

## Options and trade-offs

Inlining and constant specialization expose bounds, with code duplication and restricted input domains. One-byte interfaces admit a narrow experiment but do not compile the original API. Map storage avoids a stack capacity limit but does not prove member bounds, ownership or persistent pointer safety. A generic source-faithful range lowering needs more compiler analysis; resumable work also needs correct state/context and measured dispatch cost. Padding buffers, capping requests or raising verifier budgets hides the unresolved obligation and conflicts with [Design P3/P4](../../docs/design.md).

## Decision and rule location

The experiments reported each narrower success and raw failure; no full dynamic lifecycle claim was made. [Design Verification/Execution](../../docs/design.md) requires generic static admission and faithful bounded steps. General variable-length FIFO closure admission remains open.

## Notice it early

Check both copy segments under empty/full, wraparound and variable element sizes. Inspect verifier ranges at the actual access, and retain a persistent-state control beside a specialized stack-local success.
