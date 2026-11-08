# Source-unreachable exits

LLVM `unreachable` supplies no defined continuation. A source `noreturn`
attribute can remove the final return even when the called native function
has an ordinary returning verifier registration. That can leave BPF ending
in a call, rejected with `last insn is not an exit or jmp` before any body
instructions are checked. A trailing `processed 0 insns (limit ...)` line
does not make this a verifier-budget failure.

The late C++ rule in
[`unreachable_exits.h`](../../../tools/componentizer/component_link/unreachable_exits.h)
materializes only existing source-unreachable endpoints, after optimization
and source analysis. It emits `ret void` or an integer zero for results at
most 64 bits and removes the corresponding LLVM `noreturn` optimization
attributes. It preserves the calls, other instructions, branches, memory
effects, debug locations, types and authority tables. No defined source
execution reaches the added return. Pointer, aggregate, floating-point and
wider return types remain unsupported.

Verifier no-return registration has a different obligation. The rule consults
the declared native set, using the original native identity on ABI adapters.
A real `KF_NORETURN` terminal remains terminal, including through compiled
forwarders. Missing registration, unknown flag aliases, no-return indirect
calls, traps and KOperations also prevent this lowering; no callee contract
is invented. Protection propagates to callers conservatively. The standalone
whole-kernel driver and final subprogram pass use this same rule. It changes
no kernel semantics or budgets and adds no runtime cutoff or NULL check.

The [complete two-function comparison and CSVs](../../archive/experiments/u-imports/unreachable-exits-20261015/analysis.md)
reproduce both original WK objects on their matching L1 image. Both structural
failures clear; `__x64_sys_exit_group` admits, while `do_group_exit` reaches a
nullable-pointer rejection. Actual sorted ELF registration pairs distinguish
their flags 64 from an existing terminal's 131072. Seventeen function-shape
controls and eight registration controls preserve real and unresolved
terminals. A separate native/BPF KVM comparison matches 2,048 private defined
inputs; it executes neither original Linux exit function nor the undefined
edge. This is one scoped admission, with current WK acceptance pending.
