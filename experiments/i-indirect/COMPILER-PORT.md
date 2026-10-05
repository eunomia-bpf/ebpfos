# Route compiler port — I / S interface

Lane I is replacing function_route's printed-IR/text-BTF contract recognition
with `route_contracts.cpp`, an LLVM module pass using libbpf's binary BTF API.
The pass accepts `EBPFOS_ROUTE_BTF=<matching vmlinux>` and
`EBPFOS_ROUTE_SYMBOL=<root>` (unset means every defined BTF-backed function).
`ebpfos-route-contracts` reports a JSON object keyed by source function, with
`signature`, `output`, `identity`, `field`, `refinements`, and `tagged` fields.
`ebpfos-route-stage-field` stages a recognized field's writes as actual LLVM
calls, preserving debug locations. No textual IR replacement is involved.

I owns that pass and the replacement for the legacy frame-entry/glue compiler.
S owns its new matching-BTF native entry emitter and ABI bridge. Preserve the
native ABI adapter: I's contract recognizer reads the source's LLVM arguments,
not an independently guessed native prototype. The new product path must use
C++ LLVM compiler code; the current `btf_entry.c` emitter can become a C++ LLVM
compiler driver while keeping libbpf's typed BTF declaration API. Do not delete
shared Python callers until their replacements are wired and the pinned cohort
comparison is complete. Python remains appropriate for launching compiler tools
and reporting their results.

Equivalence measurements belong under results/i-route-compiler-20261005/.
The measurement is the unified pinned 1,031-function cohort followed by the
single composed KVM run, with admitted and running counts reported separately.
