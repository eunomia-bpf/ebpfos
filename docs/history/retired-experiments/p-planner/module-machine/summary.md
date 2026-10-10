# Retained module machine assembly (2026-10-02)

U's root-directory + `lib/` + `kernel/locking/` cut retained 240 executable
module-assembly sites in ten components. P decoded U's
`results/u-imports-machine-ir-ref-37-20261002/module-assembly.tsv` with
`tools/componentizer/plan/module_machine_frontier.py`. All 240 sites (48
exact forms) are x86 `.static_call.text` trampolines: a relative `jmp` to a
`__traceiter_*` function followed by the static-call UD signature. The
defining `__SCT__tp_func_*` symbols have 73 direct references in remaining
non-module IR, spanning 21 symbols. The other 167 sites have no detected
direct reference; this does not prove they are unreachable. Raw classified
sites and counts: `results/p-machine-module-20261002/`.

Linux defines this form in `kernel/arch/x86/include/asm/static_call.h` and
updates its destination through `__static_call_update`; tracepoint updates
use that path in `kernel/kernel/tracepoint.c`. The initial `__traceiter_*`
relocation is therefore not a fixed semantic target. Replacing the machine
bytes with a direct BPF call to that initial target would lose runtime
patching. No verifier-visible proof/simulation pair or bound native emit is
established for these sites, so **0/240 are ready KOperations**. They need a
typed static-call/tracepoint import with update semantics, or a verified
equivalent, before an executable component can consume them.

Reproduce the report with:

```sh
python3 tools/componentizer/plan/module_machine_frontier.py \
  --input results/u-imports-machine-ir-ref-37-20261002/module-assembly.tsv \
  --out results/p-machine-module-20261002
```

This is a static assembly inventory, not a KVM execution, verifier
admission, or whole-program reachability result. U's six BPF ELFs still have
zero programs reaching the stock verifier in its guest run. Arena compat
supplies isolation, not verification.

The follow-up [`typed-summary.md`](typed-summary.md) compares every retained
tracepoint trampoline's LLVM declaration with the same-image BTF prototype of
its initial iterator. It validates coarse ABI shape, not the live update
binding.
