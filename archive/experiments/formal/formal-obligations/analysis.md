# Pointer allocation and x86 ordering: completed

The core definitions and proofs are merged and pushed in
`132a073ce455cc219930d6eb73fe6254238accf4`. The concrete native instance,
joined stop/publication proof, code map and paper are merged and pushed in
`571954e53314b3229fafb1e3a328a9e4b8ade942`. This closes the requested
follow-up for the supported native arena and normal x86-TSO models.
Compiler and JIT correctness were not taken on.

## Checked results

`Core/NativeArena.lean` proves successful native bump allocation, capacity,
non-null word addresses, 64-bit address fit, disjoint allocations, explicit
zero initialization, the older-memory frame and exact allocation failure.
The initial reserved native range is an ownership/lifetime contract; no
allocator result or destination representation is supplied as an axiom.

`Core/NativePointer.lean` maps finite object/field/interior/one-past references
to actual 64-bit addresses, with NULL and a guard word per object. It proves
injective encodings, alias equality and the concrete forwarding scan.
`Core/PointerTransfer.lean` executes current-heap loads and stores, proves
arbitrary finite typed graph conversion with cycles and shared targets,
rewrites roots, derives destination defaults and older-memory frames from
allocation/fill/copy, and proves direct reads, stores and pointer following.
Return copies current data into retained original storage without allocation.
`Instances/PluginHost/NativeGraph.lean` discharges the concrete source/extended
layouts and scalar/pointer field kinds and derives their prepare result.

`Core/X86TSO.lean` includes FIFO buffers, newest-own-store forwarding,
asynchronous head flushes, fences, atomic locked exchanges and the relaxed
store-buffering behavior. `X86Stop.machine_step/history/all_drained` connects
locked stopped acknowledgments to actual TSO steps and drained buffers.
`TSOPublication.machine_history/completion` embeds publication in TSO and
derives global visibility of all payload stores from the final private
marker observed by a drained CPU. The leader cannot infer visibility merely
from forwarding its own marker. `X86Switch.stopped_publication` starts with
the actual stopped memory and pending stores, rather than discarding them.
`publication_exact` derives the requested patch. Architectural serialization
refreshes all participating instruction views. `switch_linearizability`
preserves invocation/response and operation/direct-call observations in the
atomic specification, with each operation wholly before or after publication.

Every new paper theorem names its checked Lean declaration. The eBPFOS map
names stop_machine acknowledgments, text-poke publication, sync_core and
entry_commit, and distinguishes the portable graph mover from product
retained-field conversion. The paper cites the normal operational rules in
Section 3.1 of the primary x86-TSO definition; this was architectural source
reading, not a new related-work search or another RELWORK round.

## Execution and recovery

`make formal` passes with `lake build --wfail`. The core-only KVM build is
under `results/formal-obligations-core/proof/`. The final proofs and both
native examples pass in the same real KVM run under
`results/formal-obligations-final/proof/`: formal=0, graph=0, switch=0.
The native graph example covers allocations, cyclic next pointers, aliases,
NULL/interior/one-past roots, private defaults, unchanged older data,
allocation failure and current-data return after exhausting the arena. It
executes 8128 allocated objects across its finite cases. The native switch
example uses parked POSIX threads, release/acquire completion, CPUID and
ordinary direct calls across repeated upgrade and return. No forwarding or
version test is inserted in the ordinary native methods. These executions
are finite native/trusted evidence, not proofs of compilation or kernel
instruction encoding.

The full root `make test` initially failed: nine field-certificate setup
errors overlapped this workstream's still-changing Lean modules, and two AOT cases
failed in another workstream's unfinished code. All eleven affected tests pass on
retry after stabilization. The compiler prerequisite then passes through
`make test --old-file=host-test LIT_JOBS=8`. The original host results,
complete affected-case retry and compiler remainder are preserved under
`results/formal-obligations-core/host/`. This is a recovered full repository
suite, not a claim of one uninterrupted successful invocation.

The initial combined guest's paper status was 2 because its older TeX cache
lacked cmr8.pfb and guest DNS could not fetch it. Host PDF builds pass. The
first paper-only retry packaged the warm font cache but omitted GNU make's
ELF loader/libc previously supplied by the Lean runtime; its status was 127.
Both raw failures remain under `results/formal-obligations-final/proof/`
and `results/formal-obligations-paper-cache/paper/`. The repaired independent
paper input bundle includes the current warm cache and explicit make runtime.
The current paper then builds in real KVM with status zero under
`results/formal-obligations-paper-complete/paper/`. No proof/native test was
replayed to repair paper-only dependencies.

## Supported scope and reproduction

The root set and pointer field schema describe the complete owned graph;
backing memory is already reserved and live. Numeric observations of moved
addresses, pointer arithmetic crossing reordered fields, hidden roots,
premature frees and arbitrary libc/slab implementations are not proved.
Direct-load proofs cover valid aligned fields, not dereferencing one-past
values. The ordering model covers normal coherent aligned atomic locations
and architectural instruction serialization, not MMIO, non-temporal stores,
mixed-size tearing or the full Linux memory model. Original global boundaries,
participant coverage, resident code and native/trusted contracts remain
explicit. Actual patch-byte encodings, compiler and JIT correctness remain
outside this follow-up.

`core-config.json` records the first proof build. `config.json` records the
full current proof/paper/native guest input recipe, using the repaired TeX
cache. `paper-config.json` records the successful independent paper recipe.
Source inputs are a tar archive with `formal/` as its root, excluding `.lake`
and generated outputs. Native programs build with the example Makefile,
`OUT=/var/tmp/formal-obligations` and
`CFLAGS='-O2 -std=c11 -Wall -Wextra -Werror -static'`. The TeX runtime packages
the Tectonic binary and the cache populated by the current successful host
paper build; the independent make runtime contains its ELF loader and libc.
Reusable archives remain under `/workspaces/formal-inputs`; raw output is
untracked, and the extracted verdicts are in `results.csv`.
