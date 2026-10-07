# Reusable local BTF linkage correction

The timer comparison found that LLVM 18.1.3 can emit a local ELF function
with global BTF FUNC linkage after a closure pass internalizes Linux IR.
The stock verifier then validates the function independently and loses the
entry caller's checked map-value provenance. `local_btf_linkage.py` now
corrects the named function's debug subprogram flag when its IR definition
is internal. It changes no function body, type, or BPF instruction.

The helper reproduced the previous timer metadata byte-for-byte, remained
unchanged on a second application, and rejected a global IR definition.
The timer build now calls the helper instead of carrying a one-function
inline text edit. Its BTF FUNC linkage is static (0), its source `.text`
still matches the global object byte-for-byte, and a repeated four-vCPU KVM
run again accepts `timer->base` before rejecting the nested pointer as
`R2 invalid mem access 'scalar'` after 11 processed instructions.

The saved `xfrm_policy_lookup_inexact_addr` closure already had static BTF
linkage, so the helper left that metadata unchanged. Its local-symbol object
has the same BPF text as the earlier object; a four-vCPU KVM replay again
stops at `infinite loop detected at insn 95` after 40 instructions. Neither
program was admitted or executed. The fixed 139-candidate table remains 35
BPF ELFs, zero admissions and zero takeovers; it was not rerun. Arena compat
provides isolation, not verification.

Raw metadata comparisons and the rejected-global input are under
`results/p-local-btf-20261002/`; the rebuilt timer and xfrm objects and full
guest logs are under `results/p-timer-root-internal-20261002/` and
`results/p-entry-root-local-20261002/`. The helper corrects linkage metadata;
it does not supply a live state root, an arena pointer graph, or a proof of
the source retry loop.

Follow-up: the LLVM entry-root pass now remaps this metadata directly, and
the text helper was removed. The same object and KVM outcomes are recorded in
[`ir-debug-linkage.md`](ir-debug-linkage.md).
