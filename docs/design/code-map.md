# Code map

Paths describe the present checkout. Delivery work is in
[implementation.md](../implementation.md); directory moves are not a design
change.

| Area | Current location | Owner |
|---|---|---|
| Entry links, generations and retirement | `kernel/kernel/ebpfos/function_entries.c` and `function_contract.h` | V |
| Cgroup and object selection | `kernel/kernel/ebpfos/views.c` | V, RT |
| Existing KOperations | `kernel/kernel/ebpfos/koperation.c` and per-opcode sources | P |
| Native interfaces and indirect-call support | `kernel/kernel/ebpfos/native_set.c`, `native_inline.c`; callx in the upstream verifier and x86 JIT | P, CALLX |
| Compiler driver and passes | `tools/componentizer/`; stage modules, `tests/` and `tests/compiler/` controls | P, PCPU |
| Linker library and command | `runtime/{link,native,measure,tests}`, `runtime/link/component_version.c`, `tools/rt.py` | RT |
| Evaluation command and libraries | `python3 -m tools.eval`, `tools/eval/whole_image`, `tools/eval/baselines` | WK, ORGE |
| Guest package | `tools/kvm_guest/` | WK, ORGE |
| Shared tests | `pytest.ini`, `tests/compiler/`, `docs/testing.md`; `make test`, `make kvm-test` | all lanes |
| Formal semantics and proofs | `formal/`; paper in `docs/paper/formal/` | FORMAL |

The compiler exposes one driver; evaluation exposes one command with
subcommands; the linker exposes one library and command on libbpf;
experiments call those libraries. Runtime sources are already grouped into
link, process, native, measure and tests. Compiler-root tests already live in
`tools/componentizer/tests`; stage controls keep their stage paths.

Legacy sources and flat evaluation modules require consumer checks before
moves. Their disposition is tracked in [history](../history/README.md).
Executor-root/handle invocation is superseded for replaced functions, even
where compatibility sources remain in use by historical controls.
