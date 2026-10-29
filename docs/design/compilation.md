# Compilation: unlowerable functions

A function the compiler cannot fully lower stays native as a whole and stays in place. Its callers still compile, and they call it across the native boundary like any other native callee. Each such function is counted in the declared native set. This avoids adding a call per site, which would violate P6 (performance close to native). The rule covers:
- **Inline assembly:** the compiler carries each inline `asm` statement into the eBPF program as its native x86 instruction bytes. Its operands are bound to the JIT's fixed register mapping, and its patch-site records (alternatives, jump labels, exception tables) are kept. The JIT emits the bytes unchanged. Such a program is in the trusted tier. A KOperation is needed only for the verified tier, and new KOperation work stays deferred. Functions written in assembly source files stay native.
- **`%gs` per-CPU assembly:** use the ordered routes below.

Indirect calls use the field-typed rule below; an open target set alone does not force native retention.

## Stack frames and calling convention

- **Frames over 512 bytes.** The compiler uses LLVM's configurable BPF frame limit, defaulting to the 32 KiB range of BPF stack offsets. On x86-64 with the JIT always enabled, `CONFIG_BPF_STACK_SHIFT` sets the verifier and JIT budget from 512 bytes through 8 KiB, defaulting to 8 KiB. Both individual frames and the combined BPF call stack obey that budget. Large locals stay on the native stack with their source layout.
- **The x86 calling convention.** Native callers can pass six register arguments and aggregates by value. The LLVM BPF backend, the x86 JIT and the verifier gain a sixth argument register and aggregate arguments and returns, so a compiled function keeps the original ABI at its entry.
- Until the calling convention support lands, functions using its unsupported forms stay native as a whole and their callers compile against them.

## Indirect calls stay indirect calls

- **The call is kept.** An indirect call through a function-pointer field is not rewritten into a dispatch over its targets, and it does not go through a native dispatcher. LLVM's BPF backend emits it as BPF's indirect call (`callx`).
- **The JIT** emits exactly the indirect call the native kernel emits for that site, a plain `call *%reg` in this configuration, with no added instruction.
- **The verifier** accepts `callx` when the pointer was loaded from a field whose BTF type is a function prototype. At load time it checks the argument registers against that prototype and types the result from it.
- **Nothing is added at run time.** The target is whatever the original call would reach: native code, a linked version, or a staged native version.
- This implements [option C](verifier-scope.md). Closed target sets need not be enumerated for the call to compile.

## Per-CPU `%gs` accesses

In order:

1. Use an existing per-CPU KOperation. These are single instructions emitted inline.
2. Otherwise use stock BPF's per-CPU pointer path (`bpf_this_cpu_ptr` with typed per-CPU BTF pointers). The JIT inlines it to the same `%gs`-relative address computation, so no call is added.
3. Otherwise the whole function stays native, in place, and its callers compile against it.

No new KOperation is written. The same whole-function rule applies to every other assembly instruction that has no KOperation (CLI, STI, PUSH, POP and so on).

## Implemented ABI subset

The INTEGER calling convention preserves six native argument registers, stack
arguments, by-value records and results in R0 and, when occupied, R3. Logical
BTF retains the original source types; padding alone does not create a result
register. The sixth argument uses BPF register 12, mapped directly to x86 R9.
MEMORY results use the original caller-owned hidden result buffer. Verification
keeps local, incoming, outgoing and result areas distinct; the complete scalar
output and each pointer result word are checked at global return.

Pointer record arguments retain their nonnull, span, address-space and access
contracts. Independently verified globals can return pointer fields backed by
checked permanent native read-only storage, in registers or a hidden buffer.
Native kfunc/callx record results get nullable untrusted field types from the
prototype, with no inferred ownership or stable lifetime. Their probe reads
record option A; indirect calls also record option C. These weaker fields
cannot satisfy a permanent read-only global-result contract.

The production LLVM BPF target and native BTF encoder preserve the x86 storage
layout. Entry links bind these globals directly at native symbols, without an
executable ABI adapter. Scalar tracing trampolines remain excluded from native
stack and MEMORY-result layouts. SSE values and unsupported field contracts
remain whole native functions. The [C4 results](../../experiments/p-compiler/results.csv)
are focused ABI evidence, not a Linux-source admission count; WK owns the
milestone whole-image census.
