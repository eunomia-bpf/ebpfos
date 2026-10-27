# Compilation: unlowerable functions

A function the compiler cannot fully lower stays native as a whole and stays in place. Its callers still compile, and they call it across the native boundary like any other native callee. Each such function is counted in the declared native set. This avoids adding a call per site, which would violate P6 (performance close to native). The rule covers:
- **Assembly with no existing KOperation:** CLI, STI, PUSH, POP and similar. Translating these into KOperations is deferred (operator, 2026-10-12).
- **`%gs` per-CPU assembly:** the existing per-CPU KOperations are used where they apply. They are single instructions emitted inline by the JIT. Where they do not apply, the function stays native.
- **Indirect calls whose target set is not closed:** these follow option C. The call goes to native code typed by the field prototype, and the call that was already there is the only call.
