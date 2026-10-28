# F1: local obligations and composition

F1 is merged on main in `49c5a9f7ac`. `make formal` passes. The full,
unmodified `make test` also passes after installing the declared test
dependencies: 1,553 host tests pass, five require prepared inputs and are
skipped; the lit run passes all 346 supported cases, with 201 unsupported cases
left explicit. An earlier completed command used the workspace test
interpreter; the later default-interpreter command is retained in
`results/formal-f1-accepted/make-test.log`.

The current Lean project also builds with `make formal` in a real KVM guest.
Its compiler identity is Lean 4.19.0. Raw output is under
`results/formal-f1-accepted/`; the exact guest build output is
`proof/formal-build.log.gz`, with the compiler output in
`proof/lean-version.txt.gz`. Earlier development guest builds are retained
under `results/formal-f1/`, `results/formal-f1-final/`,
`results/formal-f1-admission/` and `results/formal-f1-composition/`.
The reusable runtime and source bundles remain under `/workspaces/formal-inputs`.
The configuration is `config.json`; the lane extract is `formal/results.csv`.

The code adds local own/peer representation obligations and the
identical-or-independent effect alternative. Existing pairs are reused when
a new version is admitted. A new version must establish its representation
invariant on current data; future versions are not silently assumed valid in
the initial state. Finite and infinite execution results preserve the active
representations, fixed operation configurations and scope-projected traces.
The staged theorem connects actual operations, dependency leases and atomic
switch histories through one table. The resource-parametric theorem separates
the composition argument from physical shared memory.

There are no project axioms or placeholder proofs in these results. This KVM
run checks Lean compilation and proof checking. It does not execute an eBPFOS
component replacement and is not a kernel source-to-model or weak-memory proof.
Those instance obligations remain separate.

## Object lifetime extension

The extension is merged on main in `7ef9a1e04c`. `Core/Objects.lean` adds
creation, retained method/layout descriptors, reference transfer and release,
and final destruction. It derives creation quiescence from the active-call
invariant, rather than requiring a new allocation-time stack scan. Existing
objects keep their table and layout across caller-view changes; their code
stays resident, and active calls prevent destruction after external references
are released. Typed histories require certificates only for newly allocated
objects and prove that every selected method expects its retained layout.

Finite and infinite versions of the scoped local-to-global theorem cover these
lifetimes. `Core/ObjectSystem.lean` couples them to dependency leases through
one binding store. Fresh objects cannot already have active dependents; this
is derived from the registry invariant. Physical allocation, field initialization
and stale native pointers are not magically proved by method-table lifetime.
They retain the explicitly stated native/verified interface obligations.

`make formal` and the full `make test LIT_JOBS=8` pass. The latter passes 1,560
host tests, with five prepared-input skips and 57 tests outside the host
selection. All 346 supported lit cases pass; 201 remain unsupported. Raw output
is `results/formal-objects-theory-layouts/make-test.log`. The complete updated
Lean project builds in real KVM with the actual Lake command, recorded in
`results/formal-objects-theory-layouts/proof/formal-build.log.gz`. The source
archive is retained under `/workspaces/formal-inputs`, named by
`object-config.json`. Earlier incremental guest builds remain under
`results/formal-objects-theory/` and `results/formal-objects-theory-accepted/`.
This is guest proof compilation, not execution of a kernel allocator.
