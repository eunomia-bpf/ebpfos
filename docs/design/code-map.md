# Code map

Owners are the five standing lanes. Each function has one implementation, in the module listed here. Paths describe the present checkout. Delivery work is in
[implementation.md](../implementation.md); directory moves are not a design
change.

| Area | Current location | Owner |
|---|---|---|
| Entry links, generations and retirement | `kernel/kernel/ebpfos/function_entries.c` and `function_contract.h` | LINK |
| Cgroup and object selection | `kernel/kernel/ebpfos/views.c` | LINK |
| Existing KOperations | `kernel/kernel/ebpfos/koperation.c` and per-opcode sources | COMPILER |
| Native interfaces and indirect-call support | `kernel/kernel/ebpfos/native_set.c`, `native_inline.c`; callx in the upstream verifier and x86 JIT | COMPILER |
| Compiler driver and passes | `tools/componentizer/`; stage modules, `tests/` and `tests/compiler/` controls | COMPILER |
| Linker library and command | `runtime/{link,native,measure,tests}`, `runtime/link/component_version.c`, `tools/rt.py` | LINK |
| AOT image build and export | `tools/aot/`, `runtime/aot/` | IMAGE |
| Verifier and JIT changes | `kernel/kernel/bpf/`, `kernel/arch/x86/net/` | VERIFIER |
| Evaluation command and libraries | `python3 -m tools.eval`, `tools/eval/whole_image`, `tools/eval/baselines` | MEASURE |
| Guest package | `tools/kvm_guest/` | IMAGE |
| Shared tests | `pytest.ini`, `tests/compiler/`, `docs/testing.md`; `make test`, `make kvm-test` | all lanes |
| Formal semantics and proofs | `formal/`; paper in `formal/paper/` | no lane running |

The compiler exposes one driver; evaluation exposes one command with
subcommands; the linker exposes one library and command on libbpf;
experiments call those libraries. Runtime sources are already grouped into
link, process, native, measure and tests. Compiler-root tests already live in
`tools/componentizer/tests`; stage controls keep their stage paths.

Legacy sources and flat evaluation modules require consumer checks before
moves. Their disposition is tracked in [history](../history/README.md).
Executor-root/handle invocation is superseded for replaced functions, even
where compatibility sources remain in use by historical controls.
