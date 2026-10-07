# IR-level local BTF linkage (2026-10-02)

LLVM 18.1.3 leaves a function's `DISubprogram` global after the entry-root
pass makes its IR definition local. The previous diagnostic changed textual
IR after the pass. `entry_root/pass.cpp` now creates a local debug subprogram
and uses LLVM's metadata mapper to move the function's debug locations and
variables with it. The source function body and BPF instructions are untouched.
The replay build scripts use the pass output directly; the text helper was
removed.

With `P_ROOT_INTERNALIZE_TARGET=1`, both saved source closures pass `opt
-passes=p-entry-root,verify`, disassemble without invalid-debug warnings,
and emit exactly the same BPF disassembly as the prior text-edited objects.
The BTF FUNC records also match: `hrtimer_active` id 43, proto 42, static
linkage 0; `xfrm_policy_lookup_inexact_addr` id 61, proto 48, static linkage
0. Raw IR, objects, disassembly comparisons, BTF reader output, initramfs and
full guest logs are under `results/p-ir-debug-linkage-20261002/`.

The objects were then loaded in real four-vCPU KVM on the same image (SHA-256
`e2f872422404b6d95ef3100eb14158de5711013e5cd8c0ac3fd77316e10bd04a`).
The stock verifier again rejected timer at nested `base` access (`R2 invalid
mem access 'scalar'`, 11 processed instructions) and xfrm at its source retry
loop (`infinite loop detected at insn 95`, 40 processed instructions). Both
QEMU runs reached `F_GUEST_END` with the expected debug-exit code 1. No
program was admitted or executed, and no takeover occurred. Arena compat
safety is isolation, not verification.

This fixes the generic IR/BTF linkage mismatch for the diagnostic entry
roots. Live typed object bindings and a verifier-acceptable treatment of
the unchanged source retry loop remain open. The fixed 139-candidate
whole-tree table was not rerun: 35 BPF ELFs, zero admissions and takeovers.
