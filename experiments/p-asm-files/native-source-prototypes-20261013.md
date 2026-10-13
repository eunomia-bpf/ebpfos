# Original assembly prototypes for registration

Raw: `results/p-native-source-prototypes-20261013/` (compressed).
[Key CSV](native-source-prototypes-20261013.csv), [183 entries](native-source-prototypes-20261013-entries.csv),
[63 preparation failures](native-source-prototypes-20261013-failures.csv),
[body readback](native-source-prototypes-20261013-bodies.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Recover absent assembly FUNC prototypes from retained original C declarations | WK pending; three additional registrations: `write_ibpb`, `clear_bhb_loop`, `nop_func` | Native-stage decision requires no new per-entry differential; selector controls and one KVM registration boot pass |

All 183 declarations are processed together. The image registers 120; the
remaining 63 comprise six missing prototypes, two physical ABI limits and
55 unresolved extents. `NATIVE_PROTOTYPE` retains `__typeof__(&source)` in a
record member; the resolver uses that actual source ABI only when FUNC is
absent, preserving ambiguity as a failure. Missing executable bodies refuse.
No Linux body, KOperation or verifier rule is rewritten.

The first host proposal selected two `u32 regs[8]` interfaces whose BTF lost
array extent through pointer decay. Both were withdrawn before image creation;
the generic assembly-pointer refusal and regression controls now retain them.
The original assembly objects are reused in place. Two linked bodies are byte
identical; `write_ibpb` has a changed RIP displacement to the same relocated
`x86_pred_cmd`. Both disassemblies and the source relocation remain recorded.
An initial missing-header build and byte-identity assertion remain host failures.

WK next-boundary image: `.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`
(`533673dfcfd0`); matching BTF/ELF: `.build/p-native-source-prototypes-20261013/image/vmlinux`;
frozen list: `.build/p-native-source-prototypes-20261013/image/native-list/linux/ebpfos_native_set.def`.
One owned four-CPU/1-GiB guest has an independent 240-second timeout and
end-of-test power-off. Registration returns zero; the guest exits and is
reclaimed. No canonical inputs are copied. WK's active run is unchanged;
caller admission, closure and BusyBox gains await its next full run.
