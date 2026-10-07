# Map-backed synthetic entry root, current image

The generated `f_probe_entry` calls
`xfrm_policy_lookup_inexact_addr(r, count, addr, family)` with three null
pointers. Round 22 showed the current image accepts its KOperation
`func_info` but rejects the first `count` load from null after 12 verifier
instructions. This experiment changes only argument 1 to an initialized,
four-byte array-map value. The entry checks the lookup result for null before
calling the same Linux source closure. The source `.text` disassembly is
byte-for-byte identical to the round-22 object; the entry now contains the
map lookup, null branch, and map-value argument.

In the same four-vCPU KVM image (SHA-256
`e2f872422404b6d95ef3100eb14158de5711013e5cd8c0ac3fd77316e10bd04a`),
the stock verifier recognizes the pointer as
`map_value(map=p_entry_root,ks=4,vs=4)` and accepts the first `count` load.
It then rejects the source retry loop as `infinite loop detected at insn 95`
after 40 processed instructions. No program was admitted or executed, and no
takeover occurred. This is a bounded first-root result, not a live Linux
`seqcount_spinlock_t` binding: the map has no kernel caller's lock or lifetime,
and its four bytes cover only the first observed read.

Raw object, build inputs, disassembly, initramfs, full guest log and QEMU exit
code are under `results/p-entry-root-20261002/`. The entry-root pass is under
`tools/componentizer/plan/entry_root/`. The fixed 139-candidate whole-tree
count remains 35 BPF ELFs, zero admissions, zero takeovers; it was not rerun.
Next generic step is a live typed root binding and source-loop proof, with
remaining pointer arguments bound to their actual ownership contracts.
