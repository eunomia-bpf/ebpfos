# KOperation round 22: current-image `func_info` recheck

The round-21 aligned `xfrm_policy_lookup_inexact_addr` object failed the
stock verifier's `func_info` layout check on its older guest image. The
kernel later added the generic KOperation proof-expansion alignment fix in
`f1b88ef8fb`. I archived kernel commit `4f7c21d9b5fbcbea19c016300ddbbf94f2c5012d`,
which includes that fix, built it with Clang 18.1.3 and the saved planner
config, and booted the resulting image in four-vCPU KVM. The new image
SHA-256 is `e2f872422404b6d95ef3100eb14158de5711013e5cd8c0ac3fd77316e10bd04a`.

The saved old object first failed because its compiler-barrier KOperation
FUNC ID 61322 is not registered in the new image. I re-ran the saved
pre-lowering IR through the same P/U/arena ABI passes using the new image's
FUNC ID 67337, and repeated the earlier 8-byte `.text` alignment diagnostic.
The old and new BPF disassemblies are identical after mapping the four
KOperation call IDs; both have functions at byte offsets 0 and 776. This
rebinding changes the image-specific callee ID, not the program's control
flow or verifier settings.

With the rebound object, the guest reports `func#0 @0`, `func#1 @7`, and
`func#2 @104` without a `func_info` rejection. It then stops after 12
processed instructions at the synthetic entry's null argument:
`R1 invalid mem access 'scalar'` at instruction 80. This establishes that
the saved metadata rejection does not recur for this object on the newer
image; it does not isolate which intervening kernel change caused that
result. No BPF program was admitted or executed, and no takeover occurred.
The fixed 139-candidate whole-tree count remains 35 codegen, 0 verifier,
0 takeover because that loop was not rerun.

Raw build log, config, image, both guest logs, image-specific IDs, rebuilt
object, command script, and disassembly comparison are under
`results/p-funcinfo-current-20261002/`. The kernel build used an archived
commit in `/tmp` to leave the shared checkout untouched. Arena compat
isolation is not verification. Next generic work is a verifier-recognized
entry-root contract; the synthetic null pointer correctly fails.
