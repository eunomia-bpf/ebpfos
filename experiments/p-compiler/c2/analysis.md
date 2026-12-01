C2 is complete. The production compiler keeps indirect calls and records option
C automatically, without a target set, dispatcher, native stub or opt-in
module marker. Upstream LLVM 18.1.3 emits callx; the existing kernel field-BTF
verifier and x86 JIT supply its load-time typing and plain indirect call.
Fresh x86 source IR passes through the production lowering and code generator,
then runs in KVM with the retained kernel implementing callx at
`cfbe8e6e558e593721a49db18e19010ff086f2c4`. All fourteen load expectations pass,
including five refused invalid calls; execution matches 4,096 native results
and completes 64 pointer cases. Each admitted callx has one plain
register-indirect machine call. The full `make test` run passes 1,553 host tests
and 346 compiler tests, with five host skips and 201 unsupported compiler cases.
The initial focused lit invocation failed to expand an environment variable;
an explicit plugin substitution fixes it. Raw output is in `results/p-c2/`,
with [config](config.json) and the [workstream CSV](../results.csv). This establishes
the compiler and execution rule, not a new Linux-function admission total or a
whole-image count of static member verification; WK owns the milestone census.
