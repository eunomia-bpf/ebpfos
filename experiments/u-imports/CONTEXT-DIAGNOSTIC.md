# Declared preemption analysis — 2026-10-07

This is a compiler diagnostic correction, not an idiom admission or rollout.
Transitional removal remains complete at `a2df0567`; the kernel stays clean
at `e5604910b`. Native caller helpers and lock-wrapper registrations stay
removed. The end-state lock producer/context mapping remains open.

## Observed defect and correction

The retained C++ `u-entry-context` analysis previously treated any external
declaration, assembly call and numeric helper call as effect-free. It could
therefore report a balanced context without examining the actual operation.
It also bypassed a compiled definition named like a stock preemption primitive.

Unresolved callees, callbacks, numeric helper IDs, nonempty assembly and
unrecognized intrinsics now leave the declared-call summary unresolved.
Recognized primitive declarations require the exact void/no-argument signature;
compiled definitions are traversed. Direct aliases resolve to their actual
compiled definitions. Empty compiler barriers and explicitly listed
debug/lifetime/memory intrinsics contribute no declared preemption calls.
The unused return-conditioned balancing analysis is removed.

The output is named `declared_preemption`, explicitly distinguishing it from
a complete hardware/source-context proof. Source counter writes, IRQ state,
CPU affinity and arbitrary machine effects are outside that summary; even a
zero delta cannot grant sleeping permission or prove a lock protocol.
The pass returns `PreservedAnalyses::all()` and never emits or balances calls.

## Source diagnostics and host checks

Original bodies come from saved matching LLVM IR
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. Only these three roots
were extracted: callees remain declarations, so this is deliberately **not**
a closed component or a compilation/admission result.

| Actual configured source root | Prior declared-call summary | Corrected summary |
| --- | --- | --- |
| `_raw_spin_lock` | `delta=0 minimum=0` | Unresolved |
| `_raw_spin_unlock` | `delta=0 minimum=0` | Unresolved |
| `mutex_trylock` | Unresolved | Unresolved |

The before-pass, after-pass and verifier-only LLVM bitcode outputs are
byte-identical. All 18 controls preserve their complete normalized input IR;
nine change their diagnostic, including a direct-alias case that now resolves
its actual acquisition. Controls cover missing/opaque/transitive callees,
machine assembly, callbacks, numeric helper calls, unknown intrinsics,
malformed and defined primitive names, unequal exits, recursion and cycles,
as well as balanced, unreleased and underflowing declared calls.

The plugin builds with LLVM18.1.3 and warnings enabled. Retained ELF/program-set
and closure-entrypoint host checks pass, as does the runtime reference model's
100,000-call check. The host's `BPF_PROG_LOAD: Operation not permitted` is
retained as a host diagnostic, **not** counted as admission.

Reproduce the focused controls:

```sh
clang++-18 -O2 -Wall -Wextra -Wno-unused-parameter -fPIC -shared \
  $(llvm-config-18 --cxxflags) -std=c++17 \
  tools/componentizer/imports/entry_context.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core passes) \
  -Wl,-z,defs -o /tmp/entry-context.so
python3 tools/componentizer/imports/test_entry_context.py \
  --plugin /tmp/entry-context.so
```

## Measured change

Two misleading real lock-body summaries become unresolved; no source instruction
changes. **New compiled/admitted/running credit: 0/0/0.** U's scoped body
totals remain **41/41/41**. M2's published headline remains **59/21,462**;
its join excludes the two inlined queue roots. General locking, allocation,
owned-reference protocols and complete-subsystem switching remain unproven.

Latest execution evidence remains
[the two queue constructors](QUEUE-INIT-CLOSURES.md): 1,024 identical paired
cases in separate four-vCPU KVM arms, with the source bodies inlined into the
verified driver, plus fresh exact-object canonical stock admission. No new
guest run is claimed for this read-only diagnostic correction.

Raw: `results/u-context-diagnostic-20261007.tar.gz`. Cited selected source
bitcode and before/after plugins stay in `.build/u-context-diagnostic/`;
large IR is kept out of results.
The archive has 17 byte-verified files / 26,771 payload bytes, SHA-256
`725f49427993195e679caeaa2b650e49d2466e56a4b4ce46c8e8737e990ef5f7`.
Expanded logs and three identical redundant bitcodes (27,670,644 bytes) are
removed after archive verification; their hashes remain in the report.
The deleted Python producers remain absent: 0/82.
