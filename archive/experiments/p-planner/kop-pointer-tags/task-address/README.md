# Typed current pointer and numeric address uses

The source IR represents a current-task read as an integer. Its lowering
returns a verifier-typed task pointer, even across `ptrtoint`. Consequently,
source owner-flag OR operations fail as bitwise operations on pointers.

`lowerCurrentTaskAddressUses` in `x86_ir_pass.cpp` sends direct 64-bit numeric
uses to stock helper 35 (`bpf_get_current_task`). Pointer uses retain helper
158 or the existing bound current-task KOperation. ADD/SUB offsets keep that
typed value. These helpers return the same current task; no kernel operation
or verifier analysis is added. The existing opcode classification and source
global check determine which read this rule can lower.

## Reproduce the bounded execution check

Build the P plugin with the repository's LLVM toolchain, then run:

```sh
clang++ -fPIC -shared -O2 tools/componentizer/plan/x86_ir_pass.cpp \
  -o results/task-address-p.so $(llvm-config --cxxflags --ldflags --libs core passes)
python3 experiments/p-planner/kop-pointer-tags/test_task_address.py \
  --plugin results/task-address-p.so
sh archive/experiments/p-planner/kop-pointer-tags/task-address/run-kvm.sh \
  results/task-address-kvm IMAGE_WITH_CURRENT_TASK_KOP results/task-address-p.so
```

The image needs the existing current-task descriptor and syscall test-run
support. The script reads its BTF IDs and PID field offset. It builds a source
fixture with one current-task GS read, lowers it through each recipe, and
loads both programs with the stock verifier. The guest compares numeric
address/tag results with the typed read and reads the executing thread's PID
through that pointer. Masks 1, 3 and 7 run 16 rounds on each of four vCPUs for
both programs: **384 executions**. JIT inspection distinguishes the bound GS
load from the helper fallback.

The fixture is synthetic and privileged. Its saved pointer bits provide a
semantic comparison, not a pointer-recovery interface for source code. It
does not execute mutex or rwsem bodies or substitute BusyBox functions.

Final raw execution evidence is under
`results/q-task-address-20261005/fixture-kvm-final/`; the plugin SHA-256 is
`98902cd0ce88e96ec03f0b3f735d9f1a0cccf78bfd2d2b61d98caf3c8e6dc072`.
The reused image SHA-256 is
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
built with Clang/LLVM 18.1.3 and the stock verifier plus the L1 KOperation
substrate. Both admissions, all CPU/mask comparisons and QEMU exit passed.
The IR regression also checks that another global is unchanged and ordinary
pointer offsets retain their typed representation.

Canonical and paired source results are recorded in [../STATUS.md](../../../../../experiments/p-planner/kop-pointer-tags/STATUS.md).
