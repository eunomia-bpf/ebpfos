# Native entries and argument slots solved the wrong ABI

Entries, stable slots, argument helpers and result channels built to let native Linux call BPF solve a mixed-runtime interface rather than the end-state compiled-call interface.

## What happened

The 2026-10-04–06 [runtime README archive](../history/runtime-before-end-state/README.md) records typed native exports, slot publication, nullable inputs and aggregate/pointer marshalling, including an erroneous seventh-parameter width rule. [Native cohort history](../history/runtime-before-end-state/NATIVE-COHORT.md) reports codegen, binding and observed running separately. [The removal inventory](../history/2026-10-06-transitional-removal.md) deletes native entries, slots, argument helpers and launch recipes; compiled-call reference algorithms were retained.

## Root cause

Inference: bridge ABI coverage was being treated as progress toward compiling kernel callers. Some bridge defects were real, but fixing them maintained a route that the final architecture no longer needed.

## Options and trade-offs

Native slots enable controlled comparison and avoid some tracing overhead, but need width, nullability, pointer authority and result-channel logic, adding effort and per-call cost. Direct compiled BPF calls keep compiler-known prototypes and allow inlining, but face the BPF five-register ABI and pointer-return limitations. Generic compiler ABI lowering fits design P2/P6; restoring native argument access does not.

## Decision and rule location

[Design Not part of the design](../../docs/design.md) excludes native-caller entries, slots and argument helpers. [Design Loading and linking](../../docs/design.md) binds compiled component calls by symbol, BTF type and type version.

## Notice it early

Identify who supplies every entry argument. A real native caller and a stock load can validate a bridge without proving the intended compiled caller or its complete closure.

## Related lessons

[bpf call abi](bpf-call-abi.md), [native imports](native-imports.md), [substitution hooks](substitution-hooks.md).
