# Compilation: unlowerable functions

A function the LLVM BPF backend or the JIT cannot emit stays native as a whole and stays in place. Its callers still compile, and they call it across the native boundary like any other native callee. Each such function is counted in the declared native set. This avoids adding a call per site, which would violate P6 (performance close to native). Assembly:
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
3. Otherwise the access stays inline assembly, carried as native bytes in the trusted tier (above).

No new KOperation is written. Every other inline assembly instruction that has no KOperation (CLI, STI, PUSH, POP and so on) is carried the same way, as native bytes in the trusted tier.

## Implemented ABI subset

The October 28 INTEGER record-result rule supports x86-64 C records up to
16 bytes from compiled globals, native kfuncs and field-typed indirect calls.
It preserves logical BTF record types and the frontend's existing integer
results in R0 and, when occupied, R3. Each result word has unknown scalar bits,
with no pointer capability or inferred field/boolean range. Padding alone does
not create a return register. Pointer-bearing records and SSE values remain outside the scalar-record rule.
Integer MEMORY results use a caller-owned hidden result buffer; ordinary global
verification requires the complete scalar output before returning its address.
The sixth native argument uses BPF register 12, mapped directly to x86 R9.
Native stack arguments, integer by-value records and hidden result buffers now
use ordinary global contracts and the original native stack layout. The existing
entry link binds these globals directly at native symbols, with the same logical
BTF value types and no executable ABI adapter. The verifier
keeps local, incoming, outgoing and result areas distinct. Native kfunc/callx
boundaries with stack-passed values and pointer-bearing value contracts remain
C4 work; these focused executions are not a Linux-source admission claim.
