# Component Model, eBPF, And Assembly-Leaf Audit

Timestamp: 2026-08-15T14:44:04-07:00

## Questions

1. Is eBPFOS materially similar to the WebAssembly Component Model?
2. Is eBPF necessary, and which part of the design should depend on it?
3. Can the NativeBPF, ReverseSim, KOperation, or `native_lab` paths in the
   neighboring `bpf-benchmark` repository handle source assembly that canonical
   eBPF cannot express?

## Sources checked

Primary external sources:

- [WebAssembly Component Model MVP explainer](https://github.com/WebAssembly/component-model/blob/main/design/mvp/Explainer.md),
  including typed imports/exports, `own`/`borrow` resource handles, canonical
  `lift`/`lower`, and component invariants;
- [Canonical ABI](https://github.com/WebAssembly/component-model/blob/main/design/mvp/CanonicalABI.md);
- [Component Model concurrency explainer](https://github.com/WebAssembly/component-model/blob/main/design/mvp/Concurrency.md),
  including tasks, async effects, backpressure, borrowing, and cancellation;
- [Linux eBPF verifier documentation](https://docs.kernel.org/bpf/verifier.html);
- [standardized BPF instruction set](https://docs.kernel.org/bpf/standardization/instruction-set.html);
- [Linux BPF design Q&A](https://docs.kernel.org/bpf/bpf_design_QA.html);
- [LLVM code generator and BPF backend documentation](https://llvm.org/docs/CodeGenerator.html).

Local implementation sources:

- `bpf-benchmark/docs/nativebpf_idea.md`;
- `bpf-benchmark/native-sim/README.md`;
- `bpf-benchmark/native-sim/x86/native_lab/README.md`;
- the KOperation verifier, x86/arm64 JIT, LLVM selector, and descriptor sources
  audited at neighboring repository commit
  `5b130b6ec8c44006fd7768acb7b2c8b506ea038b`.

Search phrases included `WebAssembly component model canonical ABI resource
handle live update`, `component model concurrency backpressure`, `Linux BPF
verifier JIT instruction set`, and `LLVM BPF backend`. External facts were
accepted only from the official specifications or project documentation.

## Result: relation to the WebAssembly Component Model

The useful analogy is **a Component Model for a live operating system**.
eBPFOS should absorb:

- typed imports and exports;
- implementation-neutral interface values;
- owned and borrowed resource handles rather than cross-component raw
  pointers;
- canonical adapters between an interface type and a concrete representation;
- compositional linking and explicit async/blocking effects.

The WebAssembly model does not supply the load-bearing live-OS semantics:

- a resource identity that remains stable after the provider instance dies;
- migration between different concrete state schemas;
- an epoch boundary for already-admitted calls;
- authority non-amplification during replacement;
- exact delta capture, fault containment, rollback, and old-provider
  reclamation;
- refinement of a concurrent, hardware-facing OS graph while an unmodified
  application keeps running.

Thus the component interface ideas are prior art and should be credited. The
research delta is the temporal replacement semantics and the Linux-to-new-OS
handoff, not the existence of typed component interfaces.

## Result: whether eBPF is necessary

eBPF is not a premise of the mathematical replacement theorem. The theorem
should quantify over any implementation satisfying the same contract,
capability, state, concurrency, and trace-refinement obligations.

For the implementation, eBPF is presently the shortest credible path. Linux
already has an in-kernel loader, independent load-time abstract interpreter,
portable ISA, LLVM backend, JITs, object format, maps, lifetime machinery, and
production tooling. Replacing it with WASM or native proof-carrying code would
require building these facilities before the first live Linux-object handoff.

Stock Linux eBPF is still insufficient as the terminal runtime. Its verifier,
JIT, maps, and metadata are Linux C, and it has no component contract, schema
migration, authority manifest, or epoch protocol. The correct direction is to
make canonical eBPF the component representation while moving its minimal
machine implementation into the non-C successor substrate.

## Result: normal compiler path

The user requirement fixes the main route as:

```text
ordinary restricted C or Rust
  -> component contract/state/capability/effect passes
  -> LLVM IR
  -> ordinary LLVM BPF backend
  -> canonical eBPF component package
```

`clang -target bpf` is the last code-generation stage, not an automatic OS
componentizer. It cannot infer the application-visible abstract state or a
correct migration from arbitrary Linux C, and it does not turn raw pointers,
implicit globals, locks, blocking, per-CPU state, MMIO, DMA, callbacks, or
inline assembly into declared capabilities and effects.

## Result: assembly compatibility

KOperation is the only neighboring mechanism with the right structural shape:

1. the verifier expands a pseudo operation into canonical eBPF semantics;
2. it verifies that expansion normally;
3. a JIT may replace the operation with an architecture-specific native leaf;
4. without a JIT, the verified canonical expansion remains executable.

However, the current KOperation implementation trusts the descriptor author to
make the proof expansion and native emitter equivalent. ReverseSim is not yet a
faithful, kernel-bound proof of arbitrary native code: several helpers are
modeled as zero or no-op, proof artifacts are loaded separately from native
blobs, and no machine-checked equivalence binds the two.

The `native_lab` path must not be imported. It uploads mutable raw blobs through
debugfs, gives the verifier an unrelated proof sequence, discloses or patches
kernel addresses, and explicitly has no verifier protection. It remains a
performance oracle and negative test only.

The safe eBPFOS integration is a bounded leaf registry:

```text
typed leaf ID + scalar operands
  -> canonical eBPF proof expansion
  -> fixed x86/arm64 emitter
  -> declared input/output/clobber/effect and CPU-feature manifest
  -> semantic hash and equivalence proof or translation validation
```

Initially only pure scalar leaves with no pointer, memory, helper, state,
object, or policy ownership are admissible. Opaque assembly, raw blob upload,
user-selected relocation targets, `-march=native`, whole-function native
replacement, and unknown-helper fallback are rejected.

## Decisive first experiment

Replace one pure checksum expression in an otherwise canonical file V2 eBPF
provider with a typed rotate or popcount leaf. Compare:

- JIT-off execution of the canonical proof expansion;
- x86 or arm64 JIT execution of the fixed native leaf;
- the original portable eBPF expression.

Randomized inputs, the V1-to-V2 migration, and the full byte oracle must agree.
Unknown IDs/versions, pointer operands, missing CPU features, bad clobbers, and
an intentionally corrupted emitter must be rejected. This experiment validates
the assembly escape hatch without changing the normal C/Rust-to-eBPF component
path or weakening provider isolation.

## Claim consequences

- Do not claim that eBPF itself is the new component model.
- Do claim that eBPF is the strategically necessary bootstrap/execution format
  for the lowest-engineering Linux migration path.
- Do not claim NativeBPF currently proves raw assembly safe.
- Assembly compatibility is a bounded primitive concern; it is not a second OS
  implementation format and cannot preserve Linux C through the back door.
