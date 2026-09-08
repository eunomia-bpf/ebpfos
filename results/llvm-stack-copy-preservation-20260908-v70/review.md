# Stack-local copies retain upstream LLVM semantics

The production stack-local copy lowering now restores llvm.memcpy, as the
exact non-stack copy lowering already does. Destination alignment comes from
the source alloca and checked constant subobject offset; source operands,
metadata, false volatility and other attributes are retained. Both paths use
one intrinsic-restoration helper. Sidecars keep source extent/alignment facts
but report zero pass-emitted load/store instructions; legacy variants remain
strictly validated for retained artifacts.

All 69 focused tests passed. The copy fixture now uses the production
stack-local lowering, which runs first in the complete pass. The resulting
operation.bin is byte-identical to the operation executed in real four-vCPU KVM
in ../llvm-pointer-copy-execution-20260908-v69/: 254 JIT bytes, copied-pointer
dereferences and integer checks passed. compiler-identity.txt pins both copies;
execution is reused, not relabelled as a new VM run. This closes the earlier
fixture/path qualification, not allocation lifetime or BusyBox admission.

Full v70 image, portals and request generation passed. The source sidecar has
66 stack-copy and 234 non-stack exact-copy contracts. Full BPF object inspection
found no external memcpy/llvm.memcpy symbol. The request contains 1,466
components, 146,403 instructions and 7,085 compiler-call records. No fresh
compiler KVM rejection or full workload gate was repeated. BusyBox remains
execution_ready=0. Independent review found no concrete code blocker; this
is not evidence of publication, reclamation or OSDI acceptance.
