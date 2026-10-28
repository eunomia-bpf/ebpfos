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
