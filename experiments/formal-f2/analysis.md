# F2: rollback, transfer and mixed trust

The theory is merged on main in `053335ebe3`. `make formal` passes.
The full `make test LIT_JOBS=8` passes with the default Python interpreter:
1,554 host tests pass, five skip for unavailable prepared inputs, and 48 are
outside the host selection. All 346 supported lit cases pass; 201 remain
unsupported. Raw output is `results/formal-f2-accepted/make-test.log`.

The accepted Lean sources also build inside a real KVM guest with Lean 4.19.0.
Raw proof and compiler output is under `results/formal-f2-checked/proof/`;
`formal-build.log.gz` records the build and `launch.rc.gz` its zero status.
The reusable runtime and exact source archive are under `/workspaces/formal-inputs`;
`config.json` records the guest recipe. Earlier invalidated recipe output remains under `results/formal-f2/` and
`results/formal-f2-accepted/`. The corrected run executes Lean proof checking,
not a kernel replacement.

`Capabilities.lean` makes retained rollback code an invariant of checkpoint
ownership. A checkpoint protects only programs saved at affected keys. After
any allowed history, quiescence permits an actual return step, preserving
current heap data and unrelated bindings. Complete saved configurations leave
required entries runnable. The system theorem also requires dependency
consumers to release affected keys. Releasing retained code makes return
impossible in the checked model; the corresponding theorem states this limit.

The controller bounds scheduled work after boundaries, not scheduler fairness
or termination of arbitrary source code. Transfer now permits arbitrary changes
to an added private field while retaining the old abstract trace. Mixed-trust
proofs remove the assumption for a newly verified component and require an
explicit environment contract for whole-system safety. A checked counterexample
shows why verification of one component cannot constrain an arbitrary native
writer. General Linux execution, compiler and weak-memory bridges remain F3
instance obligations, not hidden premises discharged by these proofs.

Correction: the original F2 guest recipe ran Make above the prefixed project
and did not invoke Lake. Its zero status is invalidated as proof-build evidence.
The retained source archive was rerun successfully in `results/formal-f2-checked/`
with `/proof/formal` as the working directory. The wrong-directory output is
preserved. F1 used a root archive and its original actual Lake build is valid.
See `docs/lessons/guest-image-without-build-tools.md`.
