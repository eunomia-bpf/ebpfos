# Assembly and call diagnostics

Rules: [AGENTS.md](../../../AGENTS.md), [design](../../../docs/design.md).
The native import, dispatch and arena pipeline was removed. Its former
interface and measurements are [history](../../../archive/history/toolchain-before-end-state/indirect/README.md).

Retained C++ support comprises LLVM MC module-assembly inspection
(`module_asm.cpp`) and runtime-constant instruction lowering
(`runtime_constants.h`), used by the instruction lifter. Host regressions
cover module assembly, register-saving stack-call wrappers and runtime
constants:

```sh
python3 tools/componentizer/indirect/test-module-asm.py --help
python3 tools/componentizer/indirect/test-stack-calls.py --help
python3 tools/componentizer/indirect/test-runtime-constants.py --help
```

These tests check compilation and instruction semantics; they do not establish
stock-verifier admission or execution of a complete component. A closure test
must compile every possible target, link them in the caller's checked context,
and execute in KVM against native Linux run separately. No unresolved target
may fall back to native code.
