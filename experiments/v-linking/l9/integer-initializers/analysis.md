# Retain callback holders through integer union initializers

Question: does automatic holder discovery preserve a callback initialized
through a union's integer member, without treating untyped numeric storage as
an operations table?

Setup: the existing component reader, Source type reader and operations
analysis. Ordinary Clang/LLVM emits a callable address either as a pointer
initializer or as a pointer-to-integer constant in a union's integer member.
The focused control uses unchanged callback bodies and callable/integer views
of that union. It adds no patchable entries or padding. Its Native executable
runs the ordinary callbacks before discovery.

The old initializer walk follows pointer constants and aggregates, but loses
the function operand of a pointer-to-integer constant. The pointer control
derives an operations holder while the equivalent integer control loses it.
The existing operations analysis now retains a complete pointer-width
conversion at a Source-declared callable cell, reusing that cell's paths for
the final binding and preserving the actual function operand. It makes no
numeric-address guess and decides no compiler, verifier or JIT verdict.

A separate control stores a function address in a plain integer global and
calls it through its original reader. That storage must not become an
operations table merely because its initializer carries a function address.
Its caller still owns the private callback. The callable-field condition
preserves this behavior.

The final guest uses the retained Linux 7.1.8 LINK kernel and a fresh build of
the existing Native module fixture. Its Source version is replayed from the
same configured C unit, with the integer-initializer and scalar-change flags.
The module's linked ELF supplies the actual storage coordinates. The existing
extractor, lowering, storage binder, backend, packager and image loader emit
and publish the selected method. The Native module directly uses its original
operations pointer without an owner-adoption API or patchable callback entry.
The scalar test selects one callback; its peer remains Native.

The shared guest launcher now applies its existing per-view CPU/PTI setup to
all cgroup table-image cases. It reads optional selected-result test data and
checks every target in the emitted manifest, allowing the same control to test
partial field updates as well as its earlier fixture. No product dispatcher
or call-path instruction is added.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous reader, pointer initializer | Pass | `results/autobind-l9/integer-initializers/before-unit.log` |
| Previous reader, equivalent integer initializer | Missing operations holder | Same log |
| Corrected typed initializer and ordinary numeric-storage controls | Pass | `results/autobind-l9/integer-initializers/final-module-unit.log` |
| Existing caller, image packaging and table-use controls | Pass | Same unit log |
| Readonly mapping safety host control | Pass | `results/autobind-l9/integer-initializers/mapping-unit.log` |
| Fresh Source replay against actual Native module storage | Emitted | `results/autobind-l9/integer-initializers/compatible-final-preparation.log` |
| Per-view selected method, unchanged peer method and rollback | Verified eBPF; pass | `results/autobind-l9/integer-initializers/compatible-image-kvm/image/run` |
| Invalid fields and conflicting publication | No workload execution; Native behavior retained | Same guest |
| Existing default selected-result fixture | Pass | `results/autobind-l9/integer-initializers/default-image-kvm/image/run` |

The initial guest used coordinates from a standalone discovery executable
rather than the live module and failed before publication. Those inputs and
raw output remain in `standalone-inputs.zip` and `image-kvm/`. Preparation now
uses the actual module ELF instead of weakening the storage lookup.

Shared, uncommitted compiler work also changed the program-entry convention
while this test was being prepared. An initial packaging assertion and a
direct-root publication failure remain in the raw logs and retained input
archives. The passing preparation uses the committed entry convention and
matching image-manifest convention, retained as inputs with its build recipe;
that unfinished compiler/kernel change is excluded. No repair or successful
validation of the direct-root work is claimed. The existing load-only root is
not published or executed on the Native call path.

Limits: this is a focused fixture, not new execution of original filesystem,
socket, scheduler or workqueue Source paths. The rule recovers a statically
identified complete-width initializer at a callable field; arbitrary arithmetic
and mutable runtime stores supply no exact target here. Missing Source fields
retain their existing obligations. No coverage, census, performance or
full-suite result is claimed. Mutable holders, reused deferred work and complete
L9 binding remain unfinished before L5.

Conclusion: the generic initializer rule restores typed callback holders lost
to integer representation while preserving ordinary numeric-storage callers.
The recovered field publishes verified eBPF through the existing per-view
mapping, preserves its Native peer method, and rolls back. Discovery adds no
ordinary call-path instruction, owner handoff or padding.
