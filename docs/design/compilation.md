# Compilation: unlowerable functions

A function the compiler cannot fully lower stays native as a whole and stays in place. Its callers still compile, and they call it across the native boundary like any other native callee. Each such function is counted in the declared native set. This avoids adding a call per site, which would violate P6 (performance close to native). The rule covers:
- **Assembly with no existing KOperation:** CLI, STI, PUSH, POP and similar. Translating these into KOperations is deferred (operator, 2026-10-12).
- **`%gs` per-CPU assembly:** the existing per-CPU KOperations are used where they apply. They are single instructions emitted inline by the JIT. Where they do not apply, the function stays native.
- **Indirect calls whose target set is not closed:** these follow option C. The call goes to native code typed by the field prototype, and the call that was already there is the only call.

## Stack frames and calling convention (supplement, 2026-10-27)

- **Frames over 512 bytes (37 functions).** The LLVM BPF backend, the JIT and the verifier get a larger, configurable frame limit. Large locals stay on the stack with their source layout.
- **The x86 calling convention (33 functions).** Native callers can pass six register arguments and aggregates by value. The LLVM BPF backend, the x86 JIT and the verifier gain a sixth argument register and aggregate arguments and returns, so a compiled function keeps the original ABI at its entry.
- Until these land, such functions stay native as a whole and their callers compile against them.

## Indirect calls stay indirect calls (supplement, 2026-10-27)

Operator: "BPF 程序本身不支持跳到一个任意地址去调用, 那我们就让它支持这样, 运行时不需要任何额外的检查 … 就等于是原本的调用一样的".

- **The call is kept.** An indirect call through a function-pointer field is not rewritten into a dispatch over its targets, and it does not go through a native dispatcher. LLVM's BPF backend emits it as BPF's indirect call (`callx`).
- **The JIT** emits exactly the indirect call the native kernel emits for that site, a plain `call *%reg` in this configuration, with no added instruction.
- **The verifier** accepts `callx` when the pointer was loaded from a field whose BTF type is a function prototype. At load time it checks the argument registers against that prototype and types the result from it.
- **Nothing is added at run time.** The target is whatever the original call would reach: native code, a linked version, or a staged native version.
- This replaces the native dispatcher described for option C in [verifier-scope.md](verifier-scope.md). Closed target sets no longer need to be enumerated for the call to compile.

**Per-CPU `%gs` accesses (supplement, 2026-10-27).** In order:
1. Use an existing per-CPU KOperation. These are single instructions emitted inline.
2. Otherwise use stock BPF's per-CPU pointer path (`bpf_this_cpu_ptr` with typed per-CPU BTF pointers). The JIT inlines it to the same `%gs`-relative address computation, so no call is added.
3. Otherwise the whole function stays native, in place, and its callers compile against it.

No new KOperation is written. The same whole-function rule applies to every other assembly instruction that has no KOperation (CLI, STI, PUSH, POP and so on).
