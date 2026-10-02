# Extracting a buffer extent from LLVM IR

This experiment asks whether a byte-capacity assertion for a generated
state binding can come from a compiled call site instead of a hand-entered
number. `extract.cpp` reads LLVM 19 IR, finds one named initializer call,
requires constant byte and element-size arguments, and traces its buffer
argument to a specified offset in the `state` map lookup result. The call
name, map name and expected offset are inputs, not inferred ownership.
The expected offset comes from the descriptor-binding plan generated from
DWARF. The extractor emits the call's declared byte argument as JSON; the
runner passes that value to the existing experimental array-length check.

```sh
sh experiments/kfifo-ir-capacity/run.sh \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-binding-x86-v6-wide-short-20261002 \
  results/kfifo-ir-capacity-<run>
```

`results/kfifo-ir-capacity-20261002-run/` records LLVM 19.1.1 tool output,
the two extracted JSON records, generated binding output, negative-control
errors and hashes. Both wrappers yield 32 declared bytes, two-byte
elements and map-value offset 20. Binding that extracted requirement to
the 32-byte array succeeds; binding it to the 16-byte array fails before
code generation with `required 32 bytes, found 16`. A deliberately wrong
state offset 36 is rejected by IR pointer tracing.

The source-derived methods in these two wrappers were separately executed
in four-vCPU KVM: the full target passed 19 calls and 13 map checks in
`results/kfifo-binding-x86-v5-wide3-20261002/`; the short target loaded
through the stock verifier but its ninth two-byte write changed an adjacent
guard byte in `results/kfifo-binding-x86-v6-wide-short-20261002/`. The IR
extractor itself is a host-side analysis, not a guest execution.

The experiment does not prove that the callee respects its size argument.
Its API contract must say that argument is an upper bound in bytes; the
original `__kfifo_init` source is the semantic oracle here. Nonconstant
size, multiple matching calls, unexpected pointer provenance and unknown
element width fail closed. This small call-site analysis is evidence that
the byte bound can be transported through IR and DWARF for this case, not
an automatic ownership or whole-kernel componentizer.
