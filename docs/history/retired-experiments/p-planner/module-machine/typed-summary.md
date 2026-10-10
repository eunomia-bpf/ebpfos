# Typed tracepoint trampoline audit (2026-10-02)

All 240 retained executable assembly sites in U's ten component candidates
are 48 distinct `__SCT__tp_func_*` trampolines. Each symbol has one consistent
LLVM function declaration across P's in-Kbuild inventory. Each declaration
matches the coarse ABI shape of its initial `__traceiter_*` target in the same
build's `vmlinux` BTF: **48/48 symbols, covering 240/240 sites**. Of these,
73 sites across 21 symbols have direct references in the retained non-module
IR. Per-symbol declarations, BTF IDs, and counts are in the untracked raw
report at `results/p-machine-typed-20261002/typed-symbols.tsv`.

Linux's `tracepoint_update_call()` chooses the sole probe when one is
registered and the iterator otherwise; `__static_call_update()` patches the
trampoline and call sites. The initial iterator's type match therefore does
not make it a fixed call target. A component binding still needs the current
tracepoint target, update behavior, enable/RCU context, pointer semantics and
callable admission. **0/240 sites are ready KOperations** from this audit.
This is a static check; no new KVM execution or verifier admission is claimed.

Reproduce with `module_machine_frontier.py` using `--inventory` on the same
in-Kbuild records, `--btf-image` on the matching `vmlinux`, and
`--btf-function-probe` built as documented in the planner README.
