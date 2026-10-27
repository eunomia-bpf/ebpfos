# Compilation: unlowerable functions

A function the compiler cannot fully lower stays native as a whole and stays in place. Its callers still compile, and they call it across the native boundary like any other native callee. Each such function is counted in the declared native set. This avoids adding a call per site, which would violate P6 (performance close to native). The rule covers:
- **Assembly with no existing KOperation:** CLI, STI, PUSH, POP and similar. Translating these into KOperations is deferred (operator, 2026-10-12).
- **`%gs` per-CPU assembly:** the existing per-CPU KOperations are used where they apply. They are single instructions emitted inline by the JIT. Where they do not apply, the function stays native.
- **Indirect calls whose target set is not closed:** these follow option C. The call goes to native code typed by the field prototype, and the call that was already there is the only call.

## Stack frames and calling convention (supplement, 2026-10-27)

- **Frames over 512 bytes (37 functions).** The LLVM BPF backend, the JIT and the verifier get a larger, configurable frame limit. Large locals stay on the stack with their source layout.
- **The x86 calling convention (33 functions).** Native callers can pass six register arguments and aggregates by value. The LLVM BPF backend, the x86 JIT and the verifier gain a sixth argument register and aggregate arguments and returns, so a compiled function keeps the original ABI at its entry.
- Until these land, such functions stay native as a whole and their callers compile against them.
