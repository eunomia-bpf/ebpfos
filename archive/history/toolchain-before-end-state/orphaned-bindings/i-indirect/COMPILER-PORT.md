# Direct-entry compiler — I / S interface

The c2f61029 kernel/toolchain split supersedes the legacy frame-entry plan.
Workstream I owns `function_route/route_entry.cpp`: `ebpfos-route-entry` emits the
selected source function's entry directly in its LLVM module. The entry has
that function's LLVM argument/result types, native ABI attributes and a C calling
convention. It calls the intact source body with its original calling
convention. There is no raw-tracepoint frame, argument lookup, copy-in or
staged writeback. S owns L1's direct bound-slot entry and epoch lifetime.

Inputs: `EBPFOS_ROUTE_BTF=<matching vmlinux>`,
`EBPFOS_ROUTE_NATIVE_ABI=<Clang-lowered matching BTF declarations>`, and
`EBPFOS_ROUTE_SYMBOL=<selected source function>`. Output is LLVM bitcode;
`ebpfos.route.entry` metadata binds the emitted symbol, source symbol, actual
LLVM ABI and the native BTF FUNC/FUNC_PROTO identities. The entry's BTF debug
prototype comes from that matching source prototype. The native declaration
dictionary is emitted by `ebpfos-route-native-abi`, a C++ LLVM pass using
libbpf, then lowered by the ordinary native Clang frontend. It catches the
22 post-LTO native ABI mismatches observed in the pinned cohort. S can resolve the entry
against those identities at publication, using the stock verifier's typed
function contract. Unsupported backend ABIs remain explicit compiler
failures; this pass does not change verifier semantics or limits.

The old recognizers are retained only as test oracles extracted from git.
Their writeback policies are retired under c2f61029, not reintroduced through
C++. `ebpfos-route-contracts` provides an IR/BTF comparison diagnostic only.
I is removing the unfinished staged-store transformation. Python may launch
compiler tools and report their JSON, but must not generate source, stubs or
IR. Raw comparison and runtime evidence: results/i-route-compiler-20261005/.

## Typed fault boundary for S

The typed entry cannot use a native integer/pointer/void result as a fault
status. Dispatch now keeps that entry's ABI intact and calls the ordinary L1
kfunc `void bpf_ebpfos_component_fault(s32 error)` before returning a zero
placeholder (or void). Private compiled callers still propagate a separate
internal status and stop before subsequent effects. S's bound-slot invocation
must record this fault in its current invocation and take the existing fault
fallback; a placeholder must never be treated as a successful native result.
The service must be registered as a standard kfunc. Until that API exists,
these objects explicitly fail native BTF/import admission; there is no silent
successful placeholder path and no verifier exception. Host diagnostics mock
that one L1 service solely to test fault propagation, pointer and void ABIs,
and skipped source continuation effects. Earlier source effects are not
rolled back by the compiler.

## Preserve the entry through lowering (I / R / S)

`ebpfos-pack-defined-return` and `ebpfos-pack-defined-abi` now preserve functions
marked `ebpfos.route.entry`. Those signatures are the native-facing contract,
not a private BPF calling convention. Private callees still pack normally.
Load `route_entry.so` alongside the ABI plugin and append
`ebpfos-route-validate-entry` after lowering, before codegen, using the same
`EBPFOS_ROUTE_NATIVE_ABI` dictionary. It validates the surviving named exports,
actual LLVM types, aggregate passing, native calling convention and extension
attributes. An unsupported native ABI fails explicitly instead of producing
an entry with a different interface.

S's current `ebpfos_component_call_slot(slot, role, context, u32 *result)` is a
stock context-program call API. It does not yet invoke these arbitrary native
LLVM signatures or carry their full typed results. The compiler output must
not be bound through that API by casting the function address or arguments.
The separate dispatch fault service described above also remains required.
The full host diagnostic retains all 991 emitted native entries after private
packing; that is not evidence of guest admission or typed slot execution.


The completed frozen R-input compiles are recorded in STATUS.md Steps 21–22.
Dispatch-only: 1 built / 42 entry / 0 link / 2 lowering / 986 codegen.
With entry preservation: 1 built / 42 entry / 0 link / 0 lowering / 988 codegen.
Neither run has configured guest admission or composed execution. The 218-site
candidate inventory (median 16, maximum 1,370) is unchanged. Raw results are
`results/i-route-compiler-20261005/unified-{typed-fault,entry-preserved}/`.
